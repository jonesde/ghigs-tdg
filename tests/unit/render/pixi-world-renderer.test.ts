import { Application, type Container } from "pixi.js";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CombatEffectsLayer } from "@/render/pixi/CombatEffectsLayer.js";
import { EnemySpriteLayer } from "@/render/pixi/EnemySpriteLayer.js";
import { lightningBoltColor, PixiWorldRenderer } from "@/render/pixi/PixiWorldRenderer.js";
import { TowerSpriteLayer } from "@/render/pixi/TowerSpriteLayer.js";
import type { SimulationSnapshot } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { createTestEngine } from "../../helpers/engine-snapshot.js";
import { emptyThemeTextures, stubGlowTextures } from "../../helpers/pixi-layers.js";

const themeInput = { theme: null, defaultEnemyVisuals: {}, defaultTowerVisuals: {} };
const viewRect = { originX: 0, originY: 0, width: 1000, height: 800 };

// The renderer after init, with everything but the WebGL context real.
function rendererWithStubApplication() {
  const application = {
    screen: { width: 1000, height: 800 },
    renderer: { resolution: 1 },
    render: vi.fn(),
    resize: vi.fn(),
  };
  const renderer = new PixiWorldRenderer();
  const glow = stubGlowTextures();
  Object.assign(renderer, {
    application,
    enemies: new EnemySpriteLayer(emptyThemeTextures(), glow),
    towers: new TowerSpriteLayer(emptyThemeTextures(), glow),
    effects: new CombatEffectsLayer(emptyThemeTextures(), glow, 0xffffff),
  });
  renderer.setViewRect(viewRect);
  const { world } = renderer as unknown as { world: { position: { x: number; y: number } } };
  const draw = (snapshot: SimulationSnapshot) =>
    renderer.render({ snapshot, animDt: 0, particles: [], baseCenter: null });
  return { renderer, application, world, draw };
}

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("PixiWorldRenderer init", () => {
  it("reports failure without WebGL, so the SVG fallback runs", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const host = document.createElement("div");
    expect(await new PixiWorldRenderer().init(host, themeInput)).toBe(false);
    expect(host.querySelector("canvas")).toBeNull();
  });

  it("accepts only the WebGL renderer and turns Pixi's pointer events off", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const init = vi.spyOn(Application.prototype, "init").mockRejectedValue(new Error("stop here"));
    await new PixiWorldRenderer().init(document.createElement("div"), themeInput);
    expect(init.mock.calls[0]![0]).toMatchObject({
      preference: ["webgl"],
      eventMode: "none",
      eventFeatures: { move: false, globalMove: false, click: false, wheel: false },
    });
  });
});

describe("PixiWorldRenderer containers", () => {
  it("stacks shadows, units, shots and marks in one fixed order", async () => {
    vi.spyOn(Application.prototype, "init").mockImplementation(async function (this: Application) {
      Object.assign(this, { renderer: { canvas: document.createElement("canvas") } });
    });
    const renderer = new PixiWorldRenderer();
    expect(await renderer.init(document.createElement("div"), themeInput)).toBe(true);
    const { world, enemies, towers, effects } = renderer as unknown as {
      world: Container;
      enemies: EnemySpriteLayer;
      towers: TowerSpriteLayer;
      effects: CombatEffectsLayer;
    };
    const expectedOrder = [
      towers.mountShadows,
      enemies.groundShadows,
      towers.mounts,
      towers.turretShadows,
      towers.turrets,
      enemies.airShadows,
      enemies.ground,
      effects.trails,
      effects.projectileGlows,
      effects.shots,
      enemies.deaths,
      enemies.air,
      towers.flashes,
      effects.particles,
      effects.arcs,
      enemies.pops,
      towers.marks,
      enemies.bars,
      enemies.labels,
    ];
    expect(world.children.map((child) => expectedOrder.indexOf(child))).toEqual(expectedOrder.map((_, index) => index));
    const additive = world.children.filter((child) => child.blendMode === "add");
    expect(additive).toEqual([effects.trails, effects.projectileGlows, effects.arcs, enemies.pops]);
  });
});

describe("lightning bolt color", () => {
  const lightning = (color: string) => ({ lightning: { name: "", color, icon: "", animation: null } });

  it("is the lightning tower's theme color, mixed toward white", () => {
    const theme = { id: "world", label: "World", towers: lightning("#000000"), enemies: {}, regions: [] };
    const defaults = lightning("#205088");
    expect(lightningBoltColor({ ...themeInput, theme, defaultTowerVisuals: defaults })).toBe(0x737373);
    expect(lightningBoltColor({ ...themeInput, defaultTowerVisuals: defaults })).toBe(0x849fbe);
    expect(lightningBoltColor(themeInput)).toBeGreaterThan(0);
  });
});

describe("PixiWorldRenderer base-hit shake", () => {
  it("settles by wall time while the game is paused", () => {
    let nowMs = 1000;
    vi.spyOn(performance, "now").mockImplementation(() => nowMs);
    vi.spyOn(Math, "random").mockReturnValue(1);
    const { world, draw } = rendererWithStubApplication();
    const before = buildSnapshot(createTestEngine(), 1);
    const hit = {
      ...before,
      frameId: before.frameId + 1,
      meta: { ...before.meta, baseHealth: before.meta.baseHealth - 5 },
    };
    draw(before);
    expect(world.position.x).toBe(0);

    nowMs += 16;
    draw(hit);
    const firstOffset = world.position.x;
    expect(firstOffset).toBeGreaterThan(0);
    expect(firstOffset).toBeLessThanOrEqual(2.5);

    nowMs += 90;
    draw(hit);
    expect(world.position.x).toBeGreaterThan(0);
    expect(world.position.x).toBeLessThan(firstOffset);

    nowMs += 100;
    draw(hit);
    expect(world.position.x).toBe(0);
    expect(world.position.y).toBe(0);
  });
});

describe("PixiWorldRenderer resolution", () => {
  it("follows the device pixel ratio up to 2, on resize and between frames", () => {
    const { renderer, application, draw } = rendererWithStubApplication();
    const snapshot = buildSnapshot(createTestEngine(), 1);
    draw(snapshot);
    expect(application.resize).not.toHaveBeenCalled();

    vi.stubGlobal("devicePixelRatio", 1.5);
    renderer.resize();
    expect(application.renderer.resolution).toBe(1.5);
    expect(application.resize).toHaveBeenCalledTimes(1);

    vi.stubGlobal("devicePixelRatio", 3);
    draw(snapshot);
    draw(snapshot);
    expect(application.renderer.resolution).toBe(2);
    expect(application.resize).toHaveBeenCalledTimes(2);
  });
});
