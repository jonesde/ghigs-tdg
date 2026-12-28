import type { Sprite } from "pixi.js";
import { describe, expect, it, vi } from "vitest";
import { GRID_TILE_SIZE } from "@/content/gridConstants.js";
import { CombatEffectsLayer } from "@/render/pixi/CombatEffectsLayer.js";
import { EnemySpriteLayer } from "@/render/pixi/EnemySpriteLayer.js";
import { TowerSpriteLayer } from "@/render/pixi/TowerSpriteLayer.js";
import { buildThemeTextures } from "@/render/pixi/themeTextures.js";
import type { EnemySnapshot, TowerSnapshot } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { buildTestTower, createTestEngine } from "../../helpers/engine-snapshot.js";
import { mockDefaultTheme } from "../../helpers/mock-stores.js";
import { emptyThemeTextures, stubGlowTextures } from "../../helpers/pixi-layers.js";

const noEnemyPosition = () => null;

function towerSnapshots(): TowerSnapshot[] {
  const engine = createTestEngine();
  buildTestTower(engine);
  return buildSnapshot(engine, 0).towers;
}

describe("effects delivered by a long step", () => {
  // One 8x step at a 30 Hz render rate, longer than a flash and most of a bolt.
  const longStep = stepSecondsForTimeScale(8) * 8;

  it("shows a muzzle flash on the frame that delivers the shot, then ages it out", () => {
    const towers = towerSnapshots();
    const layer = new TowerSpriteLayer(emptyThemeTextures(), stubGlowTextures());
    layer.ingest(
      towers.map((tower) => ({ ...tower, fireAnimTime: 5 })),
      [],
      1,
      null,
    );
    layer.draw(1, longStep);
    const flash = layer.flashes.children[0] as Sprite;
    expect(flash.visible).toBe(true);
    expect(flash.alpha).toBeCloseTo(0.7, 5);

    layer.draw(1, 0);
    expect(flash.visible).toBe(false);
  });

  it("draws a bolt and a stun mark on the frame that delivers them, then ages them out", () => {
    const layer = new CombatEffectsLayer(stubGlowTextures());
    layer.ingest([], [{ x1: 0, y1: 0, x2: 50, y2: 0, simSeconds: 1 }], [{ x: 200, y: 200, simSeconds: 1 }], 1);
    layer.draw(1, longStep * 2, [], noEnemyPosition);
    expect(layer.arcs.context.instructions).toHaveLength(4);

    layer.draw(1, 0, [], noEnemyPosition);
    expect(layer.arcs.context.instructions).toHaveLength(0);
  });

  it("draws a death pop on the frame that delivers the death, then ages it out", () => {
    const engine = createTestEngine();
    engine.enemyManager!.spawn("minion", 1, 0, 1);
    const layer = new EnemySpriteLayer(emptyThemeTextures(), stubGlowTextures());
    layer.ingest(buildSnapshot(engine, 0).enemies);
    layer.ingest([]);
    layer.draw(1, 1);
    expect(layer.pops.context.instructions).toHaveLength(1);

    layer.draw(1, 0);
    expect(layer.pops.context.instructions).toHaveLength(0);
  });
});

describe("stun marks", () => {
  function drawnMarks(layer: CombatEffectsLayer): number {
    layer.draw(1, 0, [], noEnemyPosition);
    // Two strokes per mark.
    return layer.arcs.context.instructions.length / 2;
  }

  it("keeps one mark per enemy and restarts it on a new stun", () => {
    const layer = new CombatEffectsLayer(stubGlowTextures());
    for (let snapshot = 0; snapshot < 10; snapshot++) {
      layer.ingest([], undefined, [{ x: snapshot, y: 1, simSeconds: 1, targetId: 7 }], 1);
    }
    layer.ingest([], undefined, [{ x: 1, y: 1, simSeconds: 1, targetId: 8 }], 1);
    expect(drawnMarks(layer)).toBe(2);

    layer.draw(1, 0.2, [], noEnemyPosition);
    layer.ingest([], undefined, [{ x: 1, y: 1, simSeconds: 1.2, targetId: 7 }], 1.2);
    layer.draw(1, 0.2, [], noEnemyPosition);
    expect(drawnMarks(layer)).toBe(1);
  });

  it("keeps separate marks for stuns that name no enemy", () => {
    const layer = new CombatEffectsLayer(stubGlowTextures());
    layer.ingest(
      [],
      undefined,
      [
        { x: 1, y: 1, simSeconds: 1 },
        { x: 90, y: 1, simSeconds: 1 },
      ],
      1,
    );
    expect(drawnMarks(layer)).toBe(2);
  });
});

describe("flyers", () => {
  function flyer(): EnemySnapshot {
    const engine = createTestEngine();
    engine.enemyManager!.spawn("jet", 1, 0, 1);
    return buildSnapshot(engine, 0).enemies[0]!;
  }

  it("places stun marks and the death pop on the lifted sprite, not on its shadow", () => {
    const enemy = flyer();
    const layer = new EnemySpriteLayer(emptyThemeTextures(), stubGlowTextures());
    layer.ingest([enemy]);
    layer.draw(1, 0);
    const sprite = layer.air.children[0] as Sprite;
    const spriteY = sprite.position.y;
    expect(spriteY).toBeLessThan(enemy.y);
    expect(layer.positionOf(enemy.id, 1)).toEqual({ x: enemy.x, y: spriteY });

    const circle = vi.spyOn(layer.pops, "circle");
    layer.ingest([]);
    layer.draw(1, 0);
    expect(circle.mock.calls[0]!.slice(0, 2)).toEqual([enemy.x, spriteY]);
  });

  it("leaves a walker at its ground point", () => {
    const engine = createTestEngine();
    engine.enemyManager!.spawn("minion", 1, 0, 1);
    const walker = buildSnapshot(engine, 0).enemies[0]!;
    const layer = new EnemySpriteLayer(emptyThemeTextures(), stubGlowTextures());
    layer.ingest([walker]);
    expect(layer.positionOf(walker.id, 1)).toEqual({ x: walker.x, y: walker.y });
  });
});

describe("a tower type without art", () => {
  it("draws the tinted dot at sprite size from the first frame", () => {
    const glow = stubGlowTextures();
    const layer = new TowerSpriteLayer(emptyThemeTextures(), glow);
    layer.ingest(towerSnapshots(), [], 1, null);
    layer.draw(1, 0);
    const sprite = layer.bodies.children[0] as Sprite;
    expect(sprite.texture).toBe(glow.softDot);
    expect(sprite.scale.x).toBeCloseTo((GRID_TILE_SIZE * 0.75) / glow.softDot.width, 10);
    expect(sprite.tint).not.toBe(0xffffff);
  });

  it("gets no frames from art the browser cannot decode", async () => {
    // jsdom has no Image.decode, so every frame takes the failure path.
    const { towers, enemies } = await buildThemeTextures(mockDefaultTheme, {}, {});
    expect(towers.get("basic")!.frames).toEqual([]);
    expect(enemies.get("minion")!.walking).toEqual([]);
  });
});
