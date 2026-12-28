/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import { applyCommand } from "@/sim/applyCommand.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import {
  commitPlacement,
  legalSites,
  progressiveConfigFromMap,
  replayProgressiveBoard,
} from "@/sim/grid/ProgressiveMap.js";
import type { MapCacheSite } from "@/sim/mapSites.js";
import { NavMeshBuilder } from "@/sim/navmesh/NavMeshBuilder.js";
import type { Tower } from "@/sim/towers/Tower.js";
import { createTestPersistState, createTestThemeBundle, MockHostBindings } from "../../helpers/mock-stores.js";

interface BlockPlacement {
  templateIndex: number;
  rotation: number;
  blockX: number;
  blockY: number;
}

function progressiveEngine(mapIndex: number): GameEngine {
  const engine = new GameEngine(createTestPersistState(), createTestThemeBundle(), new MockHostBindings(), mapIndex);
  engine.loadMap(mapIndex);
  engine.runState.state = GameState.PLAYING;
  return engine;
}

function currentBoard(engine: GameEngine) {
  return replayProgressiveBoard(progressiveConfigFromMap(engine.runState.map)!, engine.progressivePlacements);
}

function offeredPlacements(engine: GameEngine): BlockPlacement[] {
  const { board, catalog } = currentBoard(engine);
  return engine.progressiveOffer.flatMap((templateIndex) =>
    legalSites(board, catalog, templateIndex).map((site) => ({
      templateIndex,
      rotation: site.rotation,
      blockX: site.blockX,
      blockY: site.blockY,
    })),
  );
}

function place(engine: GameEngine, block: BlockPlacement): void {
  expect(engine.placeProgressiveBlock(block.templateIndex, block.rotation, block.blockX, block.blockY)).toBe(true);
}

function undo(engine: GameEngine): boolean {
  return applyCommand(engine, { commandId: 1, type: "action:undoProgressivePlacement" });
}

function clickTile(engine: GameEngine, tileX: number, tileY: number): void {
  const world = engine.grid!.tileToWorld(tileX, tileY);
  applyCommand(engine, { commandId: 1, type: "input:click", worldX: world.x, worldY: world.y });
}

function buildAt(engine: GameEngine, towerType: string, tileX: number, tileY: number): Tower {
  applyCommand(engine, { commandId: 1, type: "action:selectBuildType", towerType });
  clickTile(engine, tileX, tileY);
  applyCommand(engine, { commandId: 1, type: "action:cancelBuildMode" });
  return engine.towerManager!.towerAt(tileX, tileY)!;
}

// Plays hold waves until a placement stamps a cache, and leaves that undo window open.
function placeBlockWithCache(): { engine: GameEngine; block: BlockPlacement; cache: MapCacheSite } {
  for (let mapIndex = 36; mapIndex < 48; mapIndex++) {
    const engine = progressiveEngine(mapIndex);
    for (let wave = 3; wave <= 30; wave += 3) {
      engine.debug("setWave", wave);
      const earlierIds = new Set(engine.mapCaches.map((cache) => cache.id));
      const block = offeredPlacements(engine)[0]!;
      place(engine, block);
      const cache = engine.mapCaches.find((site) => !earlierIds.has(site.id));
      if (cache) {
        engine.runState.gold = 10_000;
        return { engine, block, cache: structuredClone(cache) };
      }
      engine.togglePause();
    }
  }
  throw new Error("no placement stamped a cache");
}

