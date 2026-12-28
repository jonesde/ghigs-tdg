import { typedMultFields } from "@/sim/runBonuses.js";
import type { Tower } from "@/sim/towers/Tower.js";
import type { GameStore } from "@/stores/game.js";
import type {
  BaseDefenseSnapshot,
  BaseGunStatsSnapshot,
  SimulationSnapshot,
  WaveGraphDot,
} from "./SimulationSnapshot.js";
import { snapshotSchemaVersion, waveGraphDotCapacity, waveGraphDotWidth } from "./SimulationSnapshot.js";

// Module-level mirror of the latest snapshot so non-reactive Vue components
// (e.g. StatsPanel) can read it without threading the SnapshotStore instance
// everywhere. Kept store-free to preserve the sim/main-thread boundary.
let latestSnapshot: SimulationSnapshot | null = null;

// Cache of the accumulated wave-graph dots. The worker only ships the most
// recent window (waveGraphMaxDotsPerPost dots) when its generation changes, so the
// receiver merges each window into this accumulation to fill the screen — see
// the generation-based gating pattern. Cap mirrors the worker's retained
// dot count so the accumulation never exceeds what can be displayed.
let latestWaveGraphDots: WaveGraphDot[] = [];
let latestWaveGraphGeneration = 0;
// The monotonic GameEngine.runId that bumps on every reload inside one worker. A new
// worker starts again at 1, so resetSnapshotMirror covers the change of run.
let lastWaveGraphRunId: number | null = null;

// The nav geometry ships on the one snapshot after a pathVersion change. A minimap
// opened later, or a reader slower than the snapshot rate, needs the last one sent.
let latestNavMeshCorridor: SimulationSnapshot["navMeshCorridor"] = null;
let latestNavField: SimulationSnapshot["navField"] = null;

export function getLatestSnapshot(): SimulationSnapshot | null {
  return latestSnapshot;
}

// Every run has its own worker, and runId, workerGeneration, and the dot generation all
// start over with it, so no snapshot field tells two runs apart. The owner of the
// worker (SvgGameRoot) calls this when it creates one and when it unmounts.
export function resetSnapshotMirror(): void {
  latestSnapshot = null;
  latestWaveGraphDots = [];
  latestWaveGraphGeneration = 0;
  lastWaveGraphRunId = null;
  latestNavMeshCorridor = null;
  latestNavField = null;
}

// Maximum accumulated dots: enough to fill a wide screen at the dot spacing.
const waveGraphMaxAccum = waveGraphDotCapacity(waveGraphDotWidth);

// Numeric dot fields are compared with this epsilon, not exact equality: the
// worker re-sends an overlapping suffix window every time the dots generation
// changes, and accumulated float values can drift in the last bits (different
// summation order after a rebuild). Exact equality would then fail to detect the
// overlap and append duplicates instead of merging.
const waveGraphDotEpsilon = 1e-6;

function gunStatsMatch(current: BaseGunStatsSnapshot | null, next: BaseGunStatsSnapshot | null): boolean {
  if (current === null || next === null) return current === next;
  return current.range === next.range && current.damage === next.damage && current.fireRate === next.fireRate;
}

function mirrorBasePanel(gs: GameStore, view: BaseDefenseSnapshot | undefined): void {
  if (!view) {
    if (gs.baseDefense) gs.baseDefense = null;
    return;
  }
  const panel = gs.baseDefense;
  const unchanged =
    panel !== null &&
    panel.level === view.level &&
    panel.maxLevel === view.maxLevel &&
    panel.targeting === view.targeting &&
    panel.totalDamageDealt === view.totalDamageDealt &&
    panel.waveDamage === view.waveDamage &&
    panel.previousWaveDamage === view.previousWaveDamage &&
    panel.upgradeCost === view.upgradeCost &&
    panel.nextLevel === view.nextLevel &&
    panel.canUpgrade === view.canUpgrade &&
    panel.blockedReason === view.blockedReason &&
    panel.downgradeRefund === view.downgradeRefund &&
    gunStatsMatch(panel.shortStats, view.shortStats) &&
    gunStatsMatch(panel.longStats, view.longStats);
  if (unchanged) return;
  gs.baseDefense = {
    level: view.level,
    maxLevel: view.maxLevel,
    targeting: view.targeting,
    totalDamageDealt: view.totalDamageDealt,
    waveDamage: view.waveDamage,
    previousWaveDamage: view.previousWaveDamage,
    upgradeCost: view.upgradeCost,
    nextLevel: view.nextLevel,
    canUpgrade: view.canUpgrade,
    blockedReason: view.blockedReason,
    downgradeRefund: view.downgradeRefund,
    shortStats: view.shortStats ? { ...view.shortStats } : null,
    longStats: view.longStats ? { ...view.longStats } : null,
  };
}

