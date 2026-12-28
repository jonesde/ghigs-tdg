# Technical Details

What a developer (human or LLM) needs before changing this codebase: how it is put together, the rules that hold it
together, and where things live. It does not restate what the code says plainly. Balance numbers live in the
content packs (`src/content/data/*.json`), and the reasons behind them live in `plans/BalanceNotes.md`.

## Commands

| Command | What it does |
|---|---|
| `npm run dev` | Vite dev server on port 3000 (`?renderer=svg` forces the SVG fallback, `?perf=1` records a perf session) |
| `npm run check` | Biome lint, `vue-tsc --noEmit` (`.ts` files and `.vue` templates and scripts), the sim boundary script, and the full Vitest suite. Green before every commit |
| `npm test` / `npx vitest run <path>` | Vitest (jsdom by default; sim tests opt into `/** @vitest-environment node */`) |
| `npm run lint:fix` | Biome autofix, including import order |
| `npm run balance` | Headless balance runs (`vitest.balance.config.ts`), results in `tmp/balance/` |
| `npm run balance:sweep "<profiles>" "<maps>"` | Balance runs sharded across processes |
| `npm run balance:campaign` | Plays the first region in order, spending gems between maps |
| `npm run build` | Production build into `dist/` |

## Architecture

Three threads, each with one job:

| Thread | Owns | Entry |
|---|---|---|
| Main | Vue 3 UI, Pinia stores, rendering, keyboard and pointer input, camera | `src/main.ts`, `src/components/SvgGameRoot.vue` |
| Sim worker | `GameEngine`: the authoritative run state, physics, navmesh, waves, combat | `src/sim/WorkerEntry.ts` |
| Commander worker | Optional enemy commander brain (scripted or LLM) | `src/commanders/CommanderWorker.ts` |

Data flows one way in each direction:

```
input/UI ── Command ──> commandBus.dispatchCommand ──> WorkerCommandDispatcher ── postMessage ──┐
                                                                                                v
                                                   WorkerEntry: drain queue -> validateCommand -> applyCommand
                                                                fixed-step GameEngine.update
                                                                buildSnapshot (gated by ack)
                                                                                                │
SnapshotStore.apply (mirrors meta into gameStore) <── postMessage ── SimulationSnapshot ─────────┘
rAF render loop reads SnapshotStore, draws, posts snapshotAck
```

### Commands

All intent is a typed `Command` (`src/sim/Command.ts`): `input:*` (clicks in world coordinates), `action:*` (build,
upgrade, sell, pause, speed, targeting, picker, progressive placement, `callNextWave`, `lastStand`, and
`action:debug` for the debug panel), and `llm:*` (commander orders). Adding one means: the union in
`Command.ts`, a case in `validateCommand.ts` (whitelists shape and values), a case in `applyCommand.ts` (maps to an
engine method and returns whether visible state changed), and the input or UI that dispatches it. Hover and camera
never become commands.

### Snapshots

`SnapshotSerializer.buildSnapshot` turns the engine into plain DTOs (`src/sim/SimulationSnapshot.ts`): entity arrays,
effect buffers, and a `meta` block of scalars. Rules that are easy to break:

- **Schema version.** `snapshotSchemaVersion` is stamped on every snapshot and `SnapshotStore.apply` rejects other
  versions. Bump it when a field changes meaning, so an HMR pairing of old worker and new renderer cannot misdraw.
- **Generation-gated fields.** Large, rarely changing fields ship only when their generation counter moves:
  `progressivePlacements` (`layoutGeneration`), `waveGraphDots`, `navField` and `navMeshCorridor`
  (`syncedPathVersion`, the grid `pathVersion` the walk mesh last took), and `gridLayout` (sent until the commander
  caches it). The engine records the last posted generation. `SnapshotStore` writes the last nav fields, and the
  accumulated dots, back onto later snapshots, so a `getLatestSnapshot()` reader sees them whenever it starts.
- **Effects are peeked, then consumed.** Particle, lightning, and stun buffers are read during the build and cleared
  only after a successful `postMessage`, so a dropped snapshot re-ships them. Each effect carries the `simSeconds` it
  resolved at, and the renderer ages it on arrival: an effect that spent its visible life waiting is dropped.
- **No per-type art in snapshots.** Animation frames are constant per type and resolved from the theme on the main
  thread; snapshots carry only timing marks (`fireAnimTime`, `hitAnimTime`, `attackAnimTime`).
- **Fields for drawing only.** An enemy's `angle` is `Enemy.facingAngle`: where its body moved over about 0.1 s. It
  starts toward the base and holds through knockback, stun, and slow pushes; the sim itself uses `moveAngle`. `parked`
  says that an enemy stands on purpose, `thrown` that a knockback carries it. A projectile's `shotType` picks its art,
  while damage rules read `towerType`.
- **`gameStore` is a mirror.** `SnapshotStore` diff-copies `meta` into `gameStore`. A field the worker owns
  (`timeScale`, gold, the selected tower) is never written by the UI; the UI dispatches and waits one snapshot. The
  build type is the exception: `selectBuildType` writes `selectedTowerType` at once so the build ghost follows the
  key press, and the snapshot confirms or clears it.

Adding a snapshot field: the type in `SimulationSnapshot.ts`, the write in `SnapshotSerializer.ts`, the mirror in
`SnapshotStore.ts` and `stores/game.ts` if the UI binds to it, and the version bump if old readers would misread it.

### Snapshot ack gate

The worker steps at a fixed rate regardless, but builds and posts a snapshot only after the main thread acked the
previous one (`decideSnapshotPost` in `src/sim/snapshotGate.ts`). That keeps a slow main thread from paying for
snapshots it never draws. Forced posts bypass the gate so input latency stays within a frame: the first snapshot
after init, any tick where a command mutated state (`applyCommand` returned true), and the tick that arms a
progressive placement hold (it pauses inside `update`, so no later tick would post it). The ack only releases the
gate when its `frameId` is at least the last posted one. `SvgGameRoot.vue` is the only acker; the text minimap and
the commander relay read `getLatestSnapshot()` passively and must never ack. A second acking consumer would need
per-consumer acks.

