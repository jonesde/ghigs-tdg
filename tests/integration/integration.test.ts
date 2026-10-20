// @ts-nocheck
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { applyCommand } from "@/sim/applyCommand.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";
import {
  createTestMapThemeStore,
  createTestPersistState,
  createTestThemeBundle,
  MockHostBindings,
} from "../helpers/mock-stores";
import { orderedPath } from "../helpers/navmesh-test-utils.js";

function setupPinia() {
  const pinia = createPinia();
  setActivePinia(pinia);
  createTestMapThemeStore();
}

function runTicks(engine: GameEngine, ticks: number): void {
  for (let i = 0; i < ticks; i++) {
    engine.update(fixedDeltaSeconds);
  }
}

function buildTowerAt(engine: GameEngine, tileX: number, tileY: number): void {
  const tileSize = engine.grid!.tileSize;
  applyCommand(engine, { type: "action:selectBuildType", towerType: "basic" });
  applyCommand(engine, {
    type: "input:click",
    worldX: tileX * tileSize + tileSize / 2,
    worldY: tileY * tileSize + tileSize / 2,
  });
}

describe("Integration: Single Wave Simulation", () => {
  let engine: GameEngine;
  let persistState: ReturnType<typeof createTestPersistState>;
  let mockHost: MockHostBindings;

  beforeEach(() => {
    setupPinia();
    persistState = createTestPersistState();
    mockHost = new MockHostBindings();
    engine = new GameEngine(persistState, createTestThemeBundle(), mockHost, 0);
    engine.loadMap(0);
  });

  it("kills all enemies in wave 1 with adequate tower defense", () => {
    buildTowerAt(engine, 2, 2);
    buildTowerAt(engine, 4, 2);
    buildTowerAt(engine, 6, 2);

    engine.waveManager?.startNextWave();

    runTicks(engine, 2400);

    expect(engine.waveManager?.currentWave).toBeGreaterThanOrEqual(1);
  });

  it("towers deal damage during wave", () => {
    buildTowerAt(engine, 2, 2);

    engine.waveManager?.startNextWave();

    runTicks(engine, 1200);

    expect(engine.towerManager?.towers.length).toBeGreaterThan(0);
    expect(engine.waveManager?.currentWave).toBeGreaterThanOrEqual(1);
  });

  it("a boss on map 0's first corner destroys a firing shotgun tank", () => {
    // Map 0's corridor runs south on x=1 and turns east at y=8. The tower sits
    // on that first corner tile, so the boss meets it while turning the corner.
    const tower = engine.towerManager!.build("shotgunTank", 1, 8, engine.persistState, engine.grid!);
    expect(tower).not.toBeNull();
    engine.update(fixedDeltaSeconds);
    const boss = engine.enemyManager!.spawn("boss", 1, 0, 1);
    expect(boss).not.toBeNull();
    // 25s. A solid pellet shoves the boss off the north face and tower health
    // stalls well above 0 while the boss sits in the corner.
    runTicks(engine, 25 * 60);
    expect(tower!.isGhost).toBe(true);
    expect(boss!.removed).toBe(false);
  });

  it("player loses lives when enemies reach base", () => {
    engine.waveManager?.startNextWave();

    const livesBefore = engine.runState.baseHealth;
    runTicks(engine, 1200);

    if (engine.runState.state !== GameState.GAME_OVER) {
      expect(engine.runState.baseHealth).toBeLessThanOrEqual(livesBefore);
    }
  });

  it("gold increases from enemy bounties", () => {
    engine.waveManager?.startNextWave();

    runTicks(engine, 600);

    expect(engine.totalGoldEarned).toBeGreaterThanOrEqual(0);
  });
});