function numbersClose(a: number, b: number): boolean {
  return Math.abs(a - b) <= waveGraphDotEpsilon;
}

function areDotsEqual(a: WaveGraphDot, b: WaveGraphDot): boolean {
  return (
    numbersClose(a.damage, b.damage) &&
    numbersClose(a.peakEnemyHp, b.peakEnemyHp) &&
    numbersClose(a.gold, b.gold) &&
    numbersClose(a.gems, b.gems) &&
    numbersClose(a.baseHealth, b.baseHealth) &&
    a.baseHealthColor === b.baseHealthColor &&
    a.waveStart === b.waveStart
  );
}

// Merge an incoming window of (up to waveGraphMaxDotsPerPost) dots into the
// accumulated array. The window is a contiguous suffix of the true dot
// sequence. Find the largest prefix of the window already present at the tail
// of the accumulation (so normally only the last dot is new), then append the
// remainder. If nothing overlaps (e.g. a long gap / "connection loss"), append
// the whole window. Returns a new array (never aliases the incoming window).
export function mergeWaveGraphDots(accumulated: WaveGraphDot[], window: WaveGraphDot[]): WaveGraphDot[] {
  if (accumulated.length === 0) return window.slice();
  const maxOverlap = Math.min(accumulated.length, window.length);
  let overlap = 0;
  for (let candidate = maxOverlap; candidate >= 1; candidate--) {
    let match = true;
    for (let i = 0; i < candidate; i++) {
      if (!areDotsEqual(window[i]!, accumulated[accumulated.length - candidate + i]!)) {
        match = false;
        break;
      }
    }
    if (match) {
      overlap = candidate;
      break;
    }
  }
  const merged = accumulated.slice();
  for (let i = overlap; i < window.length; i++) {
    merged.push(window[i]!);
  }
  if (merged.length > waveGraphMaxAccum) {
    merged.splice(0, merged.length - waveGraphMaxAccum);
  }
  return merged;
}

// Holds the latest snapshot and mirrors it into the Pinia gameStore for Vue
// reactivity. This is the "projection" layer — the snapshot is authoritative;
// gameStore is a cache updated by snapshot diffs. SnapshotStore lives on the
// main thread (imported by SvgGameRoot.vue), so it may reference the gameStore
// type; it is never imported by the worker entry.
export class SnapshotStore {
  private current: SimulationSnapshot | null = null;
  private gameStore: GameStore;
  private lastSelectedTowerId: string | null = null;
  private bonusSignature = "";
  private buildingEffectSignature = "";
  private pickerSignature = "";
  private bossNameSignature = "";
  private previewSignature = "";
  private siteSignature = "";
  private cachedSelectedTower: Tower | null = null;
  // Per-tower last-frame waveDamage, used to derive `previousWaveDamage` for the
  // deserialized tower model (see capturePreviousWaveDamage). Keyed by tower id.
  private lastWaveDamageByTower = new Map<string, number>();
  // Captured "Previous Wave" total per tower, persisted across frames so the UI
  // reads it on every frame (not only the single wave-start reset frame).
  private previousWaveDamageByTower = new Map<string, number>();
  private lastDamageMapsRunId: number | null = null;
  // One-shot warning latch for an incompatible snapshot schema. Kept per store
  // instance (not module-level) so each mount warns once about its own stream.
  private schemaMismatchWarned = false;

  constructor(gameStore: GameStore) {
    this.gameStore = gameStore;
  }

  get(): SimulationSnapshot | null {
    return this.current;
  }