### HostBindings

The sim reaches the outside world only through `HostBindings` (`src/sim/HostBindings.ts`): `playSound`, `notifyUi`,
`schedulePersistSave`, `syncGridTower`, `requestConfirm`, `saveCheckpoint`. `WorkerHostBindings` posts messages;
`src/sim-adapters/MainThreadHostBindings.ts` applies them to `SoundManager`, `uiStore`, `persistStore`, and
`runCheckpointStorage`. Tests use `MockHostBindings` (`tests/helpers/mock-stores.ts`). Persist writes are batched:
the engine flags `persistDirty`, and `flushPersist` sends the changes on a wave clear, wave change, boss kill, run end,
a new milestone, or a 5 s fallback.

### Sim boundary

`scripts/check-sim-boundary.mjs` (part of `npm run check`) rejects value imports into `src/sim` from `@/stores`,
`@/components`, `@/composables`, `@/router`, `@/sound`, `@/render`, and `@/sim-adapters`, whether static, dynamic,
re-exported, or by relative path. A dynamic import must name its module as a literal.
`import type` is allowed because it is erased.
Constants the worker needs live in `src/content` (`gridConstants.ts`, `themeIds.ts`, `towerIds.ts`) so the theme
JSON stays out of the worker bundle.

### Fixed step and time scale

`fixedDeltaSeconds` is 1/60. `computeStepBudget` (`src/sim/stepBudget.ts`) turns wall time × time scale into steps,
caps catch-up (the discarded time is reported as `droppedSeconds`), and at 8× uses 2/60 steps. Time scales are
1/2/4/8 (`nextTimeScale`, `isValidTimeScale` in `GameRunState.ts`). The sim lowers `timeScale` to 2 when a boss
emerges (`GameEngine.onEnemySpawned`); the player raises it again.

### Determinism and random streams

A run is reproducible from (map seed, `runSeed`, command log). The main thread draws a `runSeed` for every new run and
sends it in `init`; the checkpoint keeps it, so a resumed run has the same one. Balance runs and tests use the engine's
`defaultRunSeed`. Waves, bosses, and card offers come from the map seed alone, so they are the same on every play of a
map; combat rolls and progressive block offers differ. `runId` only tells the loads of one engine apart.
`tests/unit/sim/balance-determinism.test.ts` enforces it. Each kind of draw has its own stream so adding draws in one
place does not shift another:

| Stream | Seed | Draws |
|---|---|---|
| `simRng` | `forkRunSeed(mapSeed, runSeed)` | Combat rolls (crits, procs), particles |
| Wave composition | `waveCompositionSeed(mapSeed, wave)`, fresh per wave | Enemy types and counts; a wave never depends on earlier waves |
| Spawn picks | `mapSeed ^ 0x5bd1e995` | Which spawn mouth emits each enemy |
| Boss abilities | `rollBossAbilities(mapSeed, wave, …)` | One ability per boss, without replacement in a wave |
| Bonus offers | `mapSeed + packageId` (one keyed stream per draw) | Card offer, specialist type, Heavy Frost curation, keystone slot, replacement of an owned keystone |
| Progressive offers | `Mulberry32Stream(forkRunSeed(mapSeed, runSeed))` | Block offers, rerolls, hole fills; its state is saved in checkpoints |

Do not call `Math.random()` or `Date.now()` in `src/sim`.

### Worker lifecycle

`SvgGameRoot.vue` creates the sim worker and posts `init` (persist state, the theme without its art, map index or
custom map params, a run seed, and an optional run checkpoint). `buildSimThemeBundle` (`render/themes/simThemeBundle.ts`)
leaves out the art; it must keep the theme `id` and `maps`, or the worker plays another map than the one drawn. Each run
has a new worker, so `runId` and `workerGeneration` start over and cannot tell two runs apart; `resetSnapshotMirror()`
clears the main-thread copies when the worker is created and on unmount, and `forgetRelayRun()` does the same for the
commander relay. `uiStore.initForRun` runs there too, before the
worker loads; it keeps the commander selection, which can be made before the run. Disposal has one owner per leave:
the router guard in `router/index.ts` posts `dispose` (with `keepRun` for Save and Quit), waits for `disposed` (with
a timeout), terminates, and clears `gameStore.worker`. `SvgGameRoot.onUnmounted` repeats that only while
`gameStore.worker` still names its worker. `GameScreen` never disposes. `dispose` ends a run still going, with its
history entry and end-of-run gems, unless it carries `keepRun`.

## Source Layout