describe("undoing a progressive placement with a cache on the block", () => {
  it("is refused once the cache is unlocked or its card taken, so a card cannot be claimed twice", () => {
    const { engine, cache } = placeBlockWithCache();
    clickTile(engine, cache.tileX, cache.tileY);
    expect(applyCommand(engine, { commandId: 1, type: "action:unlockCache" })).toBe(true);
    applyCommand(engine, { commandId: 1, type: "action:dismissBonus" });
    expect(engine.progressivePlacementUndo).toBeNull();
    expect(undo(engine)).toBe(false);

    clickTile(engine, cache.tileX, cache.tileY);
    expect(applyCommand(engine, { commandId: 1, type: "action:pickBonus", index: 0 })).toBe(true);
    expect(undo(engine)).toBe(false);
    expect(engine.mapCaches.some((site) => site.id === cache.id)).toBe(false);
    engine.togglePause();
    expect(engine.runState.state).toBe(GameState.PLAYING);
    expect(engine.waveManager!.countdownActive).toBe(true);
  });

  it("is refused once a package broken open for free is claimed", () => {
    const { engine, cache } = placeBlockWithCache();
    const live = engine.mapCaches.find((site) => site.id === cache.id)!;
    live.hp = 0;
    live.unlocked = true;
    clickTile(engine, cache.tileX, cache.tileY);
    expect(applyCommand(engine, { commandId: 1, type: "action:pickBonus", index: 0 })).toBe(true);
    expect(undo(engine)).toBe(false);
  });

  it("is refused while the card picker is open and allowed again after a dismiss", () => {
    const { engine, cache } = placeBlockWithCache();
    clickTile(engine, cache.tileX, cache.tileY);
    expect(engine.runState.bonusPicker).not.toBeNull();
    expect(undo(engine)).toBe(false);
    expect(engine.progressivePlacementHold).toBe(false);
    applyCommand(engine, { commandId: 1, type: "action:dismissBonus" });
    expect(undo(engine)).toBe(true);
  });

  it("brings the same cache id and offer back when the block is placed again", () => {
    const { engine, block, cache } = placeBlockWithCache();
    for (let round = 0; round < 3; round++) {
      expect(undo(engine)).toBe(true);
      expect(engine.mapCaches.some((site) => site.id === cache.id)).toBe(false);
      place(engine, block);
      expect(engine.mapCaches.find((site) => site.id === cache.id)).toEqual(cache);
    }
  });
});

describe("undoing a progressive placement that filled a pocket", () => {
  function offerRngState(engine: GameEngine): number {
    return engine.captureCheckpoint()!.progressive!.offerRngState;
  }

  function placeBlockWithFill(): { engine: GameEngine; block: BlockPlacement; stateBefore: number } {
    for (let mapIndex = 36; mapIndex < 48; mapIndex++) {
      const engine = progressiveEngine(mapIndex);
      for (let wave = 3; wave <= 30; wave += 3) {
        engine.debug("setWave", wave);
        const stateBefore = offerRngState(engine);
        const blocks = offeredPlacements(engine);
        const { board, catalog } = currentBoard(engine);
        const filling = blocks.find(({ templateIndex, rotation, blockX, blockY }) =>
          commitPlacement(board, catalog, templateIndex, rotation, blockX, blockY, () => 0)?.added.some(
            (placed) => placed.fill,
          ),
        );
        place(engine, filling ?? blocks[0]!);
        if (filling) return { engine, block: filling, stateBefore };
        engine.togglePause();
      }
    }
    throw new Error("no placement filled a pocket");
  }

  it("rewinds the offer stream, so the same block brings the same fill and the same later offers", () => {
    const { engine, block, stateBefore } = placeBlockWithFill();
    const placements = structuredClone(engine.progressivePlacements);
    const stateAfter = offerRngState(engine);
    expect(stateAfter).not.toBe(stateBefore);
    expect(undo(engine)).toBe(true);
    expect(offerRngState(engine)).toBe(stateBefore);
    place(engine, block);
    expect(engine.progressivePlacements).toEqual(placements);
    expect(offerRngState(engine)).toBe(stateAfter);
  });
});

