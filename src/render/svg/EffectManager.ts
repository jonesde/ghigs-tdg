import { getGameContent } from "@/content/gameContent.js";
import { LIGHTNING_POOL_SIZE, STUN_POOL_SIZE, SVG_NS, GRID_TILE_SIZE as TILE_SIZE } from "./types.js";

const towerBase = getGameContent().towers.base;

interface LightningEffect {
  startX: number;
  startY: number;
  endX: number;
  endY: number;
  life: number;
  maxLife: number;
  seed: number;
}

interface StunEffect {
  x: number;
  y: number;
  remainingLife: number;
  maxLife: number;
  // The stunned enemy, when the snapshot carried one. The mark centers on that
  // enemy's live position so it stays on the enemy instead of trailing the point
  // the bolt resolved at; null falls back to the shipped x/y.
  targetId: number | null;
}

// Structural view of the enemy a stun mark follows. EnemySnapshot satisfies it.
interface StunTargetView {
  id: number;
  x: number;
  y: number;
}

interface LightningEffectSnapshot {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  simSeconds: number;
}

interface StunEffectSnapshot {
  x: number;
  y: number;
  simSeconds: number;
  targetId?: number;
}

// Minimal structural view of the Grid needed to anchor the splash circle on a
// nearby unoccupied path tile. The main-thread `Grid` (gameStore.grid) satisfies
// this shape structurally, so no import of the sim Grid type is required.
interface SplashGridQuery {
  isPath(x: number, y: number): boolean;
  inBounds(x: number, y: number): boolean;
  blocked: Set<string>;
  worldOriginX?: number;
  worldOriginY?: number;
}

// Structural view of the selected tower that syncUpgradeButton needs. Both
// TowerSnapshot and the sim Tower satisfy it, so callers pass either without a cast.
interface SelectedTowerView {
  x: number;
  y: number;
  type: string;
  level: number;
  id?: string;
  tileX: number;
  tileY: number;
  stats?: { range?: number; splash?: number };
}

const lightningSegments = 5;
const lightningStrokeWidth = 2;
const lightningLifeSeconds = 1 / 3;
const lightningPerpOffset = 6;
const lightningColorPrimary = "#40a0ff";

const stunArcSegments = 8;
const stunArcRadius = 14;
const stunWiggleRange = 4;
const stunFlashHz = 9;
const stunPulseHz = 2;
const stunColorOuter = "#40a0ff";
const stunColorInner = "#ffffff";
const stunStrokeOuter = 2.5;
const stunStrokeInner = 1.5;
const stunStrokeOpacityScale = 0.5;
// How long a stun mark reads for once it lands. Independent of the sim stun
// duration, which is budgeted per enemy and can be far shorter than the flash.
const stunMarkSeconds = 0.3;

export class EffectManager {
  private lightningPool: SVGPolylineElement[] = [];
  private stunPool: SVGGElement[] = [];
  private buildPreviewEl: SVGRectElement | null = null;
  private buildPreviewSpriteEl: SVGUseElement | null = null;
  private rangeCircleEl: SVGCircleElement | null = null;
  private baseRangeCirclePool: SVGCircleElement[] = [];
  private buildRangeCircleEl: SVGCircleElement | null = null;
  private buildBaseRangeCircleEl: SVGCircleElement | null = null;
  // The preview and the selection show at the same time in the normal build flow, so
  // each has its own splash circle, like the range circles.
  private buildSplashCircleEl: SVGCircleElement | null = null;
  private splashCircleEl: SVGCircleElement | null = null;
  private upgradeButtonEl: SVGGElement | null = null;
  private upgradeButtonBgEl: SVGRectElement | null = null;
  private upgradeButtonTextEl: SVGTextElement | null = null;
  private selectedTileRectEl: SVGRectElement | null = null;

  private lightningEffects: Map<string, LightningEffect> = new Map();
  private stunEffects: Map<string, StunEffect> = new Map();
  // Reused expiry scratch: the sync loops collect dead keys here instead of
  // allocating an array per rendered frame. One field per pool so neither loop can
  // disturb the other's pending list.
  private expiringLightningKeys: string[] = [];
  private expiringStunKeys: string[] = [];
  // Live enemy positions by id, rebuilt once per new snapshot. Stun marks read
  // it to stay centered on the enemy they stunned.
  private enemiesById: Map<number, StunTargetView> = new Map();

  private nextLightningId: number = 0;

  private buildPreviewSpriteLastId = "";
  private buildPreviewSpriteLastTransform = "";
  private buildPreviewSpriteLastSize = "";
  private buildPreviewSpriteLastColor = "";
  private lastBuildPreviewKey: string | null = null;
  private lastSelectedTowerId: string | null = null;
  private lastSelectedTowerLevel: number = 0;
  private lastSelectedTowerRange: number = Number.NaN;

