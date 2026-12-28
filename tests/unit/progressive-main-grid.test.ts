import { describe, expect, it } from "vitest";
import { applyCommand } from "@/sim/applyCommand.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { Grid } from "@/sim/grid/Grid.js";
import {
  generateProgressiveMap,
  legalSites,
  progressiveConfigFromMap,
  replayProgressiveBoard,
} from "@/sim/grid/ProgressiveMap.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { SnapshotStore } from "@/sim/SnapshotStore.js";
import type { GameStore } from "@/stores/game.js";
import {
  createTestGameStore,
  createTestPersistState,
  createTestThemeBundle,
  MockHostBindings,
} from "../helpers/mock-stores.js";

const progressiveMapIndex = 36;

// Applies tower messages to the main-thread grid the way SvgGameRoot does.
class GridSyncHost extends MockHostBindings {
  gameStore: GameStore | null = null;
  checkpoint: RunCheckpoint | null = null;

  syncGridTower(tileX: number, tileY: number, placed: boolean): void {
    if (placed) this.gameStore?.grid?.registerTower(tileX, tileY);
    else this.gameStore?.grid?.unregisterTower(tileX, tileY);
  }

  saveCheckpoint(checkpoint: RunCheckpoint | null): void {
    if (checkpoint) this.checkpoint = checkpoint;
  }
}

function startRun() {
  const gameStore = createTestGameStore() as GameStore;
  const host = new GridSyncHost();
  host.gameStore = gameStore;
  const engine = new GameEngine(createTestPersistState(), createTestThemeBundle(), host, progressiveMapIndex);
  engine.loadMap(progressiveMapIndex);
  const startMap = generateProgressiveMap(progressiveConfigFromMap(engine.runState.map)!);
  gameStore.initMap(progressiveMapIndex, startMap, new Grid(startMap));
  const snapshotStore = new SnapshotStore(gameStore);
  let frameId = 0;
  const post = () => snapshotStore.apply(buildSnapshot(engine, ++frameId));
  return { engine, gameStore, host, post };
}

type Run = ReturnType<typeof startRun>;

function tilesWithDifferentBuildAnswer({ engine, gameStore }: Run): string[] {
  const workerGrid = engine.grid!;
  const mainGrid = gameStore.grid!;
  expect([mainGrid.width, mainGrid.height]).toEqual([workerGrid.width, workerGrid.height]);
  const different: string[] = [];
  for (let tileY = 0; tileY < workerGrid.height; tileY++) {
    for (let tileX = 0; tileX < workerGrid.width; tileX++) {
      if (mainGrid.canBuild(tileX, tileY) !== workerGrid.canBuild(tileX, tileY)) different.push(`${tileX},${tileY}`);
    }
  }
  return different;
}

function buildOnFirst(engine: GameEngine, tileType: "path" | "terrain"): void {
  const grid = engine.grid!;
  engine.runState.gold = 100_000;
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      if (grid.tiles[tileY]![tileX]!.type !== tileType || !grid.canBuild(tileX, tileY)) continue;
      const world = grid.tileToWorld(tileX, tileY);
      const countBefore = engine.towerManager!.towers.length;
      applyCommand(engine, { commandId: 1, type: "action:selectBuildType", towerType: "basic" });
      applyCommand(engine, { commandId: 2, type: "input:click", worldX: world.x, worldY: world.y });
      applyCommand(engine, { commandId: 3, type: "action:cancelBuildMode" });
      expect(engine.towerManager!.towers).toHaveLength(countBefore + 1);
      return;
    }
  }
  throw new Error(`no buildable ${tileType} tile`);
}

// Prefers a site whose growth moves the origin, so every tile index changes.
function placeOfferedBlock(engine: GameEngine): void {
  engine.debug("setWave", 3);
  const replayed = replayProgressiveBoard(progressiveConfigFromMap(engine.runState.map)!, engine.progressivePlacements);
  const candidates = engine.progressiveOffer.flatMap((templateIndex) =>
    legalSites(replayed.board, replayed.catalog, templateIndex).map((site) => ({ templateIndex, ...site })),
  );
  const site = candidates.sort(
    (left, right) => Math.min(left.blockX, left.blockY) - Math.min(right.blockX, right.blockY),
  )[0]!;
  const originBefore = [engine.grid!.worldOriginX, engine.grid!.worldOriginY];
  expect(engine.placeProgressiveBlock(site.templateIndex, site.rotation, site.blockX, site.blockY)).toBe(true);
  expect([engine.grid!.worldOriginX, engine.grid!.worldOriginY]).not.toEqual(originBefore);
}

describe("main-thread grid of a progressive board", () => {
  it("answers canBuild like the worker after a growth, a sale, and an undo", () => {
    const run = startRun();
    const { engine, post } = run;
    engine.runState.state = GameState.PLAYING;
    buildOnFirst(engine, "terrain");
    buildOnFirst(engine, "path");
    buildOnFirst(engine, "path");
    post();
    expect(tilesWithDifferentBuildAnswer(run)).toEqual([]);

    const [terrainTower, ghostTower, pathTower] = engine.towerManager!.towers;
    ghostTower!.isGhost = true;
    engine.grid!.setTowerGhost(ghostTower!.tileX, ghostTower!.tileY);
    placeOfferedBlock(engine);
    post();
    expect(run.gameStore.grid!.canBuild(terrainTower!.tileX, terrainTower!.tileY)).toBe(false);
    expect(run.gameStore.grid!.canBuild(ghostTower!.tileX, ghostTower!.tileY)).toBe(false);
    expect(tilesWithDifferentBuildAnswer(run)).toEqual([]);

    engine.executeCancel(pathTower!);
    engine.executeCancel(ghostTower!);
    post();
    expect(run.gameStore.grid!.canBuild(pathTower!.tileX, pathTower!.tileY)).toBe(true);
    expect(run.gameStore.grid!.canBuild(ghostTower!.tileX, ghostTower!.tileY)).toBe(true);
    expect(tilesWithDifferentBuildAnswer(run)).toEqual([]);

    expect(engine.undoProgressivePlacement()).toBe(true);
    post();
    expect(run.gameStore.grid!.canBuild(terrainTower!.tileX, terrainTower!.tileY)).toBe(false);
    expect(tilesWithDifferentBuildAnswer(run)).toEqual([]);
  });

  it("knows the restored towers when a grown board resumes from a checkpoint", () => {
    const saved = startRun();
    saved.engine.runState.state = GameState.PLAYING;
    buildOnFirst(saved.engine, "terrain");
    buildOnFirst(saved.engine, "path");
    placeOfferedBlock(saved.engine);
    saved.engine.togglePause();
    saved.engine.waveManager!.startNextWave();
    saved.engine.waveManager!.queue.length = 0;
    saved.engine.enemyManager!.clear();
    saved.engine.update(1 / 60);
    expect(saved.host.checkpoint!.progressive!.stamps.length).toBeGreaterThan(0);

    const resumed = startRun();
    expect(resumed.engine.restoreCheckpoint(structuredClone(saved.host.checkpoint!))).toBe(true);
    resumed.post();
    const towers = resumed.engine.towerManager!.towers;
    expect(towers).toHaveLength(2);
    for (const tower of towers) expect(resumed.gameStore.grid!.canBuild(tower.tileX, tower.tileY)).toBe(false);
    expect(tilesWithDifferentBuildAnswer(resumed)).toEqual([]);
  });
});