describe("undoing a progressive placement with towers built in the undo window", () => {
  function worldKey(engine: GameEngine, tileX: number, tileY: number): string {
    const world = engine.grid!.tileToWorld(tileX, tileY);
    return `${world.x},${world.y}`;
  }

  function tileKeys(engine: GameEngine, wanted: (tileX: number, tileY: number) => boolean): Set<string> {
    const keys = new Set<string>();
    for (let tileY = 0; tileY < engine.grid!.height; tileY++) {
      for (let tileX = 0; tileX < engine.grid!.width; tileX++) {
        if (wanted(tileX, tileY)) keys.add(worldKey(engine, tileX, tileY));
      }
    }
    return keys;
  }

  function firstTile(engine: GameEngine, wanted: (tileX: number, tileY: number) => boolean) {
    for (let tileY = 0; tileY < engine.grid!.height; tileY++) {
      for (let tileX = 0; tileX < engine.grid!.width; tileX++) {
        if (engine.grid!.canBuild(tileX, tileY) && wanted(tileX, tileY)) return { tileX, tileY };
      }
    }
    throw new Error("no matching buildable tile");
  }

  it("refunds the ones the smaller layout has no room for and keeps the rest", () => {
    const engine = progressiveEngine(36);
    engine.runState.gold = 10_000;
    engine.debug("setWave", 3);
    const grid = engine.grid!;
    const block = offeredPlacements(engine)[0]!;
    const landBefore = tileKeys(engine, (tileX, tileY) => !grid.isVoid(tileX, tileY));
    const spawnsBefore = tileKeys(engine, (tileX, tileY) => grid.isSpawn(tileX, tileY));
    const isNewLand = (tileX: number, tileY: number) => !landBefore.has(worldKey(engine, tileX, tileY));

    place(engine, block);

    const goldAfterPlacement = engine.runState.gold;
    const oldLand = firstTile(engine, (tileX, tileY) => grid.isTerrain(tileX, tileY) && !isNewLand(tileX, tileY));
    const survivor = buildAt(engine, "basic", oldLand.tileX, oldLand.tileY);
    const goldForSurvivor = goldAfterPlacement - engine.runState.gold;
    expect(goldForSurvivor).toBeGreaterThan(0);

    const terrain = firstTile(engine, (tileX, tileY) => grid.isTerrain(tileX, tileY) && isNewLand(tileX, tileY));
    const terrainTower = buildAt(engine, "sniper", terrain.tileX, terrain.tileY);
    applyCommand(engine, { commandId: 1, type: "action:selectTower", towerId: terrainTower.id });
    applyCommand(engine, { commandId: 1, type: "action:upgradeSelected" });
    expect(terrainTower.level).toBe(2);
    const path = firstTile(engine, (tileX, tileY) => grid.isPath(tileX, tileY) && isNewLand(tileX, tileY));
    const pathTower = buildAt(engine, "sturdyWall", path.tileX, path.tileY);
    const mouth = firstTile(engine, (tileX, tileY) => spawnsBefore.has(worldKey(engine, tileX, tileY)));
    const mouthTower = buildAt(engine, "sturdyWall", mouth.tileX, mouth.tileY);
    expect(engine.towerManager!.towers).toEqual([survivor, terrainTower, pathTower, mouthTower]);
    const besieger = engine.enemyManager!.spawn("minion", 1, 0, 3)!;
    besieger.applySiege(pathTower);
    applyCommand(engine, { commandId: 1, type: "action:selectTower", towerId: terrainTower.id });

    expect(undo(engine)).toBe(true);
    expect(engine.towerManager!.towers).toEqual([survivor]);
    expect(besieger.siegeTower).toBeNull();
    expect(besieger.routingMode).toBe("default");
    expect(engine.towerManager!.towerAt(survivor.tileX, survivor.tileY)).toBe(survivor);
    expect(engine.runState.gold).toBe(goldAfterPlacement - goldForSurvivor);
    expect(engine.runState.selectedTowerId).toBeNull();
    expect([...grid.terrainTowers]).toEqual([`${survivor.tileX},${survivor.tileY}`]);
    expect(grid.blocked.size).toBe(0);

    place(engine, block);
    expect(buildAt(engine, "sniper", terrain.tileX, terrain.tileY)?.type).toBe("sniper");
  });
});

describe("placing a progressive block whose walk mesh does not take every tower", () => {
  it("syncs the mesh again on the next tick", () => {
    const engine = progressiveEngine(36);
    engine.debug("setWave", 3);
    const syncTowers = vi.spyOn(NavMeshBuilder.prototype, "syncTowers").mockReturnValueOnce(false);
    place(engine, offeredPlacements(engine)[0]!);
    expect(syncTowers).toHaveBeenCalledTimes(1);
    engine.togglePause();
    engine.update(1 / 60);
    engine.update(1 / 60);
    expect(syncTowers).toHaveBeenCalledTimes(2);
    syncTowers.mockRestore();
  });
});

describe("placing a progressive block while an enemy attacks the base", () => {
  it("does not hand the attacker a crowd agent on the new walk mesh", () => {
    const engine = progressiveEngine(36);
    engine.debug("setWave", 3);
    const attacker = engine.enemyManager!.spawn("minion", 1, 0, 3)!;
    const walker = engine.enemyManager!.spawn("minion", 1, 0, 3)!;
    engine.crowdManager!.removeAgent(attacker);
    attacker.attackingBase = true;
    place(engine, offeredPlacements(engine)[0]!);
    expect(walker.agent).not.toBeNull();
    expect(attacker.agent).toBeNull();
  });
});