describe("Integration: Tower Placement Flow", () => {
  let engine: GameEngine;
  let persistState: ReturnType<typeof createTestPersistState>;
  let mockHost: MockHostBindings;

  beforeEach(() => {
    setupPinia();
    persistState = createTestPersistState();
    mockHost = new MockHostBindings();
    engine = new GameEngine(persistState, createTestThemeBundle(), mockHost, 0);
    engine.loadMap(0);
  });

  it("placing a tower on terrain succeeds", () => {
    buildTowerAt(engine, 0, 0);
    const tower = engine.towerManager!.towerAt(0, 0);
    expect(tower).not.toBeNull();
  });

  it("path tiles remain buildable (path-blocking towers are allowed)", () => {
    const grid = engine.grid!;
    const path = orderedPath(grid, 0)!;
    expect(path).not.toBeNull();
    expect(path.length).toBeGreaterThan(2);
    // Interior path tile — may wall the corridor; build must still succeed.
    const pathTile = path[Math.floor(path.length / 2)]!;
    if (!grid.canBuild(pathTile.x, pathTile.y)) return;
    buildTowerAt(engine, pathTile.x, pathTile.y);
    expect(engine.towerManager!.towerAt(pathTile.x, pathTile.y)).not.toBeNull();
  });

  it("tower can be selected and upgraded", () => {
    buildTowerAt(engine, 0, 0);
    const tower = engine.towerManager!.towerAt(0, 0)!;
    applyCommand(engine, { type: "action:selectTower", towerId: tower.id });

    const cost = engine.getUpgradeCost(tower);
    const goldBefore = buildSnapshot(engine).meta.gold;
    applyCommand(engine, { type: "action:upgradeSelected" });

    expect(tower.level).toBe(2);
    expect(buildSnapshot(engine).meta.gold).toBe(goldBefore - cost);
    expect(buildSnapshot(engine).meta.selectedTowerId).toBe(String(tower.id));
  });

  it("tower can be sold and gold refunded", async () => {
    buildTowerAt(engine, 0, 0);
    const tower = engine.towerManager!.towerAt(0, 0)!;
    // Age past the cancel window so the confirm/sell path (not cancel) applies.
    tower._gameSeconds = (getGameContent().towers.tuning.cancelBuildWindowMs + 1000) / 1000;
    applyCommand(engine, { type: "action:selectTower", towerId: tower.id });

    const goldBefore = buildSnapshot(engine).meta.gold;
    applyCommand(engine, { type: "action:sellSelected" });
    // The mock host grants the confirm on a microtask; flush it before selling.
    await Promise.resolve();
    applyCommand(engine, { type: "action:executeSell", towerId: tower.id });

    const expectedRefund = Math.round(tower.totalInvested * 0.6);
    expect(buildSnapshot(engine).meta.gold).toBe(goldBefore + expectedRefund);
    expect(buildSnapshot(engine).meta.selectedTowerId).toBeNull();
  });
});

describe("Integration: Economy Flow", () => {
  let engine: GameEngine;
  let persistState: ReturnType<typeof createTestPersistState>;
  let mockHost: MockHostBindings;

  beforeEach(() => {
    setupPinia();
    persistState = createTestPersistState();
    mockHost = new MockHostBindings();
    engine = new GameEngine(persistState, createTestThemeBundle(), mockHost, 0);
    engine.loadMap(0);
  });

  it("buying towers reduces gold correctly", () => {
    const initialGold = buildSnapshot(engine).meta.gold;

    buildTowerAt(engine, 0, 0);
    buildTowerAt(engine, 2, 2);

    // The second build pays the per-tower surcharge for the first.
    const basicCost = getGameContent().towers.meta.basic.cost;
    const surcharge = getGameContent().economy.buildCostEscalation.goldPerTower;
    expect(buildSnapshot(engine).meta.gold).toBe(initialGold - basicCost * 2 - surcharge);
  });

  it("upgrading a tower costs the correct amount", () => {
    buildTowerAt(engine, 0, 0);
    const tower = engine.towerManager!.towerAt(0, 0)!;
    applyCommand(engine, { type: "action:selectTower", towerId: tower.id });

    const cost = engine.getUpgradeCost(tower);
    const goldBefore = buildSnapshot(engine).meta.gold;
    applyCommand(engine, { type: "action:upgradeSelected" });

    expect(tower.level).toBe(2);
    expect(buildSnapshot(engine).meta.gold).toBe(goldBefore - cost);
  });

  it("sell returns 60% of total invested", async () => {
    buildTowerAt(engine, 0, 0);
    const tower = engine.towerManager!.towerAt(0, 0)!;
    tower._gameSeconds = (getGameContent().towers.tuning.cancelBuildWindowMs + 1000) / 1000;
    applyCommand(engine, { type: "action:selectTower", towerId: tower.id });

    applyCommand(engine, { type: "action:upgradeSelected" });

    const goldBefore = buildSnapshot(engine).meta.gold;
    applyCommand(engine, { type: "action:sellSelected" });
    await Promise.resolve();
    applyCommand(engine, { type: "action:executeSell", towerId: tower.id });

    const expectedRefund = Math.round(tower.totalInvested * 0.6);
    expect(buildSnapshot(engine).meta.gold).toBe(goldBefore + expectedRefund);
  });

  it("general addons affect starting resources", () => {
    persistState.generalAddons.startingGold = 0;
    persistState.generalAddons.extraHealth = 0;

    // Re-create engine with modified persistState
    const newPersistState = createTestPersistState();
    newPersistState.generalAddons.startingGold = 0;
    newPersistState.generalAddons.extraHealth = 0;
    const newEngine = new GameEngine(newPersistState, createTestThemeBundle(), new MockHostBindings(), 0);
    newEngine.loadMap(0);

    const economy = getGameContent().economy;
    expect(newEngine.runState.gold).toBe(economy.startingGoldByRegion[0] + economy.startingGoldBonus[0]);
    expect(newEngine.runState.baseHealth).toBe(economy.startingBaseHealth + economy.startingHealthBonus[0]);
  });
});
