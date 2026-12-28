/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import type { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";
import { firstTile, freshEngine } from "../../helpers/simFixtures";

function buildWallOnPath(engine: GameEngine) {
  const grid = engine.grid!;
  const tile = firstTile(grid, (tileX, tileY) => grid.isPath(tileX, tileY) && grid.canBuild(tileX, tileY))!;
  return engine.towerManager!.build("sturdyWall", tile.x, tile.y, engine.persistState, grid)!;
}

describe("loading a map on an engine that already ran one", () => {
  it("rebuilds colliders for a tower that brings the new grid to the old path version", () => {
    const engine = freshEngine();
    engine.runState.state = GameState.PLAYING;
    buildWallOnPath(engine);
    engine.update(fixedDeltaSeconds);
    const firstRunVersion = engine.grid!.pathVersion;

    engine.loadMap(0);
    engine.runState.state = GameState.PLAYING;
    buildWallOnPath(engine);
    expect(engine.grid!.pathVersion).toBe(firstRunVersion);
    const rebuildTowers = vi.spyOn(engine.physicsWorld!, "rebuildTowers");
    engine.update(fixedDeltaSeconds);
    expect(rebuildTowers).toHaveBeenCalledTimes(1);
  });

  it("drops a sell confirm the earlier run never used", async () => {
    const engine = freshEngine();
    const tower = buildWallOnPath(engine);
    tower._gameSeconds = 1000;
    engine.selectTowerById(tower.id);
    engine.sellSelected();
    await Promise.resolve();

    engine.loadMap(0);
    const nextTower = buildWallOnPath(engine);
    expect(nextTower.id).toBe(tower.id);
    expect(() => engine.executeSellById(nextTower.id)).toThrow("no confirmed sell request");
    expect(engine.towerManager!.towers).toEqual([nextTower]);
  });
});
