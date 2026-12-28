// Pip tier coloring: level pips are colored by pip index, not by tower level.
// Pips 1-3 (levels 2-4) stay silver; pips 4-6 (levels 5-7) are gold, so adding
// the 4th pip no longer repaints the existing three.
import { describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { TowerManager } from "@/render/svg/TowerManager.js";
import type { MapThemeAnimation, MapThemeData } from "@/render/themes/index.js";
import type { BaseSentrySnapshot, TowerSnapshot } from "@/sim/SimulationSnapshot.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const SILVER = "#c0c0c0";
const GOLD = "#ffd84d";

function makeTower(overrides: Partial<TowerSnapshot>): TowerSnapshot {
  return {
    id: "tower-1",
    type: "basic",
    x: 100,
    y: 100,
    tileX: 2,
    tileY: 3,
    level: 1,
    variant: "A",
    angle: 0,
    cooldown: 0,
    targeting: "default",
    totalInvested: 0,
    waveDamage: 0,
    totalDamageDealt: 0,
    fireAnimTime: 0,
    fixedAimDir: null,
    isGhost: false,
    health: 100,
    maxHealth: 100,
    color: "#c8c8c8",
    base: { fixedAim: false },
    placedAt: 0,
    ...overrides,
  };
}

function makeLayer(): SVGGElement {
  return document.createElementNS(SVG_NS, "g") as unknown as SVGGElement;
}

const fireClip: MapThemeAnimation = {
  duration: 0.3,
  referenceImages: [{ svg: "rest" }, { svg: "discharge" }, { svg: "settle" }],
};

function makeTheme(): MapThemeData {
  const look = { name: "Tower", color: "#c8c8c8", icon: "T" };
  return {
    id: "test",
    label: "Test",
    towers: {
      basic: { ...look, mount: "<svg/>", animation: fireClip },
      sturdyWall: { ...look, mount: "<svg/>", animation: null },
      ice: { ...look, animation: fireClip },
    },
    enemies: {},
    regions: [],
  };
}

function drawnSprites(layer: SVGGElement): SVGUseElement[] {
  const sprites = Array.from(layer.querySelectorAll("use")) as SVGUseElement[];
  return sprites.filter((sprite) => sprite.style.visibility !== "hidden");
}

function drawnHrefs(layer: SVGGElement): (string | null)[] {
  return drawnSprites(layer).map((sprite) => sprite.getAttribute("href"));
}

function pipEls(layer: SVGGElement): SVGCircleElement[] {
  return Array.from(layer.querySelectorAll("circle"));
}

function pipFills(layer: SVGGElement): (string | null)[] {
  return pipEls(layer).map((pip) => pip.getAttribute("fill"));
}

function syncBase(manager: TowerManager, level: number, baseCenter: { x: number; y: number } | null): void {
  manager.syncBaseSentries(
    [],
    level,
    baseCenter,
    { animation: null, color: "#c8c8c8" },
    { animation: null, color: "#c8c8c8" },
    0,
  );
}

describe("render TowerManager level pips", () => {
  it("draws level - 1 pips for a tower", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    manager.syncFromGameEngine([makeTower({ level: 1 })], 0);
    expect(pipEls(layer)).toHaveLength(0);

    manager.syncFromGameEngine([makeTower({ level: 4 })], 0);
    expect(pipEls(layer)).toHaveLength(3);
  });

  it("keeps all pips silver through level 4", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    manager.syncFromGameEngine([makeTower({ level: 4 })], 0);
    expect(pipFills(layer)).toEqual([SILVER, SILVER, SILVER]);
  });

  it("adds a gold 4th pip at level 5 without repainting the first three", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    manager.syncFromGameEngine([makeTower({ level: 4 })], 0);
    const firstThree = pipEls(layer).slice(0, 3);

    manager.syncFromGameEngine([makeTower({ level: 5 })], 0);
    expect(pipFills(layer)).toEqual([SILVER, SILVER, SILVER, GOLD]);

    const pips = pipEls(layer);
    expect(pips.slice(0, 3)).toEqual(firstThree);
  });

  it("tiers pips 4-6 gold at level 7", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    manager.syncFromGameEngine([makeTower({ level: 7 })], 0);
    expect(pipFills(layer)).toEqual([SILVER, SILVER, SILVER, GOLD, GOLD, GOLD]);
  });

  it("reverts to silver pips on a downgrade to level 4", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    manager.syncFromGameEngine([makeTower({ level: 7 })], 0);
    manager.syncFromGameEngine([makeTower({ level: 4 })], 0);
    expect(pipFills(layer)).toEqual([SILVER, SILVER, SILVER]);
  });

  it("applies the same pip tiers to base defense pips", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    syncBase(manager, 4, { x: 50, y: 50 });
    expect(pipFills(layer)).toEqual([SILVER, SILVER, SILVER]);

    syncBase(manager, 7, { x: 50, y: 50 });
    expect(pipFills(layer)).toEqual([SILVER, SILVER, SILVER, GOLD, GOLD, GOLD]);
  });

  it("hides base defense pips when the base has no center", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    syncBase(manager, 7, { x: 50, y: 50 });
    syncBase(manager, 7, null);
    expect(pipEls(layer).every((pip) => pip.style.visibility === "hidden")).toBe(true);
  });

  it("removes every pip on dispose", () => {
    const layer = makeLayer();
    const manager = new TowerManager();
    manager.init(layer);

    manager.syncFromGameEngine([makeTower({ level: 7 })], 0);
    syncBase(manager, 7, { x: 50, y: 50 });
    manager.dispose();

    expect(pipEls(layer)).toHaveLength(0);
  });
});

