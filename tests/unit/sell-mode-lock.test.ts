import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Router } from "vue-router";
import { resumeCheckpointRun } from "@/composables/resumeRun.js";
import { getGameContent } from "@/content/gameContent.js";
import { applyCommand } from "@/sim/applyCommand.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { SnapshotStore } from "@/sim/SnapshotStore.js";
import { type SellOptionMode, sellOptionModes, tryRefundGeneral, tryUnlockGeneral } from "@/sim/towers/SkillTree.js";
import { buildCost } from "@/sim/towers/towerEconomy.js";
import { MainThreadHostBindings } from "@/sim-adapters/MainThreadHostBindings.js";
import type { SoundManager } from "@/sound/SoundManager.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { loadRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { useUiStore } from "@/stores/ui.js";
import { createTestThemeBundle, mockDefaultTheme } from "../helpers/mock-stores";
import { firstTile } from "../helpers/simFixtures";

const router = { push: async () => undefined } as unknown as Router;
const { sellOptionGemCost, buildCostEscalation } = getGameContent().economy;
const { goldPerTower } = buildCostEscalation;

function startEngine(): GameEngine {
  const host = new MainThreadHostBindings({ play: () => {} } as unknown as SoundManager);
  const savedState = JSON.parse(JSON.stringify(usePersistStore().$state));
  const checkpoint = useGameStore().takePendingCheckpoint();
  const engine = new GameEngine(savedState, createTestThemeBundle(), host, 0);
  engine.loadMap(0);
  if (checkpoint) expect(engine.restoreCheckpoint(checkpoint)).toBe(true);
  engine.runState.state = GameState.PLAYING;
  engine.runState.gold = 1000;
  return engine;
}

function buildBasic(engine: GameEngine): number {
  const grid = engine.grid!;
  const tile = firstTile(grid, (tileX, tileY) => grid.isTerrain(tileX, tileY) && grid.canBuild(tileX, tileY))!;
  const world = grid.tileToWorld(tile.x, tile.y);
  const goldBefore = engine.runState.gold;
  applyCommand(engine, { commandId: 1, type: "action:selectBuildType", towerType: "basic" });
  applyCommand(engine, { commandId: 2, type: "input:click", worldX: world.x, worldY: world.y });
  applyCommand(engine, { commandId: 3, type: "action:cancelBuildMode" });
  return goldBefore - engine.runState.gold;
}

function saveAtNextClear(engine: GameEngine): void {
  engine.waveManager!.startNextWave();
  engine.waveManager!.queue.length = 0;
  engine.enemyManager!.clear();
  engine.update(1 / 60);
}

async function continueSavedRun(): Promise<GameEngine> {
  expect(await resumeCheckpointRun(loadRunCheckpoint()!, router)).toBe("started");
  return startEngine();
}

function buyInRun(engine: GameEngine, mode: SellOptionMode): void {
  const persistStore = usePersistStore();
  tryUnlockGeneral(persistStore.$state, "sellOption", sellOptionModes.indexOf(mode));
  const { unlocked, generalAddons, baseUnlocks } = JSON.parse(JSON.stringify(persistStore.$state));
  applyCommand(engine, { commandId: 9, type: "action:syncPersist", unlocked, generalAddons, baseUnlocks, gemDelta: 0 });
}

// The gold every way of getting money back out of the first tower pays.
async function goldFromCashingOut(engine: GameEngine): Promise<number> {
  const goldBefore = engine.runState.gold;
  const tower = engine.towerManager!.towers[0]!;
  applyCommand(engine, { commandId: 4, type: "action:selectTower", towerId: tower.id });
  applyCommand(engine, { commandId: 5, type: "action:cancelSelected" });
  applyCommand(engine, { commandId: 6, type: "action:downgradeSelected" });
  applyCommand(engine, { commandId: 7, type: "action:sellSelected" });
  useUiStore().executeConfirm();
  await vi.waitFor(() => expect(useUiStore().confirmDialog).toBeNull());
  await Promise.resolve();
  try {
    applyCommand(engine, { commandId: 8, type: "action:executeSell", towerId: tower.id });
  } catch {
    // Refused without a confirmed request, which counts as no gold.
  }
  return engine.runState.gold - goldBefore;
}