  apply(snapshot: SimulationSnapshot): void {
    // Reject an incompatible producer rather than mirroring garbage into the
    // reactive store. The previous snapshot is kept so the renderer freezes on
    // the last good frame instead of tearing. Warned once per store instance.
    if (snapshot.schemaVersion !== snapshotSchemaVersion) {
      if (!this.schemaMismatchWarned) {
        console.warn(
          `SnapshotStore ignoring snapshot schemaVersion ${snapshot.schemaVersion}; ` +
            `expected ${snapshotSchemaVersion}`,
        );
        this.schemaMismatchWarned = true;
      }
      return;
    }
    this.current = snapshot;
    this.capturePreviousWaveDamage(snapshot);
    // The worker ships the wave-graph dots window only when its generation
    // changes (a dot was flushed/front-trimmed). Merge each window into the
    // accumulated cache; write the full cache back so every stored snapshot —
    // and thus getLatestSnapshot() readers (WaveGraph.vue) — always see the
    // complete dots even on frames where the worker omitted them.
    const incoming = snapshot.waveGraphDots;
    if (incoming) {
      const incomingGeneration = snapshot.waveGraphDotsGeneration;
      // A run change (engine reload bumps runId) must reset the accumulation so
      // dots from a previous run never leak into the new one, even if the
      // generation-based reset below doesn't catch it cleanly.
      const runId = snapshot.meta.runId ?? null;
      if (runId !== null && runId !== lastWaveGraphRunId) {
        latestWaveGraphDots = [];
        latestWaveGraphGeneration = 0;
        lastWaveGraphRunId = runId;
      }
      // A new run resets the worker's generation to 0, so a drop below the last
      // seen generation means the previous run ended — replace the cache rather
      // than merging (otherwise the new run's dots would append onto stale data).
      if (incomingGeneration < latestWaveGraphGeneration) {
        latestWaveGraphDots = incoming.slice();
      } else {
        latestWaveGraphDots = mergeWaveGraphDots(latestWaveGraphDots, incoming);
      }
      latestWaveGraphGeneration = incomingGeneration;
    }
    snapshot.waveGraphDots = latestWaveGraphDots;
    if (snapshot.navMeshCorridor) latestNavMeshCorridor = snapshot.navMeshCorridor;
    else snapshot.navMeshCorridor = latestNavMeshCorridor;
    if (snapshot.navField) latestNavField = snapshot.navField;
    else snapshot.navField = latestNavField;
    latestSnapshot = snapshot;
    this.mirrorToGameStore(snapshot);
  }

  // Derive per-tower "Previous Wave" damage on the main-thread projection (not
  // the sim engine). Each frame we compare a tower's per-wave accumulator
  // (`waveDamage`) to its value last frame; when it drops from >0 to 0 — the
  // wave-start reset the engine performs — we stamp the just-finished wave's
  // total onto the deserialized tower so the UI can read it. Keyed by tower id,
  // so the value is never shared across towers. The stamped field lives on the
  // deserialized snapshot object, so every reader (gameStore.selectedTower,
  // getLatestSnapshot()) sees it.
  private capturePreviousWaveDamage(snapshot: SimulationSnapshot): void {
    const runId = snapshot.meta.runId ?? null;
    if (runId !== this.lastDamageMapsRunId) {
      this.lastWaveDamageByTower.clear();
      this.previousWaveDamageByTower.clear();
      this.lastDamageMapsRunId = runId;
    }

    const liveTowerIds = new Set<string>();
    for (const towerData of snapshot.towers) {
      liveTowerIds.add(towerData.id);
      const priorWaveDamage = this.lastWaveDamageByTower.get(towerData.id);
      if (priorWaveDamage !== undefined && priorWaveDamage > 0 && towerData.waveDamage === 0) {
        // The engine just reset this tower's per-wave accumulator at wave start:
        // the prior value is the damage dealt in the wave that finished.
        this.previousWaveDamageByTower.set(towerData.id, priorWaveDamage);
      }
      this.lastWaveDamageByTower.set(towerData.id, towerData.waveDamage);
      // Persist the captured value onto the deserialized model every frame (the
      // snapshot object is fresh each frame, so without this the UI would read
      // undefined/0 except on the single wave-start reset frame). Towers with no
      // completed wave yet are left absent → UI shows 0 (correct: no prior wave).
      const capturedPreviousWaveDamage = this.previousWaveDamageByTower.get(towerData.id);
      if (capturedPreviousWaveDamage !== undefined) {
        towerData.previousWaveDamage = capturedPreviousWaveDamage;
      }
    }

    for (const towerId of this.lastWaveDamageByTower.keys()) {
      if (!liveTowerIds.has(towerId)) this.lastWaveDamageByTower.delete(towerId);
    }
    for (const towerId of this.previousWaveDamageByTower.keys()) {
      if (!liveTowerIds.has(towerId)) this.previousWaveDamageByTower.delete(towerId);
    }
  }