  init(layer: SVGGElement): void {
    for (let i = 0; i < LIGHTNING_POOL_SIZE; i++) {
      const polyline = document.createElementNS(SVG_NS, "polyline");
      polyline.setAttribute("fill", "none");
      polyline.setAttribute("stroke", lightningColorPrimary);
      polyline.setAttribute("stroke-width", String(lightningStrokeWidth));
      polyline.setAttribute("stroke-linecap", "round");
      polyline.setAttribute("stroke-linejoin", "round");
      polyline.setAttribute("filter", "url(#glow)");
      polyline.style.visibility = "hidden";
      layer.appendChild(polyline);
      this.lightningPool.push(polyline);
    }

    for (let i = 0; i < STUN_POOL_SIZE; i++) {
      const group = document.createElementNS(SVG_NS, "g");
      group.style.visibility = "hidden";
      layer.appendChild(group);
      this.stunPool.push(group);
    }

    this.buildPreviewEl = document.createElementNS(SVG_NS, "rect");
    this.buildPreviewEl.setAttribute("fill", "rgba(0,255,0,0.3)");
    this.buildPreviewEl.setAttribute("stroke", "none");
    this.buildPreviewEl.style.visibility = "hidden";
    layer.appendChild(this.buildPreviewEl);

    this.buildPreviewSpriteEl = document.createElementNS(SVG_NS, "use");
    this.buildPreviewSpriteEl.style.visibility = "hidden";
    this.buildPreviewSpriteEl.style.opacity = "0.6";
    layer.appendChild(this.buildPreviewSpriteEl);

    this.rangeCircleEl = document.createElementNS(SVG_NS, "circle");
    this.rangeCircleEl.setAttribute("fill", "rgba(0,255,0,0.05)");
    this.rangeCircleEl.setAttribute("stroke", "rgba(255,255,255,0.4)");
    this.rangeCircleEl.setAttribute("stroke-width", "1.5");
    this.rangeCircleEl.style.visibility = "hidden";
    layer.appendChild(this.rangeCircleEl);

    for (let circleIndex = 0; circleIndex < 8; circleIndex++) {
      const circle = document.createElementNS(SVG_NS, "circle");
      circle.setAttribute("fill", "none");
      circle.setAttribute("stroke-width", "1.5");
      circle.style.visibility = "hidden";
      layer.appendChild(circle);
      this.baseRangeCirclePool.push(circle);
    }

    this.buildRangeCircleEl = document.createElementNS(SVG_NS, "circle");
    this.buildRangeCircleEl.setAttribute("fill", "rgba(255,255,255,0.04)");
    this.buildRangeCircleEl.setAttribute("stroke", "rgba(0,255,0,0.6)");
    this.buildRangeCircleEl.setAttribute("stroke-width", "1.5");
    this.buildRangeCircleEl.setAttribute("stroke-dasharray", "4,3");
    this.buildRangeCircleEl.style.visibility = "hidden";
    layer.appendChild(this.buildRangeCircleEl);

    this.buildBaseRangeCircleEl = document.createElementNS(SVG_NS, "circle");
    this.buildBaseRangeCircleEl.setAttribute("fill", "none");
    this.buildBaseRangeCircleEl.setAttribute("stroke", "var(--color-accent)");
    this.buildBaseRangeCircleEl.setAttribute("stroke-opacity", "0.7");
    this.buildBaseRangeCircleEl.setAttribute("stroke-width", "1.5");
    // A tighter dash than the boosted circle's "4 3": at the smallest boost (0.25
    // tiles) the two patterns would otherwise align and read as one ring.
    this.buildBaseRangeCircleEl.setAttribute("stroke-dasharray", "2 4");
    this.buildBaseRangeCircleEl.style.visibility = "hidden";
    layer.appendChild(this.buildBaseRangeCircleEl);

    this.buildSplashCircleEl = this.createSplashCircle(layer);
    this.splashCircleEl = this.createSplashCircle(layer);

    this.upgradeButtonEl = document.createElementNS(SVG_NS, "g");
    this.upgradeButtonEl.style.visibility = "hidden";

    this.upgradeButtonBgEl = document.createElementNS(SVG_NS, "rect");
    this.upgradeButtonBgEl.setAttribute("fill", "var(--color-bg)");
    this.upgradeButtonBgEl.setAttribute("stroke", "var(--color-accent)");
    this.upgradeButtonBgEl.setAttribute("stroke-width", "1");
    this.upgradeButtonBgEl.setAttribute("rx", "2");
    this.upgradeButtonBgEl.setAttribute("ry", "2");
    this.upgradeButtonBgEl.setAttribute("width", "10");
    this.upgradeButtonBgEl.setAttribute("height", "10");
    this.upgradeButtonEl.appendChild(this.upgradeButtonBgEl);

    this.upgradeButtonTextEl = document.createElementNS(SVG_NS, "text");
    this.upgradeButtonTextEl.setAttribute("fill", "#ffffff");
    this.upgradeButtonTextEl.setAttribute("font-size", "8");
    this.upgradeButtonTextEl.setAttribute("font-weight", "bold");
    this.upgradeButtonTextEl.setAttribute("font-family", "sans-serif");
    this.upgradeButtonTextEl.setAttribute("text-anchor", "middle");
    this.upgradeButtonTextEl.setAttribute("dominant-baseline", "central");
    this.upgradeButtonEl.appendChild(this.upgradeButtonTextEl);

    layer.appendChild(this.upgradeButtonEl);

    this.selectedTileRectEl = document.createElementNS(SVG_NS, "rect");
    this.selectedTileRectEl.setAttribute("fill", "none");
    this.selectedTileRectEl.setAttribute("stroke", "var(--color-accent-strong)");
    this.selectedTileRectEl.setAttribute("stroke-width", "2");
    this.selectedTileRectEl.style.visibility = "hidden";
    layer.appendChild(this.selectedTileRectEl);
  }

