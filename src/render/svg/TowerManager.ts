import { getGameContent } from "@/content/gameContent.js";
import { fireClipFrameIndex } from "@/render/fireClip.js";
import type { MapThemeAnimation, MapThemeData, TowerVisualMeta } from "@/render/themes/index.js";
import type { BaseSentrySnapshot, TowerSnapshot } from "../../sim/SimulationSnapshot.js";
import { GRID_TILE_SIZE, SVG_NS } from "./types.js";

// Puts the muzzle, at the edge of the turret's box, where the sim starts the shot.
const turretDrawSize = GRID_TILE_SIZE * 0.9;
const sentryDrawSize = GRID_TILE_SIZE * 0.5;

const pipSilverFill = "#c0c0c0";
const pipGoldFill = "#ffd84d";
const pipGoldFirstIndex = 3;

function pipFillForIndex(pipIndex: number): string {
  return pipIndex >= pipGoldFirstIndex ? pipGoldFill : pipSilverFill;
}

// Theme visual pair for one base-turret sprite ("basic" corners, "sniper" edges).
export interface SentryVisual {
  animation: MapThemeAnimation | null;
  color: string;
}

export class TowerManager {
  private layer: SVGGElement | null = null;
  private mountGroup: SVGGElement | null = null;
  private towerMap: Map<string, TowerRenderProxy> = new Map();
  private pipMap: Map<string, SVGCircleElement[]> = new Map();
  private activeIds: Set<string> = new Set();
  private sentryTurrets: TurretElement[] = [];
  private basePipEls: SVGCircleElement[] = [];
  // Fire animation timing is resolved by tower type from the run theme, the same
  // object the <defs> symbols are built from, so the snapshot carries no frame payload.
  private theme: MapThemeData | null;

  constructor(theme: MapThemeData | null = null) {
    this.theme = theme;
  }

  // The caller's layer also holds the enemies. Both groups go in front of the existing
  // children, because towers paint under enemies, and all mounts paint under all turrets.
  init(entityLayer: SVGGElement): void {
    this.mountGroup = document.createElementNS(SVG_NS, "g") as SVGGElement;
    this.layer = document.createElementNS(SVG_NS, "g") as SVGGElement;
    entityLayer.prepend(this.mountGroup, this.layer);
  }

  syncFromGameEngine(towers: TowerSnapshot[], dt: number): void {
    if (!this.layer || !this.mountGroup) return;

    this.activeIds.clear();
    const activeIds = this.activeIds;

    for (const tower of towers) {
      const towerId = tower.id;
      activeIds.add(towerId);

      if (!this.towerMap.has(towerId)) {
        this.towerMap.set(towerId, new TowerRenderProxy(this.mountGroup, this.layer));
      }

      const proxy = this.towerMap.get(towerId) as TowerRenderProxy;
      proxy.sync(tower, this.theme?.towers[tower.type] ?? null, dt);

      const pipCount = Math.max(0, tower.level - 1);
      let pips = this.pipMap.get(towerId);
      if (!pips) {
        pips = [];
        this.pipMap.set(towerId, pips);
      }

      while (pips.length < pipCount) {
        const pip = document.createElementNS(SVG_NS, "circle");
        pip.setAttribute("r", "2");
        // Dark ring so the light silver/gold fill stays readable on pale tiles.
        // Width stays under the 5-unit pip spacing so neighboring rings do not merge.
        pip.setAttribute("stroke", "#1a140c");
        pip.setAttribute("stroke-width", "0.75");
        pip.style.visibility = "hidden";
        this.layer.appendChild(pip);
        pips.push(pip);
      }

      while (pips.length > pipCount) {
        const removed = pips.pop() as SVGCircleElement;
        if (removed.parentNode) {
          removed.parentNode.removeChild(removed);
        }
      }

      for (let p = 0; p < pips.length; p++) {
        const pip = pips[p]!;
        pip.style.visibility = "visible";
        const pipX = tower.x + (p - (pipCount - 1) / 2) * 5;
        const pipY = tower.y + 12;
        const pipTransform = `translate(${pipX}, ${pipY})`;
        if (pip.getAttribute("transform") !== pipTransform) {
          pip.setAttribute("transform", pipTransform);
        }
        const pipFill = pipFillForIndex(p);
        if (pip.getAttribute("fill") !== pipFill) {
          pip.setAttribute("fill", pipFill);
        }
      }
    }

    for (const [towerId, proxy] of this.towerMap) {
      if (!activeIds.has(towerId)) {
        proxy.dispose();
        this.towerMap.delete(towerId);
      }
    }

    for (const [towerId, pips] of this.pipMap) {
      if (!activeIds.has(towerId)) {
        for (const pip of pips) {
          if (pip.parentNode) {
            pip.parentNode.removeChild(pip);
          }
        }
        this.pipMap.delete(towerId);
      }
    }
  }