describe("render TowerManager mount and turret", () => {
  function startManager(): { layer: SVGGElement; manager: TowerManager } {
    const layer = makeLayer();
    const manager = new TowerManager(makeTheme());
    manager.init(layer);
    return { layer, manager };
  }

  it("turns the turret and leaves the full-tile mount still", () => {
    const { layer, manager } = startManager();
    manager.syncFromGameEngine([makeTower({ angle: Math.PI / 2 })], 0);
    const [mount, turret] = drawnSprites(layer);
    expect(mount!.getAttribute("href")).toBe("#tower-basic-mount");
    expect(mount!.getAttribute("width")).toBe("36");
    expect(mount!.getAttribute("transform")).toBe("translate(82, 82)");
    expect(turret!.getAttribute("href")).toBe("#tower-basic-f0");
    expect(turret!.getAttribute("width")).toBe("32.4");
    expect(turret!.getAttribute("transform")).toBe("translate(83.8, 83.8) rotate(90, 16.2, 16.2)");
  });

  it("draws only the mount of a tower without a turret, and only the turret without a mount", () => {
    const { layer, manager } = startManager();
    manager.syncFromGameEngine([makeTower({ type: "sturdyWall", fireAnimTime: 1 })], 0.1);
    expect(drawnHrefs(layer)).toEqual(["#tower-sturdyWall-mount"]);
    manager.syncFromGameEngine([makeTower({ id: "tower-2", type: "ice" })], 0.1);
    expect(drawnHrefs(layer)).toEqual(["#tower-ice-f0"]);
  });

  it("plays discharge, settle, rest, each for a third of the fire clip", () => {
    const { layer, manager } = startManager();
    const framesAfterShot = (fireAnimTime: number) =>
      [0.1, 0.1, 0.1, 0.1, 0.1].map((dt) => {
        manager.syncFromGameEngine([makeTower({ fireAnimTime })], dt);
        return drawnHrefs(layer)[1];
      });
    const clip = ["#tower-basic-f1", "#tower-basic-f2", "#tower-basic-f0", "#tower-basic-f0", "#tower-basic-f0"];
    expect(framesAfterShot(2)).toEqual(clip);
    expect(framesAfterShot(3)).toEqual(clip);
  });

  it("fades the mount and the turret of a ghost tower", () => {
    const { layer, manager } = startManager();
    manager.syncFromGameEngine([makeTower({ isGhost: true })], 0);
    const ghostOpacity = String(getGameContent().towers.tuning.ghostOpacity);
    expect(drawnSprites(layer).map((sprite) => sprite.style.opacity)).toEqual([ghostOpacity, ghostOpacity]);
  });

  it("paints every mount below every turret, and all towers below the enemies already in the layer", () => {
    const layer = makeLayer();
    const enemy = document.createElementNS(SVG_NS, "use");
    enemy.setAttribute("href", "#enemy-minion-f0");
    layer.appendChild(enemy);
    const manager = new TowerManager(makeTheme());
    manager.init(layer);
    manager.syncFromGameEngine([makeTower({}), makeTower({ id: "tower-2", x: 136 })], 0);
    expect(drawnHrefs(layer)).toEqual([
      "#tower-basic-mount",
      "#tower-basic-mount",
      "#tower-basic-f0",
      "#tower-basic-f0",
      "#enemy-minion-f0",
    ]);
  });

  it("removes a sold tower and leaves the layer as it was on dispose", () => {
    const { layer, manager } = startManager();
    manager.syncFromGameEngine([makeTower({}), makeTower({ id: "tower-2", x: 136 })], 0);
    manager.syncFromGameEngine([makeTower({})], 0);
    expect(layer.querySelectorAll("use")).toHaveLength(2);
    manager.dispose();
    expect(layer.childElementCount).toBe(0);
  });

  it("draws base sentries as turrets without a mount, on the same fire clip", () => {
    const { layer, manager } = startManager();
    const sentry: BaseSentrySnapshot = {
      x: 54,
      y: 54,
      tileX: 1,
      tileY: 1,
      angle: 0,
      sprite: "sniper",
      fireAnimTime: 1,
    };
    const visual = { animation: fireClip, color: "#c8c8c8" };
    manager.syncBaseSentries([sentry], 1, null, visual, visual, 0);
    expect(drawnHrefs(layer)).toEqual(["#tower-sniper-f1"]);
    expect(drawnSprites(layer)[0]!.getAttribute("width")).toBe("18");
  });
});