  private createSplashCircle(layer: SVGGElement): SVGCircleElement {
    const circle = document.createElementNS(SVG_NS, "circle");
    circle.setAttribute("fill", "none");
    circle.setAttribute("stroke", "rgba(255,180,40,0.75)");
    circle.setAttribute("stroke-width", "1.5");
    circle.setAttribute("stroke-dasharray", "3,3");
    circle.style.visibility = "hidden";
    layer.appendChild(circle);
    return circle;
  }

  // `life` is what remains of the effect, so a caller that already spent part of
  // the flash in the worker's effect buffer passes the reduced value: the bolt
  // then fades from where it actually is in its life instead of restarting at
  // full opacity. The collection is capped at the pool size on insert, evicting
  // the oldest — Map iteration is insertion-ordered, so what survives overflow is
  // the newest batch, not the stalest.
  addLightningEffect(startX: number, startY: number, endX: number, endY: number, life: number): string {
    const id = this.generateLightningId();
    const effect: LightningEffect = {
      startX,
      startY,
      endX,
      endY,
      life,
      maxLife: lightningLifeSeconds,
      seed: Math.random() * 1000,
    };
    this.evictOldestLightning();
    this.lightningEffects.set(id, effect);
    return id;
  }

  private evictOldestLightning(): void {
    if (this.lightningEffects.size < LIGHTNING_POOL_SIZE) return;
    const oldest = this.lightningEffects.keys().next();
    if (oldest.done !== true) this.lightningEffects.delete(oldest.value);
  }

  // Keyed on the stunned enemy when the snapshot carried one, so a chain stun
  // refreshes a single mark per enemy instead of minting a new entry every
  // snapshot the enemy shifts by even a tenth of a pixel (the position-keyed form
  // grew to ~18 live entries per stunned enemy, all of them iterated per frame).
  //
  // `remainingLife` is what a *first* insert gets, reduced by the time the mark
  // spent unshown in the worker's buffer. A refresh instead restarts the flash at
  // the full mark duration: it is a new stun application, a distinct event from
  // the one already on screen, and there is no delivery delay left to discount.
  addStunEffect(x: number, y: number, remainingLife: number, targetId: number | null = null): string {
    const key = targetId !== null ? `enemy-${targetId}` : `${x.toFixed(1)},${y.toFixed(1)}`;
    const existing = this.stunEffects.get(key);
    if (existing) {
      existing.remainingLife = stunMarkSeconds;
      existing.x = x;
      existing.y = y;
      existing.targetId = targetId;
      // Re-insert so a refreshed mark counts as the newest and is not evicted
      // ahead of marks that have not been refreshed in this long.
      this.stunEffects.delete(key);
      this.stunEffects.set(key, existing);
      return key;
    }
    const effect: StunEffect = { x, y, remainingLife, maxLife: stunMarkSeconds, targetId };
    this.evictOldestStun();
    this.stunEffects.set(key, effect);
    return key;
  }

  private evictOldestStun(): void {
    if (this.stunEffects.size < STUN_POOL_SIZE) return;
    const oldest = this.stunEffects.keys().next();
    if (oldest.done !== true) this.stunEffects.delete(oldest.value);
  }

  syncFromGameEngine(
    buildTilePos: { tileX: number; tileY: number } | null,
    selectedTowerType: string | null,
    buildPreviewColor: string | null,
    selectedTower: SelectedTowerView | null,
    buildValid: boolean,
    dt: number,
    grid?: SplashGridQuery | null,
    buildRangeTiles?: number | null,
  ): void {
    this.syncLightning(dt);
    this.syncStun(dt);
    this.syncBuildPreview(buildTilePos, selectedTowerType, buildPreviewColor, buildValid, grid, buildRangeTiles);
    this.syncUpgradeButton(selectedTower, grid);
  }