  private mirrorToGameStore(snapshot: SimulationSnapshot): void {
    const meta = snapshot.meta;
    const gs = this.gameStore;
    // Diff-and-write — only update fields that changed, to minimize Vue
    // reactivity overhead. Pinia reactivity is fine-grained per field.
    if (gs.gold !== meta.gold) gs.gold = meta.gold;
    const buildSurcharge = meta.buildSurcharge ?? 0;
    if (gs.buildSurcharge !== buildSurcharge) gs.buildSurcharge = buildSurcharge;
    if (gs.baseHealth !== meta.baseHealth) gs.baseHealth = meta.baseHealth;
    if (gs.maxBaseHealth !== meta.maxBaseHealth) gs.maxBaseHealth = meta.maxBaseHealth;
    if (gs.currentWave !== meta.currentWave) gs.currentWave = meta.currentWave;
    // waveCountdown is a fresh { remaining, nextWave } object every tick, so an
    // identity comparison would always write (a 60 Hz reactive update for a value
    // that only changes once per second). Compare numerically and null-ness and
    // only assign when it actually changed. The worker object is stored on change:
    // it is a plain DTO owned by the snapshot, not shared mutable state.
    const countdown = meta.waveCountdown;
    const currentCountdown = gs.waveCountdown;
    if (countdown === null) {
      if (currentCountdown !== null) gs.waveCountdown = null;
    } else if (
      currentCountdown === null ||
      currentCountdown.remaining !== countdown.remaining ||
      currentCountdown.nextWave !== countdown.nextWave
    ) {
      gs.waveCountdown = countdown;
    }
    if (gs.timeScale !== meta.timeScale) gs.timeScale = meta.timeScale;
    const commanderHold = meta.commanderHold === true;
    if (gs.commanderHold !== commanderHold) gs.commanderHold = commanderHold;
    if (gs.state !== meta.state) gs.setState(meta.state);
    if (gs.runGemsEarned !== meta.runGemsEarned) gs.runGemsEarned = meta.runGemsEarned;
    // frameId increments every tick, so the reactive mirror always advances.
    // Non-reactive snapshot readers (e.g. StatsPanel via getLatestSnapshot)
    // depend on it to re-evaluate each frame.
    gs.frameId = snapshot.frameId;
    if (gs.bossesKilledThisRun !== meta.bossesKilledThisRun) {
      gs.bossesKilledThisRun = meta.bossesKilledThisRun;
    }
    if (gs.bossesReachedBaseThisRun !== meta.bossesReachedBaseThisRun) {
      gs.bossesReachedBaseThisRun = meta.bossesReachedBaseThisRun;
    }
    if (gs.endScreenData !== meta.endScreenData) gs.endScreenData = meta.endScreenData;
    // selectedTowerType: the worker clears runState.selectedTowerType on
    // off-grid / existing-tower clicks and on cancelBuildMode, and those
    // clears must reach gameStore so the build preview turns off. The main
    // thread sets the value locally for immediate feedback on every
    // user-initiated build-type change (Input.selectBuildType / GameShop), so
    // we must NOT let a lagging snapshot overwrite a freshly-set non-null
    // local value (that causes a 1-frame flicker). Mirror only the CLEAR:
    // when the worker has nulled it, null the preview; never overwrite a
    // non-null local value from the snapshot.
    if (meta.selectedTowerType === null) gs.selectedTowerType = null;
    const placementHold = meta.progressivePlacementHold === true;
    let progressiveCursorDirty = false;
    if (gs.progressivePlacementHold !== placementHold) {
      gs.progressivePlacementHold = placementHold;
      if (placementHold) {
        gs.progressiveRotation = 0;
        gs.progressiveSelectedOffer = 0;
        gs.progressiveSelectedSite = null;
        progressiveCursorDirty = true;
      } else {
        gs.progressiveSelectedSite = null;
      }
    }
    const offer = meta.progressiveOffer ?? [];
    if (gs.progressiveOffer.join(",") !== offer.join(",")) {
      gs.progressiveOffer = offer.slice();
      gs.progressiveRotation = 0;
      gs.progressiveSelectedOffer = 0;
      gs.progressiveSelectedSite = null;
      progressiveCursorDirty = true;
    }
    const undoAvailable = meta.progressiveUndoAvailable === true;
    if (gs.progressiveUndoAvailable !== undoAvailable) gs.progressiveUndoAvailable = undoAvailable;
    if (progressiveCursorDirty && gs.progressivePlacementHold) gs.syncProgressiveCursor();
    if (
      meta.layoutGeneration !== undefined &&
      snapshot.progressivePlacements &&
      meta.layoutGeneration !== gs.layoutGeneration
    ) {
      gs.applyProgressiveLayout(meta.layoutGeneration, snapshot.progressivePlacements, snapshot.towers);
    }
    this.mirrorRunRewards(gs, meta);
    // hoverTile is host-authoritative (updated directly on gameStore by Input.ts /
    // SvgGameRoot.vue) — do NOT mirror it or it would clobber the main-thread
    // value. camera is main-thread-only — NOT mirrored.
    //
    // selectedTower IS mirrored: it is the projection of the worker-authorized
    // meta.selectedTowerId. TowerPanel keys its interval setup on the selected
    // *id*, so a per-frame reassignment would not tear that interval down, but
    // it would still produce a brand-new object reference each tick (defeating
    // Vue identity stability) and the object is a snapshot cast as Tower (any
    // method call would throw). Keep the reference stable and refresh the
    // tower's mutable fields in place instead.
    if (this.lastSelectedTowerId !== meta.selectedTowerId || !this.cachedSelectedTower) {
      this.cachedSelectedTower = this.resolveSelectedTower();
      this.lastSelectedTowerId = meta.selectedTowerId;
      gs.selectedTower = this.cachedSelectedTower;
    } else if (this.cachedSelectedTower) {
      const fresh = this.resolveSelectedTower();
      if (fresh) {
        // Mutate through the reactive proxy (gs.selectedTower) rather than the
        // raw cachedSelectedTower. Object.assign on the raw target updates the
        // values Vue reads, but does NOT fire the proxy's set traps, so dependent
        // computeds (e.g. TowerPanel's `upgradeCheck` driving the Upgrade button's
        // cost/level) never re-evaluate and the panel stays stale after an
        // upgrade. Writing via the proxy triggers reactivity and keeps the cached
        // raw object in sync (proxy and raw share the same target).
        const proxy = gs.selectedTower;
        if (proxy) Object.assign(proxy, fresh);
      }
    }
    if (gs.selectedTowerId !== meta.selectedTowerId) gs.selectedTowerId = meta.selectedTowerId;
    mirrorBasePanel(gs, meta.baseDefense);
    // hoverUpgradeBtn is intentionally NOT mirrored here — the engine no longer
    // writes it (GameEngine.setHover was removed in Phase 7), so mirroring would
    // clobber the main-thread value with the engine's always-false default.
  }

