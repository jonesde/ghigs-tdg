/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { RunCheckpointSchema } from "@/content/schemas/runCheckpoint.js";
import { applyCommand } from "@/sim/applyCommand.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { forkRunSeed, mulberry32 } from "@/sim/grid/Map.js";
import { legalSites, progressiveConfigFromMap, replayProgressiveBoard } from "@/sim/grid/ProgressiveMap.js";
import { createDefaultPersistState } from "@/sim/PersistState.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { baseSelectionId } from "@/sim/towers/BaseDefense.js";
import { createTestThemeBundle, MockHostBindings } from "../../helpers/mock-stores";

const stepSeconds = stepSecondsForTimeScale(8);

class CheckpointHost extends MockHostBindings {
  checkpoints: (RunCheckpoint | null)[] = [];
  saveCheckpoint(checkpoint: RunCheckpoint | null): void {
    this.checkpoints.push(checkpoint);
  }
}

function persistWithUnlocks() {
  const persist = createDefaultPersistState();
  for (const unlocks of Object.values(persist.unlocked)) unlocks.levels = unlocks.levels.map(() => true);
  return persist;
}

function buildAt(engine: GameEngine, towerType: string, tileX: number, tileY: number, commandId: number): void {
  const world = engine.grid!.tileToWorld(tileX, tileY);
  applyCommand(engine, { commandId, type: "action:selectBuildType", towerType });
  applyCommand(engine, { commandId: commandId + 1, type: "input:click", worldX: world.x, worldY: world.y });
  applyCommand(engine, { commandId: commandId + 2, type: "action:cancelBuildMode" });
}

function firstBuildableTiles(engine: GameEngine, count: number): { x: number; y: number }[] {
  const grid = engine.grid!;
  const tiles: { x: number; y: number }[] = [];
  for (let tileY = 0; tileY < grid.height && tiles.length < count; tileY++) {
    for (let tileX = 0; tileX < grid.width && tiles.length < count; tileX++) {
      if (grid.isTerrain(tileX, tileY) && grid.canBuild(tileX, tileY)) tiles.push({ x: tileX, y: tileY });
    }
  }
  return tiles;
}

const progressiveMapIndex = 36;

// Ends the wave in flight the way a full kill does: nothing queued, nothing alive.
function clearWave(engine: GameEngine): void {
  engine.waveManager!.queue.length = 0;
  engine.enemyManager!.clear();
  engine.update(stepSeconds);
}

function startWaves(engine: GameEngine, throughWave: number): void {
  const waveManager = engine.waveManager!;
  while (waveManager.currentWave < throughWave) waveManager.startNextWave();
}

function placeFirstOffer(engine: GameEngine): void {
  const replayed = replayProgressiveBoard(progressiveConfigFromMap(engine.runState.map)!, engine.progressivePlacements);
  const templateIndex = engine.progressiveOffer[0]!;
  const site = legalSites(replayed.board, replayed.catalog, templateIndex)[0]!;
  expect(engine.placeProgressiveBlock(templateIndex, site.rotation, site.blockX, site.blockY)).toBe(true);
}

// Places an offered block past the west or north edge of the board, which moves the grid origin.
function placeOfferPastOrigin(engine: GameEngine): void {
  const replayed = replayProgressiveBoard(progressiveConfigFromMap(engine.runState.map)!, engine.progressivePlacements);
  const sites = engine.progressiveOffer.flatMap((templateIndex) =>
    legalSites(replayed.board, replayed.catalog, templateIndex).map((site) => ({ templateIndex, ...site })),
  );
  const westBlock = Math.min(...replayed.board.blocks.map((block) => block.blockX));
  const northBlock = Math.min(...replayed.board.blocks.map((block) => block.blockY));
  const outer = sites.find((site) => site.blockX < westBlock || site.blockY < northBlock)!;
  expect(engine.placeProgressiveBlock(outer.templateIndex, outer.rotation, outer.blockX, outer.blockY)).toBe(true);
}