  // Finds the nearest unoccupied path tile to a tower so the splash circle sits
  // where enemies actually walk, rather than on the tower (or a terrain tile).
  // Expands in Chebyshev rings; returns the tile center, or null if none nearby.
  private findSplashAnchor(
    grid: SplashGridQuery,
    towerTileX: number,
    towerTileY: number,
  ): { cx: number; cy: number } | null {
    const excludeKey = `${towerTileX},${towerTileY}`;
    const maxRing = 6;
    for (let ring = 1; ring <= maxRing; ring++) {
      for (let deltaX = -ring; deltaX <= ring; deltaX++) {
        for (let deltaY = -ring; deltaY <= ring; deltaY++) {
          if (Math.abs(deltaX) !== ring && Math.abs(deltaY) !== ring) continue;
          const neighborX = towerTileX + deltaX;
          const neighborY = towerTileY + deltaY;
          if (!grid.inBounds(neighborX, neighborY)) continue;
          if (!grid.isPath(neighborX, neighborY)) continue;
          const tileKey = `${neighborX},${neighborY}`;
          if (tileKey === excludeKey) continue;
          if (grid.blocked.has(tileKey)) continue;
          const originX = grid.worldOriginX ?? 0;
          const originY = grid.worldOriginY ?? 0;
          return {
            cx: originX + neighborX * TILE_SIZE + TILE_SIZE / 2,
            cy: originY + neighborY * TILE_SIZE + TILE_SIZE / 2,
          };
        }
      }
    }
    return null;
  }

  // Effects are sparse (undefined on quiet ticks), so both arrays are optional
  // here: absence means "nothing new this frame", not "clear existing effects".
  // The renderer's own pool ages and hides effects independently.
  syncVisualEffectsFromSnapshot(
    lightningEffects: LightningEffectSnapshot[] | undefined,
    stunEffects: StunEffectSnapshot[] | undefined,
    simSeconds: number,
    enemies: readonly StunTargetView[] | undefined,
  ): void {
    this.enemiesById.clear();
    if (enemies) {
      for (const enemy of enemies) {
        this.enemiesById.set(enemy.id, enemy);
      }
    }

    // An effect whose whole visible life elapsed while it waited in the worker's
    // buffer is dropped on arrival — the ack gate can hold a snapshot across many
    // worker ticks, and a bolt redrawn at full life on a position the world has
    // already left is exactly the lag this ages out.
    for (const bolt of lightningEffects ?? []) {
      const life = lightningLifeSeconds - Math.max(0, simSeconds - bolt.simSeconds);
      if (life <= 0) continue;
      this.addLightningEffect(bolt.x1, bolt.y1, bolt.x2, bolt.y2, life);
    }
    for (const stun of stunEffects ?? []) {
      const life = stunMarkSeconds - Math.max(0, simSeconds - stun.simSeconds);
      if (life <= 0) continue;
      this.addStunEffect(stun.x, stun.y, life, stun.targetId ?? null);
    }
  }

  // Draws, then ages: the insert already discounted the time an effect waited in the
  // worker, so aging first would take the step twice and hide a new bolt at 8x.
  // Aging is its own loop over every entry, so none past the last pool slot can
  // freeze at its current life and hold that slot for the rest of the run.
  private syncLightning(dt: number): void {
    let slotIndex = 0;
    for (const effect of this.lightningEffects.values()) {
      if (slotIndex >= this.lightningPool.length) break;

      const polyline = this.lightningPool[slotIndex]!;
      slotIndex++;

      const points = this.generateLightningPoints(
        effect.startX,
        effect.startY,
        effect.endX,
        effect.endY,
        lightningSegments,
        effect.seed,
      );
      const elapsed = effect.maxLife - effect.life;
      const alpha = Math.max(0, 1 - elapsed / effect.maxLife);

      polyline.setAttribute("points", points);
      polyline.setAttribute("opacity", alpha.toFixed(3));
      polyline.style.visibility = "visible";
    }

    for (let i = slotIndex; i < this.lightningPool.length; i++) {
      this.lightningPool[i]!.style.visibility = "hidden";
    }

    const expiring = this.expiringLightningKeys;
    expiring.length = 0;
    for (const [id, effect] of this.lightningEffects) {
      effect.life -= dt;
      if (effect.life <= 0) expiring.push(id);
    }
    for (const id of expiring) {
      this.lightningEffects.delete(id);
    }
  }

  private generateLightningPoints(
    startX: number,
    startY: number,
    endX: number,
    endY: number,
    segments: number,
    seed: number,
  ): string {
    const deltaX = endX - startX;
    const deltaY = endY - startY;
    const length = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
    if (length === 0) {
      return `${startX.toFixed(1)},${startY.toFixed(1)}`;
    }

    const perpX = -deltaY / length;
    const perpY = deltaX / length;
    const stepX = deltaX / (segments + 1);
    const stepY = deltaY / (segments + 1);

    const points: string[] = [];
    points.push(`${startX.toFixed(1)},${startY.toFixed(1)}`);

    for (let i = 1; i <= segments; i++) {
      const baseX = startX + stepX * i;
      const baseY = startY + stepY * i;
      const randomOffset = ((Math.sin(seed + i * 7.3) * 0.5 + 0.5) * 2 - 1) * lightningPerpOffset;
      const offsetX = perpX * randomOffset;
      const offsetY = perpY * randomOffset;
      points.push(`${(baseX + offsetX).toFixed(1)},${(baseY + offsetY).toFixed(1)}`);
    }

    points.push(`${endX.toFixed(1)},${endY.toFixed(1)}`);
    return points.join(" ");
  }

