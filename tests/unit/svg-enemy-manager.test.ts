// The snapshot carries no animation frames, so the render manager resolves walk and attack
// timing by enemy.type from the active theme, or from the default theme's visuals.
import { beforeEach, describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { enemyDrawSize } from "@/render/enemyDrawSize.js";
import { EnemyManager } from "@/render/svg/EnemyManager.js";
import { GRID_TILE_SIZE, SVG_NS } from "@/render/svg/types.js";
import type { EnemyVisualMeta, MapThemeAnimation, MapThemeData } from "@/render/themes/index.js";
import type { EnemySnapshot } from "@/sim/SimulationSnapshot.js";

// Distance a minion covers in one second, which is the duration of its test walk cycle.
const minionCycle = getGameContent().enemies.types.minion!.speed * GRID_TILE_SIZE;

function animation(duration: number, frameCount: number): MapThemeAnimation {
  return {
    duration,
    referenceImages: Array.from({ length: frameCount }, (_, index) => ({ svg: `<svg>frame${index}</svg>` })),
  };
}

function enemyVisual(attack: MapThemeAnimation | null): EnemyVisualMeta {
  return { name: "Minion", color: "#e85a6a", shape: "circle", walking: animation(1, 4), attack };
}

function makeTheme(attack: MapThemeAnimation | null = null): MapThemeData {
  const enemies = {
    minion: enemyVisual(attack),
    boss: enemyVisual(attack),
    healer: enemyVisual(attack),
    flyer: enemyVisual(attack),
  };
  return { id: "test", label: "Test", towers: {}, enemies, regions: [] };
}

function makeEnemy(overrides: Partial<EnemySnapshot>): EnemySnapshot {
  return {
    id: 1,
    type: "minion",
    x: 100,
    y: 100,
    radius: 8,
    hp: 100,
    maxHp: 100,
    shield: 0,
    maxShield: 0,
    angle: 0,
    parked: false,
    thrown: false,
    level: 1,
    removed: false,
    slowFactor: 1,
    slowTimer: 0,
    burnTimer: 0,
    gameSeconds: 0,
    hitAnimTime: 0,
    attackAnimTime: 0,
    isBoss: false,
    statusEffects: [],
    ...overrides,
  };
}

describe("render EnemyManager", () => {
  let layer: SVGGElement;
  let manager: EnemyManager;

  function start(theme: MapThemeData | null, defaultVisuals: Record<string, EnemyVisualMeta> = {}): void {
    layer = document.createElementNS(SVG_NS, "g") as unknown as SVGGElement;
    manager = new EnemyManager(theme, defaultVisuals);
    manager.init(layer);
  }

  function visibleSprites(): SVGUseElement[] {
    const sprites = Array.from(layer.querySelectorAll("use")) as SVGUseElement[];
    return sprites.filter((sprite) => sprite.style.visibility === "visible");
  }

  function spriteHrefs(): (string | null)[] {
    return visibleSprites().map((sprite) => sprite.getAttribute("href"));
  }

  function drawnWidth(): number {
    return Number(visibleSprites()[0]!.getAttribute("width"));
  }

  beforeEach(() => start(makeTheme()));

  describe("walk frames", () => {
    it("steps with the distance walked, one cycle per walking.duration at the type's base speed", () => {
      const walkTo = (x: number) => {
        manager.syncFromGameEngine([makeEnemy({ x })]);
        return spriteHrefs()[0];
      };
      expect(walkTo(100)).toBe("#enemy-minion-f0");
      expect(walkTo(100 + minionCycle * 0.26)).toBe("#enemy-minion-f1");
      expect(walkTo(100 + minionCycle * 0.76)).toBe("#enemy-minion-f3");
      expect(walkTo(100 + minionCycle * 1.01)).toBe("#enemy-minion-f0");
    });

    it("stands on its frame while time passes without movement", () => {
      manager.syncFromGameEngine([makeEnemy({ gameSeconds: 1 })]);
      manager.syncFromGameEngine([makeEnemy({ gameSeconds: 1.6 })]);
      expect(spriteHrefs()).toEqual(["#enemy-minion-f0"]);
    });

    it("adds up the tiny movements of a heavily slowed enemy", () => {
      const stepLength = 0.02;
      for (let step = 0; step * stepLength <= minionCycle * 0.3; step++) {
        manager.syncFromGameEngine([makeEnemy({ x: 100 + step * stepLength, slowFactor: 0.1 })]);
      }
      expect(spriteHrefs()).toEqual(["#enemy-minion-f1"]);
    });

    it("does not step when it is pushed back, thrown, stunned, or pushed while it is parked", () => {
      const walked = { x: 100 + minionCycle * 0.3 };
      const pushes: Partial<EnemySnapshot>[] = [
        { x: 100 - minionCycle * 0.3 },
        { ...walked, thrown: true },
        { ...walked, statusEffects: [{ kind: "stun", remaining: 0.3, magnitude: 1 }] },
        { ...walked, parked: true },
      ];
      for (const push of pushes) {
        start(makeTheme());
        manager.syncFromGameEngine([makeEnemy({})]);
        manager.syncFromGameEngine([makeEnemy(push)]);
        expect(spriteHrefs(), JSON.stringify(push)).toEqual(["#enemy-minion-f0"]);
      }
      start(makeTheme());
      manager.syncFromGameEngine([makeEnemy({})]);
      manager.syncFromGameEngine([makeEnemy(walked)]);
      expect(spriteHrefs()).toEqual(["#enemy-minion-f1"]);
    });

    it("keeps each enemy's step when a death moves it to another pool slot", () => {
      const walked = 100 + minionCycle * 0.6;
      manager.syncFromGameEngine([makeEnemy({ id: 1 }), makeEnemy({ id: 2 }), makeEnemy({ id: 3 })]);
      manager.syncFromGameEngine([makeEnemy({ id: 1 }), makeEnemy({ id: 2, x: walked }), makeEnemy({ id: 3 })]);
      expect(spriteHrefs()).toEqual(["#enemy-minion-f0", "#enemy-minion-f2", "#enemy-minion-f0"]);

      manager.syncFromGameEngine([makeEnemy({ id: 2, x: walked }), makeEnemy({ id: 3 })]);
      expect(spriteHrefs()).toEqual(["#enemy-minion-f2", "#enemy-minion-f0"]);
    });

    it("keeps a flyer's wings moving in place", () => {
      const hovering = { type: "flyer", flyingHeight: 2 };
      manager.syncFromGameEngine([makeEnemy({ ...hovering, gameSeconds: 0.25 })]);
      expect(spriteHrefs()).toEqual(["#enemy-flyer-f1"]);
      manager.syncFromGameEngine([makeEnemy({ ...hovering, gameSeconds: 0.5 })]);
      expect(spriteHrefs()).toEqual(["#enemy-flyer-f2"]);
    });

    it("resolves frames from the default visuals when no active theme is supplied", () => {
      start(null, { minion: enemyVisual(null) });
      manager.syncFromGameEngine([makeEnemy({})]);
      manager.syncFromGameEngine([makeEnemy({ x: 100 + minionCycle * 0.3 })]);
      expect(spriteHrefs()).toEqual(["#enemy-minion-f1"]);
    });

    it("renders walk frame 0 when the walking animation has no length", () => {
      const theme = makeTheme();
      theme.enemies.unknown = { ...enemyVisual(null), walking: animation(0, 1) };
      start(theme);
      manager.syncFromGameEngine([makeEnemy({ type: "unknown", gameSeconds: 0.5 })]);
      expect(spriteHrefs()).toEqual(["#enemy-unknown-f0"]);
    });
  });

  describe("attacks and hits", () => {
    beforeEach(() => start(makeTheme(animation(0.4, 3))));

    it("selects attack frames by the time since the attack", () => {
      // 0.2 s into a 0.4 s clip of 3 frames.
      manager.syncFromGameEngine([makeEnemy({ gameSeconds: 0.9, attackAnimTime: 0.7 })]);
      expect(spriteHrefs()).toEqual(["#enemy-minion-attack-f1"]);
    });

    it("shows a hit as a short dip in size over the running frame, attack included", () => {
      const attacking = makeEnemy({ gameSeconds: 0.9, attackAnimTime: 0.7, hitAnimTime: 0.89 });
      manager.syncFromGameEngine([attacking]);
      expect(spriteHrefs()).toEqual(["#enemy-minion-attack-f1"]);
      expect(drawnWidth()).toBeLessThan(enemyDrawSize("minion"));

      manager.syncFromGameEngine([{ ...attacking, gameSeconds: 1.02 }]);
      expect(drawnWidth()).toBe(enemyDrawSize("minion"));
    });

    it("dips at most every quarter second under rapid fire", () => {
      const dipped: number[] = [];
      for (let tick = 0; tick < 60; tick++) {
        const gameSeconds = 1 + tick / 60;
        manager.syncFromGameEngine([makeEnemy({ gameSeconds, hitAnimTime: gameSeconds })]);
        if (drawnWidth() < enemyDrawSize("minion")) dipped.push(tick);
      }
      const dipStarts = dipped.filter((tick) => !dipped.includes(tick - 1));
      expect(dipStarts).toEqual([0, 15, 30, 45]);
      const longestDipTicks = 8;
      expect(dipped.length).toBeLessThanOrEqual(dipStarts.length * longestDipTicks);
    });
  });

  it("draws each type at its size from the shared table, centered on the enemy", () => {
    manager.syncFromGameEngine([makeEnemy({ id: 1 }), makeEnemy({ id: 2, type: "boss" })]);
    const [minion, boss] = visibleSprites();
    expect(minion!.getAttribute("width")).toBe("24");
    expect(minion!.getAttribute("transform")).toBe("translate(88, 88) rotate(0, 12, 12)");
    expect(boss!.getAttribute("width")).toBe("45");
    expect(boss!.getAttribute("height")).toBe("45");
  });

  it("turns a left-facing enemy without mirroring it", () => {
    manager.syncFromGameEngine([makeEnemy({ angle: Math.PI })]);
    expect(visibleSprites()[0]!.getAttribute("transform")).toBe("translate(88, 88) rotate(180, 12, 12)");
  });

  it("draws nothing behind a Mend boss", () => {
    manager.syncFromGameEngine([makeEnemy({ type: "boss", isBoss: true, bossAbility: "healAura" })]);
    expect(spriteHrefs()).toEqual(["#enemy-boss-f0"]);
  });

  it("paints flyers above walkers whatever the list order", () => {
    manager.syncFromGameEngine([makeEnemy({ id: 1, type: "flyer", flyingHeight: 2 }), makeEnemy({ id: 2 })]);
    expect(spriteHrefs()).toEqual(["#enemy-minion-f0", "#enemy-flyer-f0"]);
  });

  it("does not hand a slowed enemy's filter to the next enemy in its slot", () => {
    manager.syncFromGameEngine([makeEnemy({ id: 1, slowFactor: 0.5 })]);
    expect(visibleSprites()[0]!.getAttribute("filter")).toBe("url(#slow-5)");
    manager.syncFromGameEngine([]);
    manager.syncFromGameEngine([makeEnemy({ id: 2 })]);
    expect(visibleSprites()[0]!.getAttribute("filter")).toBeNull();
  });
});