function resumedProgressiveEngine(checkpoint: RunCheckpoint): GameEngine {
  const resumed = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), new CheckpointHost(), 0);
  resumed.loadMap(progressiveMapIndex);
  expect(resumed.restoreCheckpoint(JSON.parse(JSON.stringify(checkpoint)))).toBe(true);
  return resumed;
}

describe("run checkpoints", () => {
  it("captures on a wave clear and restores towers, base, gold, and wave onto a fresh engine", () => {
    const host = new CheckpointHost();
    const engine = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), host, 0);
    engine.loadMap(0);
    engine.runState.gold = 1000;
    const tiles = firstBuildableTiles(engine, 2);
    buildAt(engine, "basic", tiles[0]!.x, tiles[0]!.y, 1);
    buildAt(engine, "sniper", tiles[1]!.x, tiles[1]!.y, 10);
    const sniper = engine.towerManager!.towerAt(tiles[1]!.x, tiles[1]!.y)!;
    applyCommand(engine, { commandId: 20, type: "action:selectTower", towerId: String(sniper.id) });
    applyCommand(engine, { commandId: 21, type: "action:upgradeSelected" });
    applyCommand(engine, { commandId: 22, type: "action:selectTower", towerId: baseSelectionId });
    applyCommand(engine, { commandId: 23, type: "action:upgradeSelected" });
    if (engine.runState.state === GameState.PAUSED) engine.togglePause();
    for (let elapsed = 0; elapsed < 200 && !host.checkpoints.some(Boolean); elapsed += stepSeconds) {
      engine.update(stepSeconds);
    }
    const checkpoint = host.checkpoints.find(Boolean)!;
    expect(checkpoint).toBeTruthy();
    expect(checkpoint.towers).toHaveLength(2);

    const resumed = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), new CheckpointHost(), 0);
    resumed.loadMap(0);
    expect(resumed.restoreCheckpoint(JSON.parse(JSON.stringify(checkpoint)))).toBe(true);
    expect(resumed.runState.currentWave).toBe(checkpoint.wave);
    expect(resumed.runState.gold).toBe(checkpoint.gold);
    expect(resumed.baseDefense!.level).toBe(2);
    const restoredSniper = resumed.towerManager!.towerAt(tiles[1]!.x, tiles[1]!.y)!;
    expect(restoredSniper.type).toBe("sniper");
    expect(restoredSniper.level).toBe(2);
    expect(restoredSniper.totalInvested).toBe(sniper.totalInvested);
    expect(resumed.nextWavePreview?.wave ?? resumed.waveManager!.upcomingWave()?.wave).toBe(checkpoint.wave + 1);
  });

  it("refunds levels the current unlocks no longer allow", () => {
    const host = new CheckpointHost();
    const engine = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), host, 0);
    engine.loadMap(0);
    engine.runState.gold = 5000;
    const [tile] = firstBuildableTiles(engine, 1);
    buildAt(engine, "basic", tile!.x, tile!.y, 1);
    const tower = engine.towerManager!.towerAt(tile!.x, tile!.y)!;
    applyCommand(engine, { commandId: 5, type: "action:selectTower", towerId: String(tower.id) });
    for (let commandId = 6; commandId < 9; commandId++)
      applyCommand(engine, { commandId, type: "action:upgradeSelected" });
    expect(tower.level).toBe(4);
    const checkpoint = engine.captureCheckpoint()!;

    const resumed = new GameEngine(createDefaultPersistState(), createTestThemeBundle(), new CheckpointHost(), 0);
    resumed.loadMap(0);
    resumed.restoreCheckpoint(checkpoint);
    const restored = resumed.towerManager!.towerAt(tile!.x, tile!.y)!;
    expect(restored.level).toBe(2);
    const refunded = tower.levelCosts[2]! + tower.levelCosts[3]!;
    expect(resumed.runState.gold).toBe(checkpoint.gold + refunded);
  });

  it.each([
    ["a catalog map", 0, false],
    ["a progressive map", 38, false],
    ["a progressive map grown past its first origin", 38, true],
  ])("keeps a tower built where a claimed cache stood on %s", (_label, mapIndex, growBoard) => {
    const host = new CheckpointHost();
    const engine = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), host, 0);
    engine.loadMap(mapIndex);
    engine.runState.gold = 1000;
    const cache = engine.mapCaches[0]!;
    const cacheWorld = engine.grid!.tileToWorld(cache.tileX, cache.tileY);
    applyCommand(engine, { commandId: 1, type: "input:click", worldX: cacheWorld.x, worldY: cacheWorld.y });
    applyCommand(engine, { commandId: 2, type: "action:unlockCache" });
    applyCommand(engine, { commandId: 3, type: "action:pickBonus", index: 0 });
    expect(engine.mapCaches.some((site) => site.id === cache.id)).toBe(false);
    buildAt(engine, "basic", cache.tileX, cache.tileY, 4);
    const tower = engine.towerManager!.towerAt(cache.tileX, cache.tileY)!;
    expect(tower.type).toBe("basic");
    engine.runState.state = GameState.PLAYING;
    if (growBoard) {
      const { worldOriginX, worldOriginY } = engine.grid!;
      startWaves(engine, 3);
      clearWave(engine);
      placeOfferPastOrigin(engine);
      expect(engine.grid!.worldOriginX + engine.grid!.worldOriginY).toBeLessThan(worldOriginX + worldOriginY);
      engine.togglePause();
    }
    startWaves(engine, 4);
    clearWave(engine);
    const checkpoint = host.checkpoints[host.checkpoints.length - 1]!;

    const resumed = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), new CheckpointHost(), 0);
    resumed.loadMap(mapIndex);
    expect(resumed.restoreCheckpoint(JSON.parse(JSON.stringify(checkpoint)))).toBe(true);
    expect(resumed.towerManager!.towerAt(tower.tileX, tower.tileY)?.type).toBe("basic");
    expect(resumed.runState.gold).toBe(checkpoint.gold);
    const savedCaches = checkpoint.sites.mapCaches;
    expect(savedCaches.every((site) => !resumed.grid!.canBuild(site.tileX, site.tileY))).toBe(true);
  });

  it("reopens a progressive hold with the same offer when saved on the hold wave's clear", () => {
    const host = new CheckpointHost();
    const engine = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), host, 0);
    engine.loadMap(progressiveMapIndex);
    engine.runState.state = GameState.PLAYING;
    startWaves(engine, 3);
    clearWave(engine);
    expect(engine.progressivePlacementHold).toBe(true);
    const checkpoint = host.checkpoints[host.checkpoints.length - 1]!;
    expect(checkpoint.progressive?.stamps).toEqual([]);

    const resumed = resumedProgressiveEngine(checkpoint);
    expect(resumed.progressivePlacementHold).toBe(true);
    expect(resumed.progressiveResumeMode).toBe("countdown");
    expect(resumed.progressiveOffer).toEqual(engine.progressiveOffer);
  });

  it("rebuilds a grown progressive board and keeps towers and the offer stream on it", () => {
    const host = new CheckpointHost();
    const engine = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), host, 0);
    engine.loadMap(progressiveMapIndex);
    engine.runState.state = GameState.PLAYING;
    startWaves(engine, 3);
    clearWave(engine);
    placeFirstOffer(engine);
    engine.togglePause();
    engine.runState.gold = 1000;
    const [tile] = firstBuildableTiles(engine, 1);
    buildAt(engine, "basic", tile!.x, tile!.y, 1);
    startWaves(engine, 4);
    clearWave(engine);
    const checkpoint = host.checkpoints[host.checkpoints.length - 1]!;
    expect(checkpoint.wave).toBe(4);
    expect(checkpoint.progressive!.stamps.length).toBeGreaterThan(0);

    const resumed = resumedProgressiveEngine(checkpoint);
    expect(resumed.progressivePlacementHold).toBe(false);
    expect(resumed.progressivePlacements).toEqual(engine.progressivePlacements);
    expect(resumed.grid!.width).toBe(engine.grid!.width);
    expect(resumed.grid!.height).toBe(engine.grid!.height);
    expect(resumed.layoutGeneration).toBeGreaterThan(0);
    expect(resumed.towerManager!.towerAt(tile!.x, tile!.y)?.type).toBe("basic");

    for (const run of [engine, resumed]) {
      run.runState.gold = 100_000;
      run.debug("setWave", 6);
    }
    expect(resumed.progressiveOffer).toEqual(engine.progressiveOffer);
    expect(resumed.rerollProgressiveOffer()).toBe(engine.rerollProgressiveOffer());
    expect(resumed.progressiveOffer).toEqual(engine.progressiveOffer);
  });

  describe("the run seed", () => {
    const drawRolls = (engine: GameEngine) => Array.from({ length: 5 }, () => engine.simRng());

    function startedRun(mapIndex: number, runSeed?: number): GameEngine {
      const engine = new GameEngine(persistWithUnlocks(), createTestThemeBundle(), new CheckpointHost(), 0);
      if (runSeed !== undefined) engine.runSeed = runSeed;
      engine.loadMap(mapIndex);
      return engine;
    }

    function firstOffer(engine: GameEngine): number[] {
      engine.debug("setWave", 3);
      expect(engine.progressiveOffer.length).toBeGreaterThan(0);
      return engine.progressiveOffer;
    }

    it("varies combat rolls and block offers between runs of a map, but not its waves", () => {
      const seeds = [11, 12, 13, 14, 15, 16];
      const rolls = seeds.map((runSeed) => drawRolls(startedRun(0, runSeed)).join());
      expect(new Set(rolls).size).toBe(seeds.length);
      const offers = seeds.map((runSeed) => firstOffer(startedRun(progressiveMapIndex, runSeed)).join());
      expect(new Set(offers).size).toBeGreaterThan(1);
      const waves = seeds.map((runSeed) => JSON.stringify(startedRun(0, runSeed).waveManager!.generateWave(40)));
      expect(new Set(waves).size).toBe(1);

      expect(drawRolls(startedRun(0, 11)).join()).toBe(rolls[0]);
      expect(firstOffer(startedRun(progressiveMapIndex, 11)).join()).toBe(offers[0]);
    });

    it.each([
      ["a catalog map", 0],
      ["a progressive map", progressiveMapIndex],
    ])("comes back with the checkpoint on %s, whatever seed the new engine was given", (_label, mapIndex) => {
      const engine = startedRun(mapIndex, 4_000_000_000);
      engine.runState.state = GameState.PLAYING;
      startWaves(engine, 3);
      clearWave(engine);
      const { checkpoints } = engine.host as CheckpointHost;
      const checkpoint = checkpoints[checkpoints.length - 1]!;
      const stored = RunCheckpointSchema.parse(JSON.parse(JSON.stringify(checkpoint)));

      const resumed = startedRun(mapIndex, 7);
      expect(resumed.restoreCheckpoint(stored)).toBe(true);
      expect(resumed.captureCheckpoint()!.runSeed).toBe(4_000_000_000);
      expect(drawRolls(resumed)).toEqual(drawRolls(startedRun(mapIndex, 4_000_000_000)));
      expect(resumed.progressiveOffer).toEqual(engine.progressiveOffer);
    });

    it("is the former fixed one for a checkpoint without it", () => {
      const { runSeed: _runSeed, ...older } = startedRun(0, 11).captureCheckpoint()!;
      const resumed = startedRun(0, 7);
      expect(resumed.restoreCheckpoint(RunCheckpointSchema.parse(older))).toBe(true);
      const formerRolls = mulberry32(forkRunSeed(resumed.runState.map!.seed, 1));
      expect(drawRolls(resumed)).toEqual(Array.from({ length: 5 }, formerRolls));
    });
  });
});