  syncBaseSentries(
    sentries: BaseSentrySnapshot[],
    level: number,
    baseCenter: { x: number; y: number } | null,
    shortVisual: SentryVisual,
    longVisual: SentryVisual,
    dt: number,
  ): void {
    if (!this.layer) return;
    while (this.sentryTurrets.length < sentries.length) {
      this.sentryTurrets.push(new TurretElement(this.layer, sentryDrawSize));
    }
    for (let index = 0; index < this.sentryTurrets.length; index++) {
      const sentry = sentries[index];
      const turret = this.sentryTurrets[index]!;
      if (!sentry) {
        turret.hide();
      } else {
        const visual = sentry.sprite === "basic" ? shortVisual : longVisual;
        turret.sync(sentry, sentry.sprite, visual.animation, visual.color, dt);
      }
    }

    const pipCount = baseCenter ? Math.max(0, level - 1) : 0;
    while (this.basePipEls.length < pipCount) {
      const pip = document.createElementNS(SVG_NS, "circle");
      pip.setAttribute("r", "2");
      pip.setAttribute("stroke", "#1a140c");
      pip.setAttribute("stroke-width", "0.75");
      pip.style.visibility = "hidden";
      this.layer.appendChild(pip);
      this.basePipEls.push(pip);
    }
    for (let pipIndex = 0; pipIndex < this.basePipEls.length; pipIndex++) {
      const pip = this.basePipEls[pipIndex]!;
      if (pipIndex >= pipCount || !baseCenter) {
        pip.style.visibility = "hidden";
        continue;
      }
      pip.style.visibility = "visible";
      const pipX = baseCenter.x + (pipIndex - (pipCount - 1) / 2) * 5;
      const pipY = baseCenter.y + GRID_TILE_SIZE * 1.5 + 4;
      const pipTransform = `translate(${pipX}, ${pipY})`;
      if (pip.getAttribute("transform") !== pipTransform) pip.setAttribute("transform", pipTransform);
      const pipFill = pipFillForIndex(pipIndex);
      if (pip.getAttribute("fill") !== pipFill) pip.setAttribute("fill", pipFill);
    }
  }

  dispose(): void {
    if (!this.layer) return;

    for (const proxy of this.towerMap.values()) {
      proxy.dispose();
    }
    this.towerMap.clear();

    for (const pips of this.pipMap.values()) {
      for (const pip of pips) {
        if (pip.parentNode) {
          pip.parentNode.removeChild(pip);
        }
      }
    }
    this.pipMap.clear();

    for (const turret of this.sentryTurrets) turret.dispose();
    this.sentryTurrets = [];
    for (const pip of this.basePipEls) {
      if (pip.parentNode) pip.parentNode.removeChild(pip);
    }
    this.basePipEls = [];

    this.mountGroup?.remove();
    this.layer.remove();
    this.mountGroup = null;
    this.layer = null;
  }
}

// One rotating <use>: a tower's turret or a base sentry. It plays the fire clip when the
// worker stamps a new shot.
class TurretElement {
  private readonly element: SVGUseElement;
  private lastSpriteId = "";
  private lastTransform = "";
  private lastColor = "";
  private lastSeenFireAnimTime = 0;
  private clipElapsed = Number.POSITIVE_INFINITY;