```
src/
  main.ts, App.vue          bootstrap (Pinia, router, persist load, default theme preload); global ConfirmDialog
  router/index.ts           routes and guards (dispose worker on leave, terminal-state redirects)
  content/                  game content: Zod schemas, JSON packs, getGameContent(), variant op interpreter,
                            themeMaps (a world's map catalog), constants shared with the worker
  sim/                      everything the worker runs; no Vue, no DOM
    GameEngine.ts           run orchestration: update tick, rewards, build/sell, holds, checkpoints, Last Stand
    WorkerEntry.ts          worker loop, command drain, snapshot gate and post
    Command.ts, validateCommand.ts, applyCommand.ts, commandBus.ts, WorkerCommandDispatcher.ts
    SimulationSnapshot.ts, SnapshotSerializer.ts, SnapshotStore.ts (main-thread side), snapshotGate.ts
    GameRunState.ts, PersistState.ts   plain state + pure helpers (the stores mirror these)
    ProjectileManager.ts    shots, sweeps, splash, chain, burn, knockback, executes, keystone hit effects
    MapSiteManager.ts, mapSites.ts     buildings, caches, supply drops: placement and effects
    runBonuses.ts, bossAbilities.ts, runCheckpoint.ts
    grid/                   Grid, catalog map generator (Map.ts), progressive boards (ProgressiveMap.ts)
    towers/                 Tower, TowerManager, BaseDefense, SkillTree, towerCoreStats, towerEconomy
    enemies/                Enemy, EnemyManager, enemyWaveStats (the one stat curve), damage.ts, enemyCaps.ts
    waves/                  WaveManager, waveComposition (formulas shared with the help tables)
    navmesh/, physics/      Recast/DetourCrowd and Rapier2d wrappers
  sim-adapters/             MainThreadHostBindings
  stores/                   game (snapshot mirror + main-thread run UI), persist, ui, mapTheme, runCheckpointStorage
  components/               Vue screens, HUD, panels, dialogs; SvgGameRoot owns the worker and render loop
  composables/              Input.ts (keyboard), picker and placement helpers, panel drag, resumeRun, replayRun
  render/
    pixi/                   WebGL world layer (PixiJS 8)
    svg/                    ground, base, spawns, sites, overlay managers, SVG fallback entity managers, camera math
    enemyDrawSize.ts, enemyMotion.ts   enemy sizes and the walk and hit animation, shared by both renderers
    text/                   minimap text renderer
    themes/                 theme registry, normalize, theme JSON, Python art generators
  commanders/               commander relay, worker, scripted brains, LLM brain and client
  sound/SoundManager.ts     WebAudio synth
tests/
  unit/, integration/       Vitest suites (unit/sim for engine-level tests)
  helpers/                  MockHostBindings, test theme bundle, mock grid and managers
  balance/                  headless balance runner and bots (opt-in, not in npm test)
plans/                      UpgradesDec.md (open recommendations), ArchitecturePlan.md, BalanceNotes.md, SnapshotDelta.md;
                            old_plans/ is history
```

## Simulation

### Tick order

Commands drain before the step. `GameEngine.update` then runs: wave manager (spawns, clear, expiry) → boss ability
ticks → enemy `preStep` → crowd update → flight velocities and force fields → projectile `prePhysics` → Rapier step
(`PhysicsWorld` drains contact events into `ContactProcessor`) → enemy `postStep` (attacks, deaths, base hits) →
projectile `postPhysics` (swept hits) → tower and base turret fire → ghost and restore drains, then one
`refreshAllTowerBonuses` if any tower ghosted or restored.

### Movement, blocking, and siege

DetourCrowd owns path following and local avoidance; Rapier owns hard collision, knockback impulses, aura sensors,
and enemy contact with the base and towers. Projectiles are not Rapier bodies: `ProjectileManager.postPhysics`
sweeps each shot's step segment against enemy circles in plain JS. An enemy that reaches the base gives up its crowd
agent, so avoidance does not hold the rest of the wave short of the door.

Path towers are TileCache obstacles, so a player can narrow or fully block a lane. The tile cache silently drops
work past 64 pending mesh tiles, so `NavMeshBuilder.syncTowers` flushes every 8 requests, and `GameEngine.update`
syncs again on the next tick when it reports failure.

A blocked enemy compares breaching the blocking tower against the detour (`navmesh/BreachDecision.ts`) and sieges
until the tower falls to a ghost, then repaths. A besieger walks to the tower face on its own side and parks and
attacks only on contact with that tower; it walks past any other. The breach decision keeps running during the
sieges it started, so a new wall in front becomes the target, but it never overrides a siege from a commander order
or a targeting policy. Policies never pick a terrain tower. `TowerManager.removeTower` is the one way a tower leaves
the board, and its `onTowerRemoved` callback releases the besiegers. Ghost towers restore after a delay. Terrain
towers do not block and are immune to contact attacks (boss Bombard still hits them). Flyers follow
`flightDistanceField`, blocked only by height. A flyer whose every route is shut by towers sieges the first one it
can damage on the shortest flight to the base. `NavDistanceField` gives tower-aware distance to base for commanders,
spawn weighting, and UI.

### Enemies and waves

- `computeEnemyWaveStats` (`enemies/enemyWaveStats.ts`) is the only place enemy HP, damage, shield, armor, and bounty
  scale with level, wave, late wave, region, and difficulty. The help tables and the LLM prompt read the same pack
  coefficients. The difficulty slider in the pause menu sends `action:setDifficulty`, which applies to enemies that
  spawn afterwards, their leak damage included. `persistStore.difficulty` is the one setting: the main menu, the help
  table, and the next-wave strip show it too.
- `waveComposition.ts` holds the composition formulas used by `WaveManager`, the next-wave preview, and the help
  enemy table, so the shown roster is the spawned roster. Per-board rules (a progressive board scales its early
  counts and sends no boss through wave 15) are in `boardUnitCount` and `boardBossCount`; call those, not the raw
  formulas. Enemy level is `floor(wave / 3)` plus the map level, which `rampedEnemyLevel` eases in from 1 over waves
  1–15 on every board.
- A wave whose enemies would take longer than `enemies.maxWaveSpawnSeconds` to spawn (from about wave 60) gets all its
  delays scaled down to fit, so there is time left for a full clear before the wave timer.
- The late HP factor is `1 + lateWaveHpGrowth·p + lateWaveHpGrowthQuadratic·p²`, `p = wave − lateWaveStartWave`.
- `gameplayEnemyCap` (100 live) and `maxPendingPerSpawn` (`enemyCaps.ts`) bound the field; overflow waits in a
  per-spawn pending queue.
- Stun and slow are budgeted per enemy: the stun time that hits add is capped per one-second window (bosses reduced
  first; a stun that ends no later than the running one costs nothing; Last Stand is exempt), and the slow stack
  product is floored at `minSlowFactor`. Burns do add up: one per tower, for at most `maxBurnStacks` towers.
  `markStunned` draws a mark over a stunned enemy for lightning, Last Stand, Ice Burst, and Stun Shell; the other stuns
  come too often to mark.