  // Copies run rewards and map sites only when their values change, so a
  // progressive ghost computed that reads the site arrays does not rerun every frame.
  private mirrorRunRewards(gs: GameStore, meta: SimulationSnapshot["meta"]): void {
    const bonuses = meta.runBonuses;
    if (bonuses) {
      const signature = [
        meta.runId ?? 0,
        bonuses.damageMult,
        bonuses.fireRateMult,
        bonuses.healthMult,
        bonuses.rangeMult,
        bonuses.bountyMult,
        bonuses.slowMult,
        bonuses.armorMult,
        ...typedMultFields().flatMap((field) =>
          Object.entries(bonuses[field])
            .sort(([left], [right]) => (left < right ? -1 : left > right ? 1 : 0))
            .map(([towerId, value]) => `${field}.${towerId}=${value}`),
        ),
      ].join("|");
      if (signature !== this.bonusSignature) {
        this.bonusSignature = signature;
        // Typed records are objects: a shallow spread would alias the worker's
        // record into the store, and the next in-place multiply would write back
        // into the snapshot that is supposed to be immutable.
        gs.runBonuses = {
          ...bonuses,
          typeDamageMult: { ...bonuses.typeDamageMult },
          typeFireRateMult: { ...bonuses.typeFireRateMult },
          typeHealthMult: { ...bonuses.typeHealthMult },
          typeRangeMult: { ...bonuses.typeRangeMult },
        };
      }
    }
    const effects = meta.activeBuildingEffects;
    if (effects) {
      // Five scalars, so a string signature is the whole diff: a powered building
      // coming or going rewrites the store object once, and a static board writes
      // nothing on the ticks between.
      const effectSignature = [
        meta.runId ?? 0,
        effects.activeCount,
        effects.damageMult,
        effects.fireRateMult,
        effects.rangeMult,
        effects.flyingDamageMult,
      ].join("|");
      if (effectSignature !== this.buildingEffectSignature) {
        this.buildingEffectSignature = effectSignature;
        gs.buildingEffects = {
          damageMult: effects.damageMult,
          fireRateMult: effects.fireRateMult,
          rangeMult: effects.rangeMult,
          flyingDamageMult: effects.flyingDamageMult,
          activeCount: effects.activeCount,
        };
      }
    }
    const picker = meta.bonusPicker ?? null;
    const pickerSignature = picker
      ? `${meta.runId ?? 0}:${picker.source}:${picker.id}:${picker.wasPlaying ? 1 : 0}:` +
        `${picker.specialistType}:${picker.offer.join(",")}`
      : `${meta.runId ?? 0}:`;
    if (pickerSignature !== this.pickerSignature) {
      this.pickerSignature = pickerSignature;
      gs.bonusPicker = picker;
      // A different picker (or none) is a fresh choice list, so the keyboard
      // cursor goes back to its first option the same way the placement hold
      // resets the block cursor.
      gs.bonusPickerSelectedOption = 0;
    }
    const preview = meta.nextWavePreview ?? null;
    const previewSignature = preview ? `${meta.runId ?? 0}|${preview.wave}|${preview.bossAbilities.join(",")}` : "";
    if (previewSignature !== this.previewSignature) {
      this.previewSignature = previewSignature;
      gs.nextWavePreview = preview;
    }
    const earlyCallGold = meta.earlyCallGold ?? null;
    if (gs.earlyCallGold !== earlyCallGold) gs.earlyCallGold = earlyCallGold;
    // Whole seconds are all the HUD shows, so the store only changes once a second.
    const lastStandCooldown = Math.ceil(meta.lastStandCooldown ?? 0);
    if (gs.lastStandCooldown !== lastStandCooldown) gs.lastStandCooldown = lastStandCooldown;
    const names = meta.nextBossAbilityNames ?? [];
    const nameSignature = `${meta.runId ?? 0}|${names.join("|")}`;
    if (nameSignature !== this.bossNameSignature) {
      this.bossNameSignature = nameSignature;
      gs.nextBossAbilityNames = names.slice();
    }
    const drops = meta.supplyDrops ?? [];
    const caches = meta.mapCaches ?? [];
    const buildings = meta.mapBuildings ?? [];
    const siteSignature = [
      meta.runId ?? 0,
      ...drops.map((drop) => `d${drop.id}:${drop.tileX},${drop.tileY}`),
      // hp travels too: a cache damaged between layout changes has to refresh the
      // store copies the progressive ghost preview reads. unlocked travels too: a
      // paid unlock changes no other field, and the picker's locked view is read
      // off this copy, so without it a paid cache would stay locked on the UI.
      ...caches.map(
        (cache) => `c${cache.id}:${cache.tileX},${cache.tileY}:${Math.ceil(cache.hp)}:${cache.unlocked ? 1 : 0}`,
      ),
      ...buildings.map(
        // active travels too: a tower built or sold beside a building changes which
        // glyph is dimmed, and the copies here are what the render layer reads.
        (building) => `b${building.id}:${building.kind}:${building.tileX},${building.tileY}:${building.active ? 1 : 0}`,
      ),
    ].join("|");
    if (siteSignature === this.siteSignature) return;
    this.siteSignature = siteSignature;
    gs.supplyDrops = drops;
    gs.mapCaches = caches;
    gs.mapBuildings = buildings;
    gs.syncSiteReservations();
  }

  // Resolve selectedTowerId → Tower object for components that bind to the live
  // object. This is a temporary bridge until those components are refactored to
  // read from the snapshot directly (Phase 9). It returns a TowerSnapshot cast
  // to Tower; components that only read fields work; components that call
  // methods will break — those code paths are routed through commands.
  resolveSelectedTower(): Tower | null {
    const id = this.current?.meta.selectedTowerId;
    if (!id || !this.current) return null;
    return (this.current.towers.find((tower) => tower.id === id) as unknown as Tower) ?? null;
  }
}