  constructor(
    layer: SVGGElement,
    private readonly drawSize: number,
  ) {
    this.element = document.createElementNS(SVG_NS, "use") as SVGUseElement;
    this.element.setAttribute("width", String(drawSize));
    this.element.setAttribute("height", String(drawSize));
    layer.appendChild(this.element);
  }

  // Draws, then ages: at 8x one step is longer than the whole clip.
  sync(
    turret: { x: number; y: number; angle: number; fireAnimTime: number },
    towerType: string,
    animation: MapThemeAnimation | null,
    color: string,
    dt: number,
  ): void {
    if (!animation) {
      this.hide();
      return;
    }
    this.element.style.visibility = "visible";
    if (color !== this.lastColor) {
      this.element.style.color = color;
      this.lastColor = color;
    }
    if (turret.fireAnimTime > 0 && turret.fireAnimTime !== this.lastSeenFireAnimTime) {
      this.lastSeenFireAnimTime = turret.fireAnimTime;
      this.clipElapsed = 0;
    }
    const { duration, referenceImages } = animation;
    const spriteId = `tower-${towerType}-f${fireClipFrameIndex(this.clipElapsed, duration, referenceImages.length)}`;
    this.clipElapsed += dt;
    if (spriteId !== this.lastSpriteId) {
      this.element.setAttribute("href", `#${spriteId}`);
      this.lastSpriteId = spriteId;
    }
    const halfSize = this.drawSize / 2;
    const rotationDeg = (turret.angle || 0) * (180 / Math.PI);
    const transform = `translate(${turret.x - halfSize}, ${turret.y - halfSize}) rotate(${rotationDeg}, ${halfSize}, ${halfSize})`;
    if (transform !== this.lastTransform) {
      this.element.setAttribute("transform", transform);
      this.lastTransform = transform;
    }
  }

  setOpacity(opacity: string): void {
    this.element.style.opacity = opacity;
  }

  hide(): void {
    this.element.style.visibility = "hidden";
  }

  dispose(): void {
    this.element.remove();
  }
}

class TowerRenderProxy {
  private readonly mountElement: SVGUseElement;
  private readonly turret: TurretElement;
  private lastMountId = "";
  private lastMountTransform = "";

  constructor(mountGroup: SVGGElement, turretGroup: SVGGElement) {
    this.mountElement = document.createElementNS(SVG_NS, "use") as SVGUseElement;
    this.mountElement.setAttribute("width", String(GRID_TILE_SIZE));
    this.mountElement.setAttribute("height", String(GRID_TILE_SIZE));
    mountGroup.appendChild(this.mountElement);
    this.turret = new TurretElement(turretGroup, turretDrawSize);
  }

  sync(tower: TowerSnapshot, visual: TowerVisualMeta | null, dt: number): void {
    const opacity = tower.isGhost ? String(getGameContent().towers.tuning.ghostOpacity) : "1";
    this.turret.sync(tower, tower.type, visual?.animation ?? null, tower.color, dt);
    this.turret.setOpacity(opacity);

    this.mountElement.style.visibility = visual?.mount ? "visible" : "hidden";
    if (!visual?.mount) return;
    this.mountElement.style.opacity = opacity;
    const mountId = `tower-${tower.type}-mount`;
    if (mountId !== this.lastMountId) {
      this.mountElement.setAttribute("href", `#${mountId}`);
      this.lastMountId = mountId;
    }
    const mountTransform = `translate(${tower.x - GRID_TILE_SIZE / 2}, ${tower.y - GRID_TILE_SIZE / 2})`;
    if (mountTransform !== this.lastMountTransform) {
      this.mountElement.setAttribute("transform", mountTransform);
      this.lastMountTransform = mountTransform;
    }
  }

  dispose(): void {
    this.mountElement.remove();
    this.turret.dispose();
  }
}
