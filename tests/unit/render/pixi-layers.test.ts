import type { Sprite } from "pixi.js";
import { describe, expect, it } from "vitest";
import { CombatEffectsLayer } from "@/render/pixi/CombatEffectsLayer.js";
import { EnemySpriteLayer } from "@/render/pixi/EnemySpriteLayer.js";
import { TowerSpriteLayer } from "@/render/pixi/TowerSpriteLayer.js";
import type { TowerSnapshot } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { buildTestTower, createTestEngine } from "../../helpers/engine-snapshot.js";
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