- A wave ends by full clear (`onWaveCleared`: clear gold, checkpoint, medals, maybe a placement hold) or by its timer
  (`onWaveExpired`: straight into the next wave). Both pay milestone and best-wave progress. The victory wave
  cannot expire until it has emitted every enemy, since no later wave would carry its queue.

### Damage model

`Enemy.takeDamage(amount, modifiers)` takes `DamageModifiers` (`enemies/damage.ts`):

1. **Shield** absorbs first unless `shieldPiercing`. `shieldBreaker` multiplies damage to the shield.
2. **Armor** is flat per hit, scaled by `levelArmorMult`, floored at `armorMinDamageFraction` of the hit;
   `armorPierce` (0–1) ignores that share of it. Hit size matters: many small hits lose most of their damage.
3. **Resist** (boss only) and mark multipliers apply last.

| Constant | Used by |
|---|---|
| `plainHit` | Default |
| `armorIgnoringHit` | Electric fence, thorn reflect, Last Stand (small or fixed packets that armor would erase) |
| `trueDamage` | Executes |
| `burnDamage` | Burn: `trueDamage` that stamps no `hitAnimTime`, because it lands every tick |

Projectiles carry the modifier fields themselves and are passed as the modifiers, so the hot path allocates nothing.
Executes (Marksman tiers, True Shot addon) kill a non-boss left at or below `executeThreshold` after the hit.
Damage to the base is the enemy's `baseAttackDamage` (attack × difficulty only), so base health counts leaks.

### Towers and the base

- Tower stats come from `towerCoreStats.ts`: pack base stats → level scaling → variant `statOps` (interpreted by
  `content/applyVariantOps.ts`, tier index `level − 5`) → addons, milestones, terrain, run cards, building factors.
  `Tower` caches the result; anything that changes stats must be in `_computeCacheKey`. Fire rate is capped at
  `maxFireRate`, and rate past the cap becomes damage per shot (`foldRateOverflow`), so rate bonuses keep their
  value on fast towers.
- Paid prices are recorded per level (`Tower.levelCosts`), which is what sell value, downgrade, and checkpoints
  replay. `towerEconomy.ts` is the one place for build cost (with the per-tower surcharge), sell refund, and upgrade
  discount, so the UI quotes exactly what the worker charges. The Sell Flexibility mode (`generalAddons.sellActive`)
  cannot change within a run: `syncPersist` accepts a purchase only of the mode the run has, and the checkpoint keeps
  that mode for Continue. It holds even when the purchase is refunded on the menu in between (`runSellMode`): builds
  then cost the full price, a discount run still sells for nothing (`cashOutMode`), and only the same mode can be
  bought.
- `BaseDefense` is not a `Tower`: a health pool plus four corner turrets and, from level 4, four edge turrets, each
  targeting on its own. It takes only the whole-board building bonus.
- Last Stand (`triggerLastStand`, key `q`): a cooldown shockwave around the base that deals a share of each enemy's
  max HP (reduced for bosses), stuns, and knocks back. Tuning: `towers.json` `baseDefense.lastStand`.

### Economy

Mechanisms here; numbers and reasons in `plans/BalanceNotes.md`.

- Kill bounty from `enemyWaveStats` (`bountyLevelFactor` in `content/formulas.ts`): the map's part of the enemy
  level pays `bountyMapLevelGrowth` on top of `bountyLevelGrowth`, so harder maps fund their HP while gold growth
  inside a run stays limited. Cut after `bountyFullThroughWave`, scaled by region.
- Wave clear gold (`economy.waveClearGold`) on full clears only.
- Calling the next wave early (`g`, `earlyCallGold`) pays clear gold × `earlyCallClearGoldMult` × the fraction of
  the wave timer left; between waves it is a free countdown skip. Unavailable during holds and
  their undo window, the picker, the victory wave, or while the wave is still emitting.
- Build surcharge: each owned non-wall tower adds `buildCostEscalation.goldPerTower` to the next build.
- Gems: milestones (waves 15/30/50, doubled the first time per catalog map), boss kills, and the end-of-run bonus
  (`wave / 10 × bonusGemBase ^ (wave / 10)`, rounded down), all scaled by the map gem multiplier and difficulty. The
  difficulty that counts is the lowest one an enemy of the run spawned at (`lowestDifficultyTick`, saved in the
  checkpoint), or the current one when that is lower. The first full clear of a map adds `firstFullClearBonusMult` × the
  run's gems on top, so it pays 3× in total. Wave clears pay no gems.

### Map sites

Three kinds of claimable site, owned by `MapSiteManager` with rules in `mapSites.ts`:

- **Buildings** buff towers on their 8 neighbor tiles (`adjacentMult`) and, while powered by a live non-ghost
  neighbor, buff the whole board (`activeMult` per powered building of that kind, or `boardRampMult` raised to the
  count of all powered buildings). `buildingEffects` is the only table of these numbers; the tooltips read it too. `refreshAllTowerBonuses` is
  the only recompute and must run whenever a tower appears, disappears, ghosts, or restores, or a card changes
  stats, because a building's bonus reaches towers the triggering call never touched.
- **Caches** open for `cacheOpenGold(wave)` or break under tower fire (only while no enemy is in range). A broken
  cache waits for a click like a boss package; it never pauses the run by itself.
- **Supply drops** fall from bosses.

Clicking a cache or drop pauses and opens the three-card `BonusPicker`. Offers are keyed on map seed and package id,
so dismiss and reopen shows the same cards. Typed cards (one tower type) pay 1.2× against 1.1× for general cards.
Keystones (`shatterpoint`, `staticChill`, `spotters`, `ramparts`, `bountyHunter`) replace the last card of a boss
drop from `keystoneFirstWave` at `keystoneOfferChance`; their flags reach `ProjectileManager.setKeystones` and
`Tower.keystoneRamparts` through `refreshAllTowerBonuses`.