  private syncStun(dt: number): void {
    let slotIndex = 0;
    for (const effect of this.stunEffects.values()) {
      if (slotIndex >= this.stunPool.length) break;

      const group = this.stunPool[slotIndex]!;
      slotIndex++;
      if (group.childNodes.length === 0) {
        this.initStunGroup(group);
      }

      const elapsed = effect.maxLife - effect.remainingLife;
      const lifeRatio = Math.max(0, effect.remainingLife / effect.maxLife);

      const points = this.generateStunArcPoints(0, 0, stunArcSegments, elapsed);

      const outerArc = group.childNodes[0] as SVGPolylineElement;
      const innerArc = group.childNodes[1] as SVGPolylineElement;

      outerArc.setAttribute("points", points);
      innerArc.setAttribute("points", points);

      const outerOpacity = (0.35 + 0.15 * Math.sin(elapsed * stunPulseHz * Math.PI * 2)) * stunStrokeOpacityScale;
      outerArc.setAttribute("opacity", outerOpacity.toFixed(3));

      const flash = Math.sin(elapsed * stunFlashHz * Math.PI * 2) > 0.2;
      const innerOpacity = (flash ? 1.0 : 0.08) * stunStrokeOpacityScale;
      innerArc.setAttribute("opacity", innerOpacity.toFixed(3));

      // A mark with a live enemy follows it; without one (or once the enemy has
      // left the snapshot's enemy list) it stays where the bolt resolved.
      const target = effect.targetId === null ? undefined : this.enemiesById.get(effect.targetId);
      const drawX = target?.x ?? effect.x;
      const drawY = target?.y ?? effect.y;

      group.setAttribute("transform", `translate(${drawX.toFixed(1)}, ${drawY.toFixed(1)})`);
      group.setAttribute("opacity", lifeRatio.toFixed(3));
      group.style.visibility = "visible";
    }

    for (let i = slotIndex; i < this.stunPool.length; i++) {
      this.stunPool[i]!.style.visibility = "hidden";
    }

    const expiring = this.expiringStunKeys;
    expiring.length = 0;
    for (const [key, effect] of this.stunEffects) {
      effect.remainingLife -= dt;
      if (effect.remainingLife <= 0) expiring.push(key);
    }
    for (const key of expiring) {
      this.stunEffects.delete(key);
    }
  }

  private generateStunArcPoints(centerX: number, centerY: number, segments: number, timeSeed: number): string {
    const points: string[] = [];
    let firstPoint = "";
    for (let i = 0; i < segments; i++) {
      const baseAngle = (i / segments) * Math.PI * 2 - Math.PI / 2;
      const baseX = centerX + Math.cos(baseAngle) * stunArcRadius;
      const baseY = centerY + Math.sin(baseAngle) * stunArcRadius;
      const tangentX = -Math.sin(baseAngle);
      const tangentY = Math.cos(baseAngle);
      const jitter = (Math.sin(timeSeed + i * 3.7) * 0.5 + 0.5) * 2 - 1;
      const offsetX = tangentX * jitter * stunWiggleRange;
      const offsetY = tangentY * jitter * stunWiggleRange;
      const point = `${(baseX + offsetX).toFixed(1)},${(baseY + offsetY).toFixed(1)}`;
      if (i === 0) {
        firstPoint = point;
      }
      points.push(point);
    }
    points.push(firstPoint);
    return points.join(" ");
  }

  private initStunGroup(group: SVGGElement): void {
    const outerArc = document.createElementNS(SVG_NS, "polyline") as SVGPolylineElement;
    outerArc.setAttribute("fill", "none");
    outerArc.setAttribute("stroke", stunColorOuter);
    outerArc.setAttribute("stroke-width", String(stunStrokeOuter));
    outerArc.setAttribute("stroke-linecap", "round");
    outerArc.setAttribute("stroke-linejoin", "round");
    outerArc.setAttribute("filter", "url(#glow)");
    group.appendChild(outerArc);

    const innerArc = document.createElementNS(SVG_NS, "polyline") as SVGPolylineElement;
    innerArc.setAttribute("fill", "none");
    innerArc.setAttribute("stroke", stunColorInner);
    innerArc.setAttribute("stroke-width", String(stunStrokeInner));
    innerArc.setAttribute("stroke-linecap", "round");
    innerArc.setAttribute("stroke-linejoin", "round");
    // No glow on the inner arc: its points are rewritten every rendered frame, and
    // a feGaussianBlur+feMerge per arc doubled the filter work during a lightning
    // barrage for a 1.5px white line the blurred 2.5px outer arc already carries.
    group.appendChild(innerArc);
  }

