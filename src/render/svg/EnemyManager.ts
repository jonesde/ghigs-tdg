import type { EnemySnapshot } from "../../sim/SimulationSnapshot.js";
import { enemyDrawSize } from "../enemyDrawSize.js";
import { attackFrameIndex, EnemyMotion, enemyFlies } from "../enemyMotion.js";
import type { EnemyVisualMeta, MapThemeData } from "../themes/index.js";
import { ENEMY_POOL_SIZE, SVG_NS } from "./types.js";

interface TrackedMotion {
  motion: EnemyMotion;
  seenAt: number;
}

export class EnemyManager {
  private pool: EnemyRenderProxy[] = [];
  // Keyed by enemy id: pool slots follow the list order, so a death moves later enemies to
  // other slots while their steps must continue.
  private motionById: Map<number, TrackedMotion> = new Map();
  private generation = 0;
  // Active run theme + default-theme fallback, passed in by SvgGameRoot. Snapshots
  // carry no animation frames; frame timing is resolved by enemy.type from the same
  // theme objects the <defs> symbols are built from.
  private theme: MapThemeData | null;
  private defaultEnemyVisuals: Record<string, EnemyVisualMeta>;

  constructor(theme: MapThemeData | null = null, defaultEnemyVisuals: Record<string, EnemyVisualMeta> = {}) {
    this.theme = theme;
    this.defaultEnemyVisuals = defaultEnemyVisuals;
  }

  init(layer: SVGGElement): void {
    for (let i = 0; i < ENEMY_POOL_SIZE; i++) {
      const el = document.createElementNS(SVG_NS, "use") as SVGUseElement;
      el.style.visibility = "hidden";
      layer.appendChild(el);

      const proxy = new EnemyRenderProxy(el);
      this.pool.push(proxy);
    }
  }

  // Pool slots are in paint order, so walkers take the first ones and flyers cover them.
  syncFromGameEngine(enemies: EnemySnapshot[]): void {
    this.generation++;
    let proxyIndex = 0;
    for (const drawFlyers of [false, true]) {
      for (const enemy of enemies) {
        if (enemyFlies(enemy) !== drawFlyers) continue;
        if (proxyIndex >= this.pool.length) break;
        const visual = this.resolveEnemyVisual(enemy.type);
        this.pool[proxyIndex]!.sync(enemy, visual, this.observeMotion(enemy));
        proxyIndex++;
      }
    }

    for (let i = proxyIndex; i < this.pool.length; i++) {
      this.pool[i]!.hide();
    }
    for (const [enemyId, tracked] of this.motionById) {
      if (tracked.seenAt !== this.generation) this.motionById.delete(enemyId);
    }
  }

  // Mirrors the worker's spawn-time visual chain (Enemy constructor): the active
  // theme's enemy visual first, else the default-theme visual. Only the animation
  // timing fields are read here; the theme supplier is fixed per run, so the
  // lookup is a plain record read with no allocation.
  private resolveEnemyVisual(enemyType: string): EnemyVisualMeta | null {
    return this.theme?.enemies[enemyType] ?? this.defaultEnemyVisuals[enemyType] ?? null;
  }

  private observeMotion(enemy: EnemySnapshot): EnemyMotion {
    let tracked = this.motionById.get(enemy.id);
    if (!tracked) {
      tracked = { motion: new EnemyMotion(enemy), seenAt: this.generation };
      this.motionById.set(enemy.id, tracked);
    }
    tracked.seenAt = this.generation;
    tracked.motion.observe(enemy);
    return tracked.motion;
  }

  dispose(): void {
    for (const proxy of this.pool) {
      proxy.dispose();
    }
    this.pool = [];
    this.motionById.clear();
  }
}

function enemySpriteId(enemy: EnemySnapshot, visual: EnemyVisualMeta | null, motion: EnemyMotion): string {
  const attack = visual?.attack;
  const attackFrame = attack ? attackFrameIndex(enemy, attack.duration, attack.referenceImages.length) : -1;
  if (attackFrame >= 0) return `enemy-${enemy.type}-attack-f${attackFrame}`;
  const walking = visual?.walking;
  const walkFrame = walking ? motion.walkFrameIndex(enemy, walking.duration, walking.referenceImages.length) : 0;
  return `enemy-${enemy.type}-f${walkFrame}`;
}

class EnemyRenderProxy {
  private el: SVGUseElement;
  // What the element's attributes hold, hidden or not, so a reused slot rewrites only what
  // differs and never keeps the slow filter of the enemy before it.
  private lastSpriteId: string = "";
  private lastTransform: string = "";
  private lastSize: string = "";
  private lastFilter: string = "";

  constructor(el: SVGUseElement) {
    this.el = el;
  }

  sync(enemy: EnemySnapshot, visual: EnemyVisualMeta | null, motion: EnemyMotion): void {
    this.el.style.visibility = "visible";

    const spriteSize = enemyDrawSize(enemy.type) * motion.hitScale(enemy.gameSeconds);
    const halfSize = spriteSize / 2;
    const angleDeg = enemy.angle * (180 / Math.PI);
    const transform = `translate(${enemy.x - halfSize}, ${enemy.y - halfSize}) rotate(${angleDeg}, ${halfSize}, ${halfSize})`;
    if (transform !== this.lastTransform) {
      this.el.setAttribute("transform", transform);
      this.lastTransform = transform;
    }

    const spriteId = enemySpriteId(enemy, visual, motion);
    if (spriteId !== this.lastSpriteId) {
      this.el.setAttribute("href", `#${spriteId}`);
      this.lastSpriteId = spriteId;
    }

    const sizeText = String(spriteSize);
    if (sizeText !== this.lastSize) {
      this.el.setAttribute("width", sizeText);
      this.el.setAttribute("height", sizeText);
      this.lastSize = sizeText;
    }

    if (enemy.slowFactor < 1) {
      const filterLevel = Math.ceil((1 - enemy.slowFactor) * 10);
      const filterValue = `url(#slow-${filterLevel})`;
      if (filterValue !== this.lastFilter) {
        this.el.setAttribute("filter", filterValue);
        this.lastFilter = filterValue;
      }
    } else {
      if (this.lastFilter !== "") {
        this.el.removeAttribute("filter");
        this.lastFilter = "";
      }
    }
  }

  hide(): void {
    this.el.style.visibility = "hidden";
  }

  dispose(): void {
    this.el.remove();
  }
}