Site placement differs by board kind: catalog and generated boards fill a quota with clearance rings and a cache
spacing ladder; progressive boards roll at most one building and one cache per stamped block, with a chance that
rises with blocks placed.

Building kinds are listed in four places that must agree by hand: `buildingKinds` in `mapSites.ts`, `SiteArtSchema`
in `content/schemas/theme.ts`, `SiteArtMeta` in `render/themes/index.ts`, and `BUILDING_KINDS` in each Python art
generator (which refuse to write a theme whose building keys differ).

### Bosses

Each boss rolls one ability or none (`bossAbilities.ts`: minions, Mend, Haste, Shield, Bombard); the first boss of a
run is always plain. The between-wave preview, the countdown, and the spawned wave agree because all of them call
`rollBossAbilities` with the same map seed and wave number. Stun freezes every ability tick. Bosses drop a supply package on death.

### Progressive maps

A progressive board grows from 5×5 blocks. Map indexes from the catalog size (36) through the next 12 are the
progressive variants in `maps.json`; custom runs use `customProgressiveMapIndex` (−2) with a `ProgressiveConfig`
(region, level, entry count, seed). `progressiveConfigFromMap(map)` recovers the config from any live map, so
run-time code never needs the index.

- **Coordinates.** Blocks use absolute block coordinates, base at (0, 0), north negative. `boardToGeneratedMap`
  writes a tile origin from the block bounds plus a one-block margin. Growth west or north lowers the origin;
  `Grid.replaceFromMap` returns the tile shift, and callers shift tower, enemy, and site tile indexes. World
  positions do not move.
- **The stamp log is the layout.** `GameEngine.progressivePlacements` (template, rotation, block x/y, fill) replays
  onto the seeded start with `replayProgressiveBoard`. The main thread replays the same log into its own `Grid`
  (`gameStore.applyProgressiveLayout`) when `layoutGeneration` changes.
- **Holds.** On a wave that is a multiple of the world's placement interval (`themeProgressivePlacementInterval`),
  the engine arms a hold: draws 2 offers (3 with the addon), pauses, and blocks pause and speed input. Placing probes
  the walk mesh on a throwaway grid first, then commits, swaps the grid, builds a new navmesh (rolling back on
  failure), reinstalls the crowd, and leaves the run paused in an undo window. The first unpause applies the pending
  countdown or expiry advance. Rerolls cost gold per wave.
- **Undo.** `undoProgressivePlacement` replays the shorter stamp log, refunds in full any tower the smaller layout has
  no tile for, and hands back the site ids and the offer stream state, so placing the same block again brings the
  same cache, fill blocks, and later offers. Unlocking a cache or claiming any package closes the undo window; an open
  picker blocks it.
- **Legality.** A path block must dock on an open mouth and leave a durable opening (a later path block can still
  extend it). Single-mouth pockets are filled with terrain. `placementLegal` is shared by the offer drawer, the site
  list, the ghost preview, and the commit.
- **Spawns** keep ids across growth; `EnemyManager.reindexSpawns` and `WaveManager.resizeSpawnStatesById` follow
  them. Each emission picks a mouth by weighted round-robin on corridor length to the base.

### Run checkpoints

`onWaveCleared` sends `captureCheckpoint()` through `host.saveCheckpoint`; the main thread keeps one in localStorage
(`ghigs_checkpoint_1`). The engine flushes the persist save first, because the checkpoint counts the run's rewards as
paid. `endGame` sends null. `gameStore.resumeWave`, which `MainThreadHostBindings` writes, is the wave after the stored
checkpoint's when that checkpoint is this run's (it was resumed, or a write succeeded); otherwise it is null, and the
host leaves the other run's checkpoint alone. After a save that storage refused it stores no checkpoint
until a save succeeds. A `RunCheckpoint`
(`src/sim/runCheckpoint.ts`) holds only what the player built and earned at a wave boundary: towers with paid level
costs, base level costs, gold, health, run cards, sites, milestone and boss counters, and for a progressive board its
config, stamp log, and offer stream state.

`loadRunCheckpoint` validates the whole shape with `RunCheckpointSchema` (`content/schemas/runCheckpoint.ts`), so a new
checkpoint field goes in both. A checkpoint that does not validate, whose map no longer exists, or whose progressive
board is not the one the map has now, is dropped with a notice; one whose world fails to load is kept. When the worker
cannot restore a checkpoint it also drops it with a notice, and starts a new run that has nothing to resume.

A run starts only in its own world: `loadSelectedWorld` (`composables/selectedWorld.ts`) goes before any code that
generates a map to play, and tells the player when the world's theme does not load. `replayRun.ts` and `resumeRun.ts`
load the world of their run instead, and compare it with `activeTheme`.

Every way out of the game screen goes through `leaveGame` (`composables/leaveRun.ts`): it starts the navigation again
when browser Back cancels it, because the worker may already be stopped, and `gameStore.leavingRun` lets it past the
leave guard. Save and Quit, in the pause menu and in the dialog that browser Back opens, leaves the run without ending
it, so the checkpoint stays: `leavingRun` is then "keep", and the router sends `keepRun`. The run comes back as it was
at the last cleared wave, not as it was when the player left. While `resumeWave` is null there is nothing to come back
to, and only End Run is offered.

Continue on the main menu (`composables/resumeRun.ts`) restores the world and difficulty, starts the map as a fresh
run would, and passes the checkpoint in the worker `init` message. `restoreCheckpoint` replays the progressive
layout first, then purchases at their paid prices; a level the current unlocks no longer allow comes back as gold.
Because the save is taken before a hold wave's offer is drawn, a restored hold wave reopens the hold with the same
offer.

