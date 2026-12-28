// @ts-nocheck
import { beforeEach, describe, expect, it } from "vitest";
import { enemyDrawSize, enemyStunRadius } from "@/render/enemyDrawSize.js";
import { EffectManager } from "@/render/svg/EffectManager.js";
import { LIGHTNING_POOL_SIZE, STUN_POOL_SIZE } from "@/render/svg/types.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";
import { buildTestTower, createTestEngine, selectTestTower } from "../helpers/engine-snapshot.js";

// Matches lightningLifeSeconds / stunMarkSeconds on the manager side.
const LIGHTNING_LIFE = 1 / 3;
const STUN_MARK_LIFE = 0.3;

function makeLayer(): SVGGElement {
  return document.createElementNS("http://www.w3.org/2000/svg", "g") as unknown as SVGGElement;
}

function visibleCount(pool: SVGGElement[] | SVGPolylineElement[]): number {
  let count = 0;
  for (const el of pool) {
    if (el.style.visibility === "visible") count++;
  }
  return count;
}

function lightningPolylines(layer: SVGGElement): SVGPolylineElement[] {
  return Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
}

function stunGroups(layer: SVGGElement): SVGGElement[] {
  return Array.from(layer.querySelectorAll("g")) as SVGGElement[];
}

describe("EffectManager", () => {
  let manager: EffectManager;
  let layer: SVGGElement;

  beforeEach(() => {
    manager = new EffectManager();
    layer = makeLayer();
    manager.init(layer);
  });

  describe("init()", () => {
    it("creates LIGHTNING_POOL_SIZE polyline elements in the layer", () => {
      const polylines = layer.querySelectorAll("polyline");
      expect(polylines.length).toBe(LIGHTNING_POOL_SIZE);
    });

    it("creates STUN_POOL_SIZE group elements in the layer", () => {
      const groups = Array.from(layer.querySelectorAll("g")).filter((g) => g.childElementCount === 0);
      expect(groups.length).toBe(STUN_POOL_SIZE);
    });

    it("hides all pooled elements initially", () => {
      const polylines = layer.querySelectorAll("polyline");
      for (const poly of polylines) {
        expect((poly as SVGPolylineElement).style.visibility).toBe("hidden");
      }
      const groups = layer.querySelectorAll("g");
      for (const group of groups) {
        expect((group as SVGGElement).style.visibility).toBe("hidden");
      }
    });
  });

  describe("lightning effects", () => {
    it("renders a single lightning effect at the given coordinates", () => {
      manager.addLightningEffect(10, 20, 100, 200, LIGHTNING_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const polylines = Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
      expect(polylines[0]!.style.visibility).toBe("visible");
      const points = polylines[0]!.getAttribute("points") ?? "";
      const pointParts = points.split(" ");
      const firstPoint = pointParts[0];
      expect(firstPoint).toBe("10.0,20.0");
      const lastPoint = pointParts[pointParts.length - 1];
      expect(lastPoint).toBe("100.0,200.0");
    });

    it("hides unused lightning pool slots when fewer effects are active", () => {
      manager.addLightningEffect(0, 0, 10, 10, LIGHTNING_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const polylines = Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
      expect(polylines[0]!.style.visibility).toBe("visible");
      for (let i = 1; i < polylines.length; i++) {
        expect(polylines[i]!.style.visibility).toBe("hidden");
      }
    });

    it("assigns multiple active effects to sequential pool slots", () => {
      manager.addLightningEffect(0, 0, 10, 10, LIGHTNING_LIFE);
      manager.addLightningEffect(50, 50, 60, 60, LIGHTNING_LIFE);
      manager.addLightningEffect(100, 100, 110, 110, LIGHTNING_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const polylines = Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
      expect(polylines[0]!.style.visibility).toBe("visible");
      expect(polylines[1]!.style.visibility).toBe("visible");
      expect(polylines[2]!.style.visibility).toBe("visible");
      expect(polylines[3]!.style.visibility).toBe("hidden");

      expect(polylines[0]!.getAttribute("points")?.split(" ")[0]).toBe("0.0,0.0");
      expect(polylines[1]!.getAttribute("points")?.split(" ")[0]).toBe("50.0,50.0");
      expect(polylines[2]!.getAttribute("points")?.split(" ")[0]).toBe("100.0,100.0");
    });

    it("hides effect after its life expires", () => {
      manager.addLightningEffect(0, 0, 10, 10, LIGHTNING_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      const polylines = Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
      expect(polylines[0]!.style.visibility).toBe("visible");

      for (let frame = 0; frame < 45; frame++) {
        manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      }

      expect(polylines[0]!.style.visibility).toBe("hidden");
    });

    it("keeps the newest batch when the pool overflows (evicts oldest on add)", () => {
      const extraCount = 5;
      const spawned = LIGHTNING_POOL_SIZE + extraCount;
      for (let i = 0; i < spawned; i++) {
        manager.addLightningEffect(i * 10, 0, i * 10 + 5, 0, LIGHTNING_LIFE);
      }
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const polylines = lightningPolylines(layer);
      expect(visibleCount(polylines)).toBe(LIGHTNING_POOL_SIZE);
      // The five oldest bolts are evicted, so the drawn set is the newest 20.
      for (let slot = 0; slot < LIGHTNING_POOL_SIZE; slot++) {
        const expectedSource = extraCount + slot;
        expect(polylines[slot]!.getAttribute("points")?.split(" ")[0]).toBe(`${expectedSource * 10}.0,0.0`);
      }
    });

    it("clears expired effects and reuses slots for new effects", () => {
      manager.addLightningEffect(1, 0, 2, 0, LIGHTNING_LIFE);
      for (let frame = 0; frame < 45; frame++) {
        manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      }
      const polylines = Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
      expect(polylines[0]!.style.visibility).toBe("hidden");

      manager.addLightningEffect(99, 0, 100, 0, LIGHTNING_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      expect(polylines[0]!.style.visibility).toBe("visible");
      expect(polylines[0]!.getAttribute("points")?.split(" ")[0]).toBe("99.0,0.0");
    });
  });

  describe("lightning color", () => {
    function boltStroke(theme: unknown): string | null {
      const themedLayer = makeLayer();
      new EffectManager(theme as never).init(themedLayer);
      return lightningPolylines(themedLayer)[0]!.getAttribute("stroke");
    }

    it("takes the lightning tower's color, lightened, and keeps the blue without a theme", () => {
      expect(boltStroke({ towers: { lightning: { color: "#8fb4ff" } } })).toBe(
        "color-mix(in srgb, #8fb4ff 55%, white)",
      );
      expect(boltStroke({ towers: {} })).toBe("#40a0ff");
      expect(boltStroke(null)).toBe("#40a0ff");
    });
  });

  describe("stun effects", () => {
    it("renders a single stun effect at the given coordinates", () => {
      manager.addStunEffect(40, 50, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      expect(groups[0]!.style.visibility).toBe("visible");
      const transform = groups[0]!.getAttribute("transform") ?? "";
      expect(transform).toContain("40.0");
      expect(transform).toContain("50.0");
    });

    it("initializes two polylines lazily inside the stun group", () => {
      manager.addStunEffect(10, 10, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      const polylines = groups[0]!.querySelectorAll("polyline");
      expect(polylines.length).toBe(2);
    });

    it("glows only the outer arc, so a barrage halves the filtered polylines", () => {
      manager.addStunEffect(10, 10, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      expect(groups[0]!.getAttribute("filter")).toBeNull();
      const polylines = Array.from(groups[0]!.querySelectorAll("polyline"));
      expect(polylines.length).toBe(2);
      expect(polylines[0]!.getAttribute("filter")).toBe("url(#glow)");
      expect(polylines[1]!.getAttribute("filter")).toBeNull();
    });

    it("draws the stun ring at half stroke opacity and keeps the life fade", () => {
      manager.addStunEffect(10, 10, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, 0);

      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      const polylines = groups[0]!.querySelectorAll("polyline");
      expect(groups[0]!.getAttribute("opacity")).toBe("1.000");
      expect(polylines[0]!.getAttribute("opacity")).toBe("0.175");
      expect(polylines[1]!.getAttribute("opacity")).toBe("0.040");
    });

    it("hides unused stun pool slots", () => {
      manager.addStunEffect(10, 10, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      expect(groups[0]!.style.visibility).toBe("visible");
      for (let i = 1; i < groups.length; i++) {
        expect(groups[i]!.style.visibility).toBe("hidden");
      }
    });

    it("assigns multiple stun effects to sequential slots", () => {
      manager.addStunEffect(10, 10, STUN_MARK_LIFE);
      manager.addStunEffect(20, 20, STUN_MARK_LIFE);
      manager.addStunEffect(30, 30, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      expect(groups[0]!.style.visibility).toBe("visible");
      expect(groups[1]!.style.visibility).toBe("visible");
      expect(groups[2]!.style.visibility).toBe("visible");
      expect(groups[3]!.style.visibility).toBe("hidden");
      expect(groups[0]!.getAttribute("transform")).toContain("10.0");
      expect(groups[1]!.getAttribute("transform")).toContain("20.0");
      expect(groups[2]!.getAttribute("transform")).toContain("30.0");
    });

    it("hides stun effect after its life expires", () => {
      manager.addStunEffect(10, 10, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      expect(groups[0]!.style.visibility).toBe("visible");

      for (let frame = 0; frame < 20; frame++) {
        manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      }

      expect(groups[0]!.style.visibility).toBe("hidden");
    });

    it("regression: every stun effect ages out past the pool limit (no frozen slots)", () => {
      // The original bug decremented remainingLife inside the draw loop, so every
      // effect past the last pool slot never aged, never expired, and held its slot
      // for the rest of the run: new marks queued behind them forever.
      for (let i = 0; i < STUN_POOL_SIZE + 40; i++) {
        manager.addStunEffect(i, i, STUN_MARK_LIFE);
      }
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      expect(visibleCount(stunGroups(layer))).toBe(STUN_POOL_SIZE);

      for (let frame = 0; frame < 30; frame++) {
        manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      }
      expect(visibleCount(stunGroups(layer))).toBe(0);

      // The pool is reusable afterwards, which is what the frozen entries prevented.
      manager.addStunEffect(999, 999, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      expect(visibleCount(stunGroups(layer))).toBe(1);
      expect(stunGroups(layer)[0]!.getAttribute("transform")).toContain("999.0");
    });

    it("keeps the newest marks when the pool overflows (evicts oldest on add)", () => {
      const extraCount = 5;
      const spawned = STUN_POOL_SIZE + extraCount;
      for (let i = 0; i < spawned; i++) {
        manager.addStunEffect(i * 10, 0, STUN_MARK_LIFE);
      }
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const groups = stunGroups(layer);
      expect(visibleCount(groups)).toBe(STUN_POOL_SIZE);
      for (let slot = 0; slot < STUN_POOL_SIZE; slot++) {
        expect(groups[slot]!.getAttribute("transform")).toContain(`${(extraCount + slot) * 10}.0`);
      }
    });
  });

  describe("stun effect tracking", () => {
    function syncEffects(
      snapshotSeconds: number,
      lightning = undefined,
      stun = undefined,
      enemies = undefined,
      dt = 0,
    ) {
      manager.syncVisualEffectsFromSnapshot(lightning, stun, snapshotSeconds, enemies);
      manager.syncFromGameEngine(null, null, null, false, dt);
    }

    it("drops an effect that spent its whole life in the worker effect buffer", () => {
      syncEffects(12, [{ x1: 0, y1: 0, x2: 10, y2: 10, simSeconds: 11.5 }]);
      expect(visibleCount(lightningPolylines(layer))).toBe(0);
      syncEffects(12, [{ x1: 0, y1: 0, x2: 10, y2: 10, simSeconds: 10 }]);
      expect(visibleCount(lightningPolylines(layer))).toBe(0);
    });

    it("clamps a negative age (a stamp ahead of the snapshot clock) to full life", () => {
      syncEffects(12, [{ x1: 0, y1: 0, x2: 10, y2: 10, simSeconds: 12.5 }]);
      const polylines = lightningPolylines(layer);
      expect(polylines[0]!.style.visibility).toBe("visible");
      expect(polylines[0]!.getAttribute("opacity")).toBe("1.000");
    });

    it("draws a partially aged effect already faded in, rather than at full life", () => {
      const halfLife = LIGHTNING_LIFE / 2;
      syncEffects(10, [{ x1: 0, y1: 0, x2: 10, y2: 10, simSeconds: 10 - halfLife }]);
      const polylines = lightningPolylines(layer);
      expect(polylines[0]!.style.visibility).toBe("visible");
      expect(Number(polylines[0]!.getAttribute("opacity"))).toBeCloseTo(0.5, 2);
    });

    it("draws a new effect at full life even when the step that delivered it is longer, then ages it out", () => {
      const longStep = 0.5;
      const bolt = { x1: 0, y1: 0, x2: 10, y2: 10, simSeconds: 10 };
      syncEffects(10, [bolt], [{ x: 5, y: 5, simSeconds: 10 }], [], longStep);
      expect(lightningPolylines(layer)[0]!.getAttribute("opacity")).toBe("1.000");
      expect(visibleCount(stunGroups(layer))).toBe(1);

      manager.syncFromGameEngine(null, null, null, false, 0);
      expect(lightningPolylines(layer)[0]!.style.visibility).toBe("hidden");
      expect(visibleCount(stunGroups(layer))).toBe(0);
    });

    it("drops a stun mark that spent its whole life in the worker effect buffer", () => {
      syncEffects(12, undefined, [{ x: 5, y: 5, simSeconds: 10.5 }]);
      expect(visibleCount(stunGroups(layer))).toBe(0);
    });

    it("keys one mark per stunned enemy instead of one per position", () => {
      for (let frame = 0; frame < 4; frame++) {
        // Same enemy, nudged a fraction of a pixel each snapshot.
        syncEffects(
          10 + frame,
          undefined,
          [{ x: 5 + frame * 0.05, y: 5, targetId: 77, simSeconds: 10 + frame }],
          [{ id: 77, type: "minion", x: 5 + frame * 0.05, y: 5 }],
        );
      }
      expect(visibleCount(stunGroups(layer))).toBe(1);
    });

    it("follows the stunned enemy's live position", () => {
      syncEffects(
        10,
        undefined,
        [{ x: 5, y: 5, targetId: 77, simSeconds: 10 }],
        [{ id: 77, type: "minion", x: 5, y: 5 }],
      );
      expect(stunGroups(layer)[0]!.getAttribute("transform")).toBe("translate(5.0, 5.0)");

      // Next snapshot: the enemy has moved on, the mark must move with it.
      syncEffects(11, undefined, undefined, [{ id: 77, type: "minion", x: 240, y: 130 }]);
      expect(stunGroups(layer)[0]!.getAttribute("transform")).toBe("translate(240.0, 130.0)");
    });

    it("fits the ring to the stunned enemy's sprite and keeps that size when the enemy is gone", () => {
      const stunnedBoss = { id: 77, type: "boss", x: 5, y: 5 };
      syncEffects(10, undefined, [{ x: 5, y: 5, targetId: 77, simSeconds: 10 }], [stunnedBoss]);
      const ringRadius = () => {
        const points = stunGroups(layer)[0]!.querySelector("polyline")!.getAttribute("points")!.split(" ");
        const distances = points.map((point) => Math.hypot(...point.split(",").map(Number)));
        return Math.min(...distances);
      };
      // The arc's points wander along the circle, never inside it.
      const bossRadius = enemyStunRadius(enemyDrawSize("boss"));
      expect(ringRadius()).toBeGreaterThan(bossRadius - 0.2);
      expect(ringRadius()).toBeLessThan(bossRadius + 1);
      syncEffects(10.1, undefined, undefined, []);
      expect(ringRadius()).toBeGreaterThan(bossRadius - 0.2);
    });

    it("falls back to the shipped position once the enemy leaves the snapshot", () => {
      syncEffects(
        10,
        undefined,
        [{ x: 5, y: 5, targetId: 77, simSeconds: 10 }],
        [{ id: 77, type: "minion", x: 5, y: 5 }],
      );
      syncEffects(11, undefined, undefined, []);
      expect(stunGroups(layer)[0]!.getAttribute("transform")).toBe("translate(5.0, 5.0)");
    });

    it("restarts the flash when the same enemy is stunned again", () => {
      syncEffects(
        10,
        undefined,
        [{ x: 5, y: 5, targetId: 77, simSeconds: 10 }],
        [{ id: 77, type: "minion", x: 5, y: 5 }],
      );
      for (let frame = 0; frame < 12; frame++) {
        manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      }
      expect(stunGroups(layer)[0]!.getAttribute("opacity")).not.toBe("1.000");

      syncEffects(
        10.2,
        undefined,
        [{ x: 5, y: 5, targetId: 77, simSeconds: 10.2 }],
        [{ id: 77, type: "minion", x: 5, y: 5 }],
      );
      expect(visibleCount(stunGroups(layer))).toBe(1);
      expect(stunGroups(layer)[0]!.getAttribute("opacity")).toBe("1.000");
    });
  });

  describe("lightning and stun use independent counters", () => {
    it("spawning both types does not cause cross-type slot collisions", () => {
      manager.addLightningEffect(0, 0, 10, 10, LIGHTNING_LIFE);
      manager.addStunEffect(20, 20, STUN_MARK_LIFE);
      manager.addLightningEffect(30, 30, 40, 40, LIGHTNING_LIFE);
      manager.addStunEffect(50, 50, STUN_MARK_LIFE);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const polylines = Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];

      expect(visibleCount(polylines)).toBe(2);
      expect(visibleCount(groups)).toBe(2);
      expect(polylines[0]!.getAttribute("points")?.split(" ")[0]).toBe("0.0,0.0");
      expect(polylines[1]!.getAttribute("points")?.split(" ")[0]).toBe("30.0,30.0");
      expect(groups[0]!.getAttribute("transform")).toContain("20.0");
      expect(groups[1]!.getAttribute("transform")).toContain("50.0");
    });
  });

  describe("build preview", () => {
    function previewParts(): { picture: SVGUseElement; outline: SVGRectElement } {
      const picture = layer.querySelector("use") as SVGUseElement;
      // The selection square and the upgrade button are the other rects in the layer.
      const outline = picture.nextElementSibling as SVGRectElement;
      expect(outline.tagName).toBe("rect");
      return { picture, outline };
    }

    function preview(towerType: string, valid: boolean): { picture: SVGUseElement; outline: SVGRectElement } {
      manager.syncFromGameEngine({ tileX: 2, tileY: 3 }, towerType, null, valid, 0);
      return previewParts();
    }

    it("shows the tower's portrait over the whole tile, translucent", () => {
      const { picture } = preview("sniper", true);
      expect(picture.style.visibility).toBe("visible");
      expect(picture.getAttribute("href")).toBe("#tower-sniper-portrait");
      expect(picture.getAttribute("transform")).toBe("translate(72, 108)");
      expect(picture.getAttribute("width")).toBe("36");
      expect(picture.style.opacity).toBe("0.6");
      expect(preview("sturdyWall", true).picture.getAttribute("href")).toBe("#tower-sturdyWall-portrait");
    });

    it("tells a valid tile from an invalid one with an outline above the picture, inside the tile", () => {
      const { outline } = preview("basic", true);
      const validStroke = outline.getAttribute("stroke");
      const strokeWidth = Number(outline.getAttribute("stroke-width"));
      expect(strokeWidth).toBe(2);
      expect(outline.getAttribute("transform")).toBe("translate(73, 109)");
      expect(Number(outline.getAttribute("width")) + strokeWidth).toBe(36);
      expect(validStroke).toContain("0,255,0");
      expect(preview("basic", false).outline.getAttribute("stroke")).toContain("255,40,40");
    });

    it("hides the picture and the outline when no type is being built", () => {
      preview("basic", true);
      manager.syncFromGameEngine(null, null, null, false, 0);
      const { picture, outline } = previewParts();
      expect(picture.style.visibility).toBe("hidden");
      expect(outline.style.visibility).toBe("hidden");
    });
  });

  describe("splash damage circle", () => {
    // Init order: the build preview's circle, then the selected tower's.
    function splashCircles(): SVGCircleElement[] {
      return Array.from(layer.querySelectorAll('circle[stroke-dasharray="3,3"]')) as SVGCircleElement[];
    }
    const buildSplash = () => splashCircles()[0]!;
    const selectionSplash = () => splashCircles()[1]!;

    function makeGrid(opts: { isPath: (x: number, y: number) => boolean; blocked?: Set<string> }): unknown {
      return { isPath: opts.isPath, inBounds: () => true, blocked: opts.blocked ?? new Set<string>() };
    }

    it("creates hidden dotted splash circles for the preview and the selection on init", () => {
      expect(splashCircles()).toHaveLength(2);
      for (const splash of splashCircles()) expect(splash.style.visibility).toBe("hidden");
    });

    it("hides the splash circle when nothing is selected or building", () => {
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      expect(buildSplash().style.visibility).toBe("hidden");
      expect(selectionSplash().style.visibility).toBe("hidden");
    });

    it("draws the splash circle one tile above the preview in build mode (cannon)", () => {
      const buildTilePos = { tileX: 2, tileY: 3 };
      manager.syncFromGameEngine(buildTilePos, "cannon", null, true, fixedDeltaSeconds);
      const splash = buildSplash();
      expect(splash.style.visibility).toBe("visible");
      // center of tile (2,3) is (90,126); splash sits one tile (36px) above -> y=90
      expect(splash.getAttribute("transform")).toBe("translate(90, 90)");
      // cannon base splash radius is 0.5 tiles -> r = 18
      expect(splash.getAttribute("r")).toBe("18");
    });

    it("hides the splash circle in build mode for a no-splash tower", () => {
      const buildTilePos = { tileX: 2, tileY: 3 };
      manager.syncFromGameEngine(buildTilePos, "basic", null, true, fixedDeltaSeconds);
      expect(buildSplash().style.visibility).toBe("hidden");
    });

    it("anchors the splash circle on the nearest unoccupied path tile for a selected tower", () => {
      const grid = makeGrid({ isPath: (x, y) => x === 3 && y === 2 });
      const selectedTower = {
        id: "t1",
        x: 90,
        y: 90,
        type: "cannon",
        level: 1,
        tileX: 2,
        tileY: 2,
        stats: { splash: 0.5 },
      };
      manager.syncFromGameEngine(null, null, selectedTower, false, fixedDeltaSeconds, grid as never);
      const splash = selectionSplash();
      expect(splash.style.visibility).toBe("visible");
      // nearest path tile is (3,2) -> center (126,90); tower tile (2,2) is avoided
      expect(splash.getAttribute("transform")).toBe("translate(126, 90)");
      expect(splash.getAttribute("r")).toBe("18");
    });

    it("falls back to the tower center when no path tile is reachable", () => {
      const grid = makeGrid({ isPath: () => false });
      const selectedTower = {
        id: "t1",
        x: 90,
        y: 90,
        type: "cannon",
        level: 1,
        tileX: 2,
        tileY: 2,
        stats: { splash: 0.5 },
      };
      manager.syncFromGameEngine(null, null, selectedTower, false, fixedDeltaSeconds, grid as never);
      const splash = selectionSplash();
      expect(splash.style.visibility).toBe("visible");
      expect(splash.getAttribute("transform")).toBe("translate(90, 90)");
    });

    it("hides the splash circle for a selected no-splash tower", () => {
      const grid = makeGrid({ isPath: (x) => x >= 3 });
      const selectedTower = {
        id: "t1",
        x: 90,
        y: 90,
        type: "basic",
        level: 1,
        tileX: 2,
        tileY: 2,
        stats: { splash: 0 },
      };
      manager.syncFromGameEngine(null, null, selectedTower, false, fixedDeltaSeconds, grid as never);
      expect(selectionSplash().style.visibility).toBe("hidden");
    });

    it("hides the selected splash circle on deselect and keeps a later cannon preview", () => {
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      const selectedTower = {
        id: "t1",
        x: 90,
        y: 90,
        type: "cannon",
        level: 1,
        tileX: 2,
        tileY: 2,
        stats: { splash: 0.5 },
      };
      manager.syncFromGameEngine(null, null, selectedTower, false, fixedDeltaSeconds);
      expect(selectionSplash().style.visibility).toBe("visible");
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);
      expect(selectionSplash().style.visibility).toBe("hidden");
      manager.syncFromGameEngine({ tileX: 2, tileY: 3 }, "cannon", null, true, fixedDeltaSeconds);
      expect(buildSplash().style.visibility).toBe("visible");
      expect(buildSplash().getAttribute("stroke-dasharray")).toBe("3,3");
    });

    it.each(["basic", "cannon"])("previews a cannon's splash while a %s tower stays selected", (selectedType) => {
      const engine = createTestEngine();
      const tower = buildTestTower(engine, selectedType);
      selectTestTower(engine, tower);
      const selected = buildSnapshot(engine, 0).towers.find((entry) => entry.id === String(tower.id))!;
      const sync = () => manager.syncFromGameEngine({ tileX: 9, tileY: 9 }, "cannon", selected, true, 0, engine.grid);
      sync();
      sync();
      expect(buildSplash().style.visibility).toBe("visible");
      expect(buildSplash().getAttribute("transform")).toBe(`translate(${9.5 * 36}, ${8.5 * 36})`);
      expect(selectionSplash().style.visibility).toBe(selectedType === "cannon" ? "visible" : "hidden");
    });

    it("does not crash when grid is null for a selected tower", () => {
      const selectedTower = {
        id: "t1",
        x: 90,
        y: 90,
        type: "cannon",
        level: 1,
        tileX: 2,
        tileY: 2,
        stats: { splash: 0.5 },
      };
      manager.syncFromGameEngine(null, null, selectedTower, false, fixedDeltaSeconds, null);
      const splash = selectionSplash();
      expect(splash.style.visibility).toBe("visible");
      expect(splash.getAttribute("transform")).toBe("translate(90, 90)");
    });
  });

  describe("range circle", () => {
    function circleWithDash(dash: string | null): SVGCircleElement {
      const circles = Array.from(layer.querySelectorAll("circle")) as SVGCircleElement[];
      return circles.find((circle) => circle.getAttribute("stroke-dasharray") === dash)!;
    }

    it("sizes the selected range circle from stats.range and updates without a level change", () => {
      const selectedTower = {
        id: "t1",
        x: 90,
        y: 90,
        type: "basic",
        level: 1,
        tileX: 2,
        tileY: 2,
        stats: { splash: 0, range: 4.75 },
      };
      manager.syncFromGameEngine(null, null, selectedTower, false, fixedDeltaSeconds);
      const solid = circleWithDash(null);
      expect(solid.getAttribute("stroke-dasharray")).toBeNull();
      expect(solid.getAttribute("r")).toBe("171");
      selectedTower.stats.range = 6;
      manager.syncFromGameEngine(null, null, selectedTower, false, fixedDeltaSeconds);
      expect(solid.getAttribute("r")).toBe("216");
    });

    it("sizes the build preview range circle from buildRangeTiles", () => {
      manager.syncFromGameEngine({ tileX: 1, tileY: 1 }, "basic", null, true, fixedDeltaSeconds, null, 4.25);
      const dashed = circleWithDash("4,3");
      expect(dashed.style.visibility).toBe("visible");
      expect(dashed.getAttribute("r")).toBe("153");
    });
  });

  describe("dispose()", () => {
    it("removes all pooled elements from the layer", () => {
      expect(layer.children.length).toBeGreaterThan(0);
      manager.dispose();
      expect(layer.children.length).toBe(0);
    });

    it("clears active effects so subsequent sync renders nothing", () => {
      manager.addLightningEffect(0, 0, 10, 10, LIGHTNING_LIFE);
      manager.addStunEffect(20, 20, STUN_MARK_LIFE);
      manager.dispose();
      manager.init(layer);
      manager.syncFromGameEngine(null, null, null, false, fixedDeltaSeconds);

      const polylines = Array.from(layer.querySelectorAll("polyline")) as SVGPolylineElement[];
      const groups = Array.from(layer.querySelectorAll("g")) as SVGGElement[];
      expect(visibleCount(polylines)).toBe(0);
      expect(visibleCount(groups)).toBe(0);
    });
  });
});