async function runSavedAtDiscountThenRefunded(): Promise<GameEngine> {
  const persistStore = usePersistStore();
  persistStore.gems = 5 * sellOptionGemCost;
  tryUnlockGeneral(persistStore.$state, "sellOption", sellOptionModes.indexOf("discount"));
  const engine = startEngine();
  expect(buildBasic(engine)).toBe(buildCost("basic", "discount", 0));
  const tower = engine.towerManager!.towers[0]!;
  tower.doUpgrade(engine.persistState, 30);
  saveAtNextClear(engine);
  expect(tryRefundGeneral(persistStore.$state, "sellOption", sellOptionModes.indexOf("discount")).ok).toBe(true);
  return continueSavedRun();
}

describe("the sell mode of a run saved, refunded on the menu, and continued", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
    const themeStore = useMapThemeStore();
    themeStore.defaultTheme = mockDefaultTheme;
    themeStore.activeTheme = { ...mockDefaultTheme, id: "default" };
  });

  it("pays nothing for the towers of a discount run, and builds cost the full price", async () => {
    const engine = await runSavedAtDiscountThenRefunded();
    expect(engine.persistState.generalAddons.sellActive).toBeNull();
    const snapshot = buildSnapshot(engine, 0);
    expect(snapshot.meta.runSellMode).toBe("discount");
    expect(await goldFromCashingOut(engine)).toBe(0);
    expect(engine.towerManager!.towers).toHaveLength(1);
    expect(buildBasic(engine)).toBe(buildCost("basic", null, goldPerTower));
  });

  it("does not become a full refund run by buying the other mode, on the menu or in the run", async () => {
    let engine = await runSavedAtDiscountThenRefunded();
    buyInRun(engine, "refund");
    expect(engine.persistState.generalAddons.sellActive).toBe("discount");
    expect(await goldFromCashingOut(engine)).toBe(0);

    const persistStore = usePersistStore();
    persistStore.generalAddons.sellActive = "refund";
    engine = await continueSavedRun();
    expect(persistStore.generalAddons.sellActive).toBe("discount");
    expect(engine.persistState.generalAddons.sellActive).toBe("discount");
    expect(await goldFromCashingOut(engine)).toBe(0);
  });

  it("can buy its own mode again, and keeps it through another save while refunded", async () => {
    let engine = await runSavedAtDiscountThenRefunded();
    saveAtNextClear(engine);
    expect(loadRunCheckpoint()).toMatchObject({ wave: 2, sellMode: "discount" });
    engine = await continueSavedRun();
    expect(await goldFromCashingOut(engine)).toBe(0);
    buyInRun(engine, "discount");
    expect(engine.persistState.generalAddons.sellActive).toBe("discount");
    expect(buildBasic(engine)).toBe(buildCost("basic", "discount", goldPerTower));
  });

  it("tells the interface the mode before the first snapshot, and with every one", async () => {
    const engine = await runSavedAtDiscountThenRefunded();
    const gameStore = useGameStore();
    expect(gameStore.runSellMode).toBe("discount");
    gameStore.runSellMode = null;
    new SnapshotStore(gameStore as never).apply(buildSnapshot(engine, 0));
    expect(gameStore.runSellMode).toBe("discount");
  });

  it("leaves a run saved without a mode free to buy either", async () => {
    saveAtNextClear(startEngine());
    expect(loadRunCheckpoint()).not.toHaveProperty("sellMode");
    usePersistStore().gems = sellOptionGemCost;
    const engine = await continueSavedRun();
    expect(useGameStore().runSellMode).toBeNull();
    buyInRun(engine, "refund");
    expect(engine.persistState.generalAddons.sellActive).toBe("refund");
  });
});