Boss and milestone gems reach the persist save as they are earned, so after a reload the save is ahead of the
checkpoint. Each persist flush therefore notes on the stored checkpoint what the save already holds from the run
(`RunCheckpoint.banked`), and `awardRunGems`, the one place a run credits gems, does not pay the replayed part again.
While storage refuses the save, the note waits in `gameStore.unsavedBankedRewards`, beside the gems it describes:
Continue in the same tab counts it, the next save that succeeds stores it, and a reload drops it with those gems.
The run's own total and gem breakdown count every reward in full.

## Rendering

The play area is a stack of layers that show the same view rectangle, bottom to top:

1. **Ground SVG** (`.ground-svg`): terrain and path only. It has no camera view box: the browser paints it once per zoom
   level, and the camera moves it with a CSS transform (`render/svg/groundPlacement.ts`), because repainting textures on
   every frame of a pan costs too much. Nothing in it may animate or follow towers and sites. The decoration SVG
   (`.decoration-svg`) above it holds the props and is moved the same way, so a tower that hides a prop repaints one cell
   and no terrain. A vignette `div` lies on both.
2. **Board objects SVG** (`.board-objects-svg`): build-mode marks, base, spawns, sites (`MapSiteLayer.ts`), the
   progressive block preview. Its view box follows the camera, so all of it is painted again on every frame of a pan. Its
   pulsing marks never repaint the terrain.
3. **WebGL world** (`render/pixi/`): unit shadows, tower mounts and turrets, sentries, enemies, shots, particles,
   lightning, stun marks, bars, boss labels, deaths, the Last Stand ring. The container order is in
   `PixiWorldRenderer.init`.
4. **Overlay SVG** (`.overlay-svg`): pointer input, selection, range circles, build preview, upgrade button, medals.

One `requestAnimationFrame` loop in `SvgGameRoot.vue` (`render/renderLoop.ts`) applies the latest snapshot, renders,
and acks. A frame that throws is logged once and still acks, so the run goes on.

- **Camera.** `gameStore.camera` (main thread only) produces a view frame via `render/svg/cameraFrame.ts`. The board
  objects and overlay SVGs take it as `viewBox`; `PixiWorldRenderer.setViewRect` reproduces `xMidYMid meet`. Mouse to world inverts the
  overlay SVG's CTM, so no input code knows about WebGL. While `followsMap` is set the frame fits the map and tweens
  when a progressive board grows.
- **Ground.** `cellRegionOutline.ts` traces connected cells into paths, and `groundMarkup.ts` paints one height level
  after the other: fill, texture, shadow, bank, rim. The shadow and banks a level receives are clipped to it, or they would
  add up on the lower ground beside it. A shadow (`shadowPathData`) is the area a height level covers on its way to the
  south-east, 2.5 units for each step down, and all shadows on one level are one path. A plain moved copy would start with
  steps where walls of different height begin. Its color is the region's `cliff` darkened, because black turns gray on
  sand and snow. A wall that runs off the board takes its shadow along, and a cell that
  touches lower ground only at a corner point casts none there. The lit bank takes the color between `cliff` and `rim` that
  stands out from both surfaces it separates. A corner depends only on the four cells around its grid vertex, so each level
  lies inside the one below. Terrain corners that face the path are cut by `corridorWallInsetWorld`, the same cut the
  corridor walls of the physics have. Textures use world coordinates, which do not move when a progressive board grows.
- **Light on the ground.** `LitStrokePainter` in `groundMarkup.ts` strokes banks, rims, and the board edge. North and west
  sides are lit, south and east sides shaded. Around a corner between the two the tone turns with the direction: a
  gradient in a one-tile pattern that is centered on the grid vertices paints all corners of one shape in one path. Bank
  and rim belong to the topmost level of a wall. Where the ground below a wall changes, the bank follows the curve of the
  corner, so it narrows instead of ending in a step.
- **Props.** `GroundDecorationLayer.ts` puts one on a cell whose `cellHash` is the lowest of its 3 by 3 block: one cell in
  nine, never two that touch. The path uses only half of these cells. Other bits of the hash give the picture, an offset
  of up to 4 units, and a scale from 0.88 to 1. Never read the neighbors' tiles for this, or props jump when a progressive
  board grows. The offset therefore leaves room for a cut corner in every cell. The layer follows `grid.canBuild`, so a
  new tower hides a prop without a new ground string.
- **Units.** Every unit casts a black copy of its texture to the south-east (`spriteShadow.ts`), whatever its heading, so
  unit art carries no shadow. Flyers draw at their true position; height only moves the shadow away. A tower is a mount
  that never turns under a turret that does. `enemyDrawSize.ts` is the one table of enemy sizes: bars, labels, stun
  rings, and deaths follow it, collision radii do not.
- **Animation rules** that both renderers share. `enemyMotion.ts`: walk frames advance with the distance covered along the
  facing. Parked, stunned, and thrown enemies do not step, and a body that is shaken back and forth in a queue has to make
  up for the way back first. A hit is a short dip in size, at most every 0.25 s. `fireClip.ts`: a turret plays discharge,
  settle, rest for a third of its clip each.
- **Interpolation.** `SnapshotClock` measures the snapshot interval and `MotionTrack` keeps each entity's previous and
  latest position and angle, so the world draws one interval behind and moves smoothly whatever the worker cadence.
- **Effect aging.** `snapshotAnimDt` is the simulated time between two rendered snapshots. Effects are drawn first and
  aged after, because one 8× step is longer than a muzzle flash.
- **Textures.** `themeTextures.ts` rasterizes theme SVG frames with mipmaps after resolving `currentColor` and CSS
  variables (an `<img>` sees neither): 256 px, mounts, turrets, the boss, and death frames 512 px on a dense display,
  shots and chips 128 px. A type without art draws a tinted dot, a theme without effect art the old glow, particles, and
  death ring.