  private syncBuildPreview(
    buildTilePos: { tileX: number; tileY: number } | null,
    selectedTowerType: string | null,
    buildPreviewColor: string | null,
    buildValid: boolean,
    grid?: SplashGridQuery | null,
    buildRangeTiles?: number | null,
  ): void {
    const originX = grid?.worldOriginX ?? 0;
    const originY = grid?.worldOriginY ?? 0;
    const posKey = buildTilePos ? `${buildTilePos.tileX},${buildTilePos.tileY}` : "";
    const rangeKey = buildRangeTiles == null ? "" : String(buildRangeTiles);
    const signature = `${posKey}|${selectedTowerType ?? ""}|${buildValid ? 1 : 0}|${originX},${originY}|${rangeKey}`;
    if (signature === this.lastBuildPreviewKey) return;
    this.lastBuildPreviewKey = signature;
    if (selectedTowerType && buildTilePos) {
      const tileX = originX + buildTilePos.tileX * TILE_SIZE;
      const tileY = originY + buildTilePos.tileY * TILE_SIZE;
      const centerX = tileX + TILE_SIZE / 2;
      const centerY = tileY + TILE_SIZE / 2;

      if (this.buildPreviewEl) {
        this.buildPreviewEl.style.visibility = "visible";
        this.buildPreviewEl.setAttribute("transform", `translate(${tileX}, ${tileY})`);
        this.buildPreviewEl.setAttribute("width", String(TILE_SIZE));
        this.buildPreviewEl.setAttribute("height", String(TILE_SIZE));
        this.buildPreviewEl.setAttribute("fill", buildValid ? "rgba(0,255,0,0.3)" : "rgba(255,0,0,0.3)");
      }

      if (this.buildPreviewSpriteEl) {
        this.buildPreviewSpriteEl.style.visibility = "visible";
        const spriteId = `tower-${selectedTowerType}-f0`;
        if (spriteId !== this.buildPreviewSpriteLastId) {
          this.buildPreviewSpriteEl.setAttribute("href", `#${spriteId}`);
          this.buildPreviewSpriteLastId = spriteId;
        }
        const previewSize = TILE_SIZE * 0.56;
        const halfPreview = previewSize / 2;
        const spriteTransform = `translate(${centerX - halfPreview}, ${centerY - halfPreview})`;
        if (spriteTransform !== this.buildPreviewSpriteLastTransform) {
          this.buildPreviewSpriteEl.setAttribute("transform", spriteTransform);
          this.buildPreviewSpriteLastTransform = spriteTransform;
        }
        const sizeStr = String(previewSize);
        if (sizeStr !== this.buildPreviewSpriteLastSize) {
          this.buildPreviewSpriteEl.setAttribute("width", sizeStr);
          this.buildPreviewSpriteEl.setAttribute("height", sizeStr);
          this.buildPreviewSpriteLastSize = sizeStr;
        }
        if (buildValid) {
          if (buildPreviewColor && buildPreviewColor !== this.buildPreviewSpriteLastColor) {
            this.buildPreviewSpriteEl.style.color = buildPreviewColor;
            this.buildPreviewSpriteLastColor = buildPreviewColor;
          }
        } else {
          const redColor = "rgba(255,0,0,0.8)";
          if (redColor !== this.buildPreviewSpriteLastColor) {
            this.buildPreviewSpriteEl.style.color = redColor;
            this.buildPreviewSpriteLastColor = redColor;
          }
        }
      }

      const baseRangeTiles = towerBase[selectedTowerType]?.range ?? 3.5;
      const rangeTiles = buildRangeTiles != null ? buildRangeTiles : baseRangeTiles;

      if (this.buildRangeCircleEl) {
        this.buildRangeCircleEl.style.visibility = "visible";
        this.buildRangeCircleEl.setAttribute("transform", `translate(${centerX}, ${centerY})`);
        const rangePx = rangeTiles * TILE_SIZE;
        this.buildRangeCircleEl.setAttribute("r", String(rangePx));
        this.buildRangeCircleEl.setAttribute("stroke", buildValid ? "rgba(0,255,0,0.6)" : "rgba(255,0,0,0.6)");
      }

      if (this.buildBaseRangeCircleEl) {
        if (rangeTiles > baseRangeTiles) {
          this.buildBaseRangeCircleEl.style.visibility = "visible";
          this.buildBaseRangeCircleEl.setAttribute("transform", `translate(${centerX}, ${centerY})`);
          this.buildBaseRangeCircleEl.setAttribute("r", String(baseRangeTiles * TILE_SIZE));
        } else {
          this.buildBaseRangeCircleEl.style.visibility = "hidden";
        }
      }

      const splashTiles = towerBase[selectedTowerType]?.splash ?? 0;
      if (this.buildSplashCircleEl) {
        if (splashTiles > 0) {
          this.buildSplashCircleEl.style.visibility = "visible";
          // Splash circle sits one tile above the preview so it does not overlap
          // the centered range circle, keeping the two radii visually distinct.
          this.buildSplashCircleEl.setAttribute("transform", `translate(${centerX}, ${centerY - TILE_SIZE})`);
          this.buildSplashCircleEl.setAttribute("r", String(splashTiles * TILE_SIZE));
          this.buildSplashCircleEl.setAttribute("stroke", buildValid ? "rgba(255,180,40,0.75)" : "rgba(255,0,0,0.6)");
        } else {
          this.buildSplashCircleEl.style.visibility = "hidden";
        }
      }
    } else {
      if (this.buildPreviewEl) {
        this.buildPreviewEl.style.visibility = "hidden";
      }
      if (this.buildPreviewSpriteEl) {
        this.buildPreviewSpriteEl.style.visibility = "hidden";
      }
      if (this.buildRangeCircleEl) {
        this.buildRangeCircleEl.style.visibility = "hidden";
      }
      if (this.buildBaseRangeCircleEl) {
        this.buildBaseRangeCircleEl.style.visibility = "hidden";
      }
      if (this.buildSplashCircleEl) {
        this.buildSplashCircleEl.style.visibility = "hidden";
      }
    }
  }