- **Visual restraint** (the owner's direction): no red hit flash, bars only when damaged or shielded, small additive
  glows, a base-hit shake of at most 2.5 px on the WebGL layer only.
- **Fallback.** If WebGL init or building the theme textures fails, or `?renderer=svg` was seen this session (`render/rendererChoice.ts`), the SVG
  entity managers in `render/svg/` draw the moving world in the overlay SVG, without shadows, shot art, or death clips.
  The choice is made once before the loop starts. Tower and enemy `<symbol>`s enter the page only then.
- **Minimap.** `TextGameRoot.vue` draws a monospaced text grid plus a canvas overlay from `getLatestSnapshot()` on
  its own loop. It is a passive reader: no worker access, no ack.

## UI

### Stores

| Store | Holds |
|---|---|
| `gameStore` | Snapshot mirror the UI binds to, plus main-thread run UI: camera, hover tile, panel positions, picker cursor, block rotation and site, pending checkpoint, worker reference |
| `persistStore` | Meta progression and preferences in localStorage (`ghigs_save_1`, versioned migration in `persist.ts`), LLM commander configs |
| `uiStore` | Overlays, confirm dialog, notifications, commander selection, debug panel |
| `mapThemeStore` | Default and active theme, theme caches, `resolvedMaps` (the active world's map catalog) |

`persistStore.load` checks the save twice: as written against `SavedDocumentSchema`, where a missing key is fine and a
key with the wrong type is damage, and after migration against `PersistStateSchema`. If either fails, it first copies
the original text to a backup key, then replaces only the damaged entries with their defaults (`repairSavedState`),
because the next save overwrites the original. There are three backup keys (`ghigs_save_1_backup_1` to `_3`): the first
keeps the first damaged copy until Reset Profile, and the other two keep the latest ones. API keys are blanked in the
copies, and Reset Profile deletes them. Nothing reads the backups; they are there for a manual rescue. A migration that
pays gems runs only for the versions before its own, and never for a save whose version is damaged. A save under a
former key (`legacyStorageKeys`) is moved to the current key only while no current save exists.

`uiStore.overlayPausedSim` is the single owner of the pause that overlays take: the first pausing overlay pauses only
a running sim, and the run resumes only when the last one closes. `Space` closes open overlays before it toggles
the sim.

`uiStore.showNotification` is the one way to show a notice, from any screen. `NotificationToast` in `App.vue` draws it
above every dialog. A second notice waits for the first to time out; at most three wait, and the oldest is dropped.

### Keyboard

The mapping was tuned by hand in play and is frozen: change it only on request, and add new keys only in free
left-hand slots (`r` outside a placement hold, `t`, `z`, `v`). Left hand does verbs; right hand does where.

| Key | Action |
|---|---|
| `1`–`8` | Start building a tower type (press again to cancel) |
| `w` / `u` | Upgrade the selected tower or the base |
| `s` | Downgrade; sells at level 1 |
| `e` / `c` | Specialize A / B at level 5 |
| `f` | Cycle targeting |
| `a` / `d` | Slower / faster |
| `q` | Last Stand |
| `g` | Call the next wave early |
| `x` / Esc | Cancel build, clear selection, close overlay, or open the pause menu |
| Space | Pause / resume (closes overlays first) |
| Tab / Shift+Tab | Cycle build type in build mode, else speed |
| Arrows | Move the build cursor or the selection (moving onto a tower selects it); the camera follows near edges |
| Ctrl+Arrows, PgUp/PgDn | Pan, zoom |
| Enter | Press the highlighted build tile (opens a site picker if one is there), confirm dialogs |

Holds and the picker claim keys first: in a placement hold Tab, digits, `r`, arrows, and Enter choose, rotate, move,
and place, while Space, `a`, and `d` are swallowed; in the bonus picker digits pick a card, Tab and Enter walk and
take the option list from `composables/bonusPicker.ts` (shared with `BonusPicker.vue`), and Esc/`x` dismiss. The
key-repeat throttle resets on keyup. Menus have no keyboard navigation framework, on purpose.

Letters act the same with Caps Lock on or Shift held (`gameKey`).

`Input.ts` decides in this order whether a key reaches the game:

- Ctrl, Meta, and Alt combinations belong to the browser, except Ctrl+Arrows.
- A focused text field takes every key. A focused slider, checkbox, or select takes only the keys it uses itself
  (letters and digits included for a select, which jumps to a matching option).
- Enter, Space, Esc/`x`, and the digits act once per press; their repeats are cancelled. Tab, arrows, and the other
  letters repeat.
- Behind the pause menu, help, skill tree, statistics, or a confirm dialog, only Esc/`x`, Space, and Enter on a
  confirm dialog act. The debug panel floats beside the board and stops only the zoom keys and the
  camera following the selection.
- `GameScreen` makes the HUD, shop, and panels `inert` behind those dialogs, so no focused button there takes Enter.
  Put a new panel in that group. Enter on a confirm dialog's own button presses that button; elsewhere it confirms.
- An Enter the game used is cancelled, so it does not also press the button that has focus.

`uiStore.showConfirm` cancels the dialog it replaces, because the worker may be waiting for that dialog's answer.

### Components and CSS

- `GameScreen.vue` composes the game screen and gates most overlays with `v-if`; `BonusPicker`,
  `ProgressivePlacement`, `TowerPanel`, and `BasePanel` are always mounted and gate their own content.
- Floating panels drag by the header through `composables/usePanelDrag.ts` (mouse and touch, viewport clamp while
  dragging, on resize, and on opening). A press on a button in the header is left alone; anything clickable there has to be a real `<button>`.
- Design tokens are CSS custom properties in `App.vue` (`--color-*`, plus `--hud-height`, which `GameHud` measures
  and publishes). Component styles are scoped. `detailPanel.css` is shared and global, so an override in a scoped
  block must repeat the panel class (`.tower-panel .sell-btn`) to win on specificity rather than chunk order.
- `npm run typecheck` runs `vue-tsc`, which checks `.vue` scripts and templates; plain `tsc` skips them. Biome ignores
  unused bindings in `.vue` files (it does not read templates) and the compiler's unused checks are off, so dead code
  in components is found only by tests and review.
- `persistStore.runHistory` is `unknown[]`, written by every past version. Read an entry through
  `parseRunHistoryEntry` (`content/schemas/runHistory.ts`), and replay one through `composables/replayRun.ts`.

### Routes

`/` main menu (theme choice, Continue, custom map dialogs), `/map-select`, `/game`, `/game-over` and `/victory`
(`EndScreen`, with Play Next for campaign maps), `/skill-tree`, `/commanders`, `/history`. `/game` requires a map and
an active theme; without a map (a tab reloaded during a run) it goes to the main menu if a run is saved, else to
`/map-select`.

## Content Packs and Themes

### Packs

`src/content/data/` holds `towers.json`, `enemies.json`, `economy.json`, `maps.json`, `skill-tree.json`. They are
parsed by the Zod schemas in `content/schemas/` and deep-frozen by `loadGameContent`. `getGameContent()` is the only
way to read a pack value; nothing re-exports pack values as constants. Schema types (`TowerMeta`, `EnemyMeta`, …)
are `z.infer` types, so the schema is the type definition.

Numbers, copy, and formula coefficients belong in packs. Code keeps behavior: the loop constants, time scales, the
variant op interpreter, and combat logic. Changing balance: edit the pack, run `npm run check`, measure with
`npm run balance`, and record the reading and reason in `plans/BalanceNotes.md`. Adding a tower needs pack entries,
theme frames for every theme, and any new behavior in `Tower`/`ProjectileManager`.

### Themes

A theme changes only visuals: tower mounts, turrets, and shots; enemy frames; name, color, and icon of each; ground colors,
textures, and decorations per region; base, spawn, and site art; region map art and layout; particle and death art; the
menu background. Gameplay never reads a theme, except that a theme may override
the map catalog (`maps`), merged by `resolveThemeMaps` so each world has its own seeds.

- `render/themes/index.ts` holds `MAP_THEME_MANIFEST` and the lazy loaders. Raw JSON is validated with
  `RawMapThemeSchema`, then `normalizeThemeImages` inlines external SVG refs and copies the `defs` of a tower, an enemy,
  or the effects into each of its frames, because every frame is decoded as its own document.
- `towerPortrait.ts` joins mount and turret into the picture the build bar, the help tab, and the build preview show.
- `*-menu.json` sidecars carry only `menuBackground`, so menu cards never load a full theme.
- Theme art is drawn by the Python package `render/themes/scripts/theme_art/` and written with
  `generate_theme_art.py`, which rewrites only the sections it is asked for. Never edit art in the JSON.
  `MapThemeHowTo.md` is the specification for art and covers adding a theme.
- The skill tree reads the default theme, the game and end screens read the active one, and a history entry reads the
  theme of its own world (the default one until that is loaded).

## Enemy Commanders

An optional brain steers enemies through `llm:*` commands (hold, route, siege a tower, targeting, spawn order).
`commanders/relay.ts` polls `getLatestSnapshot()` at about 4 Hz while the run is playing or paused, posts a reduced
`CommanderSnapshotSlice` to the commander worker, and dispatches returned commands. Brains are pure functions of
observation and memory: Sergeant Stubby (hold, then rush), Commander Stubbs (siege the strongest path tower ahead), and
the LLM brain. A tower blocks its own tile in the nav field, so `towerDistanceToBase` reads the open tiles beside it.
Enemies cannot damage a terrain tower: Stubbs ignores them, and `validateCommand` and the LLM brain refuse an order to
siege one. Stubbs releases enemies that towers have shut in, because default routing attacks the wall in their way
while an ordered siege may be on the far side of it.

The LLM brain (`commanders/llm/`) talks to any OpenAI-compatible endpoint configured in `persistStore.llmCommanders`.
It keeps a transcript of full snapshots and deltas and resets it when the context budget is exceeded. It can hold the
sim clock while a request is in flight (`action:commanderHold`), throttles to `decisionIntervalMs`, and exposes a
chat and log panel (`EnemyChat.vue`). `systemPrompt.ts` states the game rules the model is told; keep it in step
with enemy stats and caps. Switching commanders always releases holds, clears targeting, and clears spawn orders
first. Configs posted to the worker must be plain copies (a Pinia proxy fails `postMessage`).

## Testing

- `tests/unit/sim/` drives a real `GameEngine` with `MockHostBindings` and `createTestThemeBundle()` in the node
  environment; prefer that over mocks for engine behavior. Read expected values from `getGameContent()` instead of
  restating pack numbers.
- `tests/integration/` covers the worker command and snapshot round trip, multi-wave simulation, physics motion, and
  the commander workers.
- `tests/unit/components/` mounts Vue components with Pinia; `tests/setup.ts` provides localStorage, a canvas mock,
  and `performance.now`.
- No test is retried, so a test that fails sometimes is a bug. Wait for the result (`vi.waitUntil`,
  `tests/helpers/navigation.ts`) instead of a fixed time, or use fake timers as the worker round trip does.
- `tests/balance/` (`balanceRunner.ts`, `greedyBot.ts`, `strategyBot.ts`, `matrix.balance.ts`,
  `campaign.balance.ts`) plays whole runs through `applyCommand` with bots and unlock profiles (`fresh`, `mid`,
  `late`, `full`), or the first region as a campaign that spends its gems between maps. The environment variables
  are listed in `plans/BalanceNotes.md`. The bots are a floor on player skill: they do not maze or use buildings.