  private syncUpgradeButton(tower: SelectedTowerView | null, grid?: SplashGridQuery | null): void {
    if (tower) {
      const towerId = tower.id ?? null;
      const statsRange = tower.stats?.range;
      const rangeGrowth = getGameContent().towers.tuning.levelRangeMult ** (tower.level - 1);
      const baseRangeTiles = (towerBase[tower.type]?.range ?? 3.5) * rangeGrowth;
      const rangeTiles = typeof statsRange === "number" ? statsRange : baseRangeTiles;
      const cached =
        towerId !== null &&
        towerId === this.lastSelectedTowerId &&
        tower.level === this.lastSelectedTowerLevel &&
        rangeTiles === this.lastSelectedTowerRange;
      if (!cached) {
        this.lastSelectedTowerId = towerId;
        this.lastSelectedTowerLevel = tower.level;
        this.lastSelectedTowerRange = rangeTiles;
        if (this.upgradeButtonEl) {
          this.upgradeButtonEl.style.visibility = "visible";
          const buttonX = tower.x + TILE_SIZE / 2 - 12;
          const buttonY = tower.y - TILE_SIZE / 2 + 2;
          this.upgradeButtonEl.setAttribute("transform", `translate(${buttonX}, ${buttonY})`);

          if (this.upgradeButtonBgEl) {
            this.upgradeButtonBgEl.setAttribute("x", "0");
            this.upgradeButtonBgEl.setAttribute("y", "0");
            this.upgradeButtonBgEl.setAttribute("width", "10");
            this.upgradeButtonBgEl.setAttribute("height", "10");
          }

          if (this.upgradeButtonTextEl) {
            this.upgradeButtonTextEl.setAttribute("x", "5");
            this.upgradeButtonTextEl.setAttribute("y", "5");
            this.upgradeButtonTextEl.textContent = "^";
          }
        }

        if (this.selectedTileRectEl) {
          this.selectedTileRectEl.style.visibility = "visible";
          const originX = grid?.worldOriginX ?? 0;
          const originY = grid?.worldOriginY ?? 0;
          const tileX = originX + Math.floor((tower.x - originX) / TILE_SIZE) * TILE_SIZE + 1;
          const tileY = originY + Math.floor((tower.y - originY) / TILE_SIZE) * TILE_SIZE + 1;
          this.selectedTileRectEl.setAttribute("transform", `translate(${tileX}, ${tileY})`);
          this.selectedTileRectEl.setAttribute("width", String(TILE_SIZE - 2));
          this.selectedTileRectEl.setAttribute("height", String(TILE_SIZE - 2));
        }

        if (this.rangeCircleEl) {
          this.rangeCircleEl.style.visibility = "visible";
          this.rangeCircleEl.setAttribute("transform", `translate(${tower.x}, ${tower.y})`);
          this.rangeCircleEl.setAttribute("r", String(rangeTiles * TILE_SIZE));
          this.rangeCircleEl.setAttribute("stroke", "rgba(0,255,0,0.6)");
        }
      }

      // Splash circle: recomputed every frame because its anchor depends on nearby
      // path-tile occupancy, which changes when towers are built/sold around it.
      const splashTiles = tower.stats?.splash ?? 0;
      if (this.splashCircleEl) {
        if (splashTiles > 0) {
          const anchor = (grid ? this.findSplashAnchor(grid, tower.tileX, tower.tileY) : null) ?? {
            cx: tower.x,
            cy: tower.y,
          };
          this.splashCircleEl.style.visibility = "visible";
          this.splashCircleEl.setAttribute("transform", `translate(${anchor.cx}, ${anchor.cy})`);
          this.splashCircleEl.setAttribute("r", String(splashTiles * TILE_SIZE));
        } else {
          this.splashCircleEl.style.visibility = "hidden";
        }
      }
    } else {
      this.lastSelectedTowerId = null;
      this.lastSelectedTowerRange = Number.NaN;
      if (this.upgradeButtonEl) {
        this.upgradeButtonEl.style.visibility = "hidden";
      }
      if (this.selectedTileRectEl) {
        this.selectedTileRectEl.style.visibility = "hidden";
      }
      if (this.rangeCircleEl) {
        this.rangeCircleEl.style.visibility = "hidden";
      }
      if (this.splashCircleEl) {
        this.splashCircleEl.style.visibility = "hidden";
      }
    }
  }

  // Shows the shared upgrade button and the 3×3 highlight after tower sync has
  // hidden them (the base is not a Tower). Hides only the sentry range circles
  // when a real tower is selected, so it does not clear that tower's button.
  // showUpgradeButton is false in build mode: the base can now be selected
  // while a build type is active, but both upgrade-button hit tests refuse to
  // act then, so the button would render inert.
  syncBaseSelection(
    defense:
      | {
          shortStats: { range: number } | null;
          longStats: { range: number } | null;
          sentries: { x: number; y: number; sprite: "basic" | "sniper" }[];
        }
      | undefined,
    selected: boolean,
    anchor: { x: number; y: number; tileX: number; tileY: number; originX: number; originY: number } | null,
    showUpgradeButton: boolean,
  ): void {
    const show = selected && defense != null && anchor != null;
    if (!show) {
      for (const circle of this.baseRangeCirclePool) circle.style.visibility = "hidden";
      return;
    }
    if (this.rangeCircleEl) this.rangeCircleEl.style.visibility = "hidden";
    if (this.upgradeButtonEl) {
      if (showUpgradeButton) {
        this.upgradeButtonEl.style.visibility = "visible";
        const buttonX = anchor.x + TILE_SIZE / 2 - 12;
        const buttonY = anchor.y - TILE_SIZE / 2 + 2;
        this.upgradeButtonEl.setAttribute("transform", `translate(${buttonX}, ${buttonY})`);
      } else {
        this.upgradeButtonEl.style.visibility = "hidden";
      }
    }
    if (this.selectedTileRectEl) {
      this.selectedTileRectEl.style.visibility = "visible";
      const rectX = anchor.originX + (anchor.tileX - 1) * TILE_SIZE + 1;
      const rectY = anchor.originY + (anchor.tileY - 1) * TILE_SIZE + 1;
      this.selectedTileRectEl.setAttribute("transform", `translate(${rectX}, ${rectY})`);
      this.selectedTileRectEl.setAttribute("width", String(TILE_SIZE * 3 - 2));
      this.selectedTileRectEl.setAttribute("height", String(TILE_SIZE * 3 - 2));
    }
    let circleIndex = 0;
    const sentries = defense.sentries;
    for (const sentry of sentries) {
      const stats = sentry.sprite === "basic" ? defense.shortStats : defense.longStats;
      if (stats && circleIndex < this.baseRangeCirclePool.length) {
        const circle = this.baseRangeCirclePool[circleIndex]!;
        circle.style.visibility = "visible";
        circle.setAttribute("stroke", sentry.sprite === "basic" ? "rgba(0,255,0,0.6)" : "rgba(255,180,40,0.55)");
        circle.removeAttribute("stroke-dasharray");
        circle.setAttribute("transform", `translate(${sentry.x}, ${sentry.y})`);
        circle.setAttribute("r", String(stats.range * TILE_SIZE));
        circleIndex++;
      }
    }
    for (let index = circleIndex; index < this.baseRangeCirclePool.length; index++) {
      this.baseRangeCirclePool[index]!.style.visibility = "hidden";
    }
  }

  private generateLightningId(): string {
    this.nextLightningId += 1;
    return `lightning-${this.nextLightningId}`;
  }

  dispose(): void {
    for (const polyline of this.lightningPool) {
      if (polyline.parentNode) {
        polyline.parentNode.removeChild(polyline);
      }
    }
    for (const group of this.stunPool) {
      if (group.parentNode) {
        group.parentNode.removeChild(group);
      }
    }
    if (this.buildPreviewEl?.parentNode) {
      this.buildPreviewEl.parentNode.removeChild(this.buildPreviewEl);
    }
    if (this.buildPreviewSpriteEl?.parentNode) {
      this.buildPreviewSpriteEl.parentNode.removeChild(this.buildPreviewSpriteEl);
    }
    if (this.rangeCircleEl?.parentNode) {
      this.rangeCircleEl.parentNode.removeChild(this.rangeCircleEl);
    }
    for (const circle of this.baseRangeCirclePool) {
      if (circle.parentNode) circle.parentNode.removeChild(circle);
    }
    this.baseRangeCirclePool = [];
    if (this.buildRangeCircleEl?.parentNode) {
      this.buildRangeCircleEl.parentNode.removeChild(this.buildRangeCircleEl);
    }
    if (this.buildBaseRangeCircleEl?.parentNode) {
      this.buildBaseRangeCircleEl.parentNode.removeChild(this.buildBaseRangeCircleEl);
    }
    if (this.buildSplashCircleEl?.parentNode) {
      this.buildSplashCircleEl.parentNode.removeChild(this.buildSplashCircleEl);
    }
    if (this.splashCircleEl?.parentNode) {
      this.splashCircleEl.parentNode.removeChild(this.splashCircleEl);
    }
    if (this.upgradeButtonEl?.parentNode) {
      this.upgradeButtonEl.parentNode.removeChild(this.upgradeButtonEl);
    }
    if (this.selectedTileRectEl?.parentNode) {
      this.selectedTileRectEl.parentNode.removeChild(this.selectedTileRectEl);
    }
    this.lightningPool = [];
    this.stunPool = [];
    this.lightningEffects.clear();
    this.stunEffects.clear();
    this.enemiesById.clear();
    this.expiringLightningKeys.length = 0;
    this.expiringStunKeys.length = 0;
  }
}
