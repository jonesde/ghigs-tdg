import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { MainThreadHostBindings } from "@/sim-adapters/MainThreadHostBindings.js";
import type { SoundManager } from "@/sound/SoundManager.js";
import { useGameStore } from "@/stores/game.js";
import { storageKey, usePersistStore } from "@/stores/persist.js";
import { checkpointStorageKey, loadRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { createTestThemeBundle } from "../helpers/mock-stores";

const firstMilestoneWave = getGameContent().economy.milestoneWaves[0]!;
const lastClearedWave = firstMilestoneWave - 1;

// The engine writes straight through the main-thread host, so gems and checkpoint land
// in the same storage a page reload would read.
function startEngine(mapIndex = 0, resumed: RunCheckpoint | null = null): GameEngine {
  useGameStore().pendingCheckpoint = resumed;
  const savedState = JSON.parse(JSON.stringify(usePersistStore().$state));
  const host = new MainThreadHostBindings({ play: () => {} } as unknown as SoundManager);
  const engine = new GameEngine(savedState, createTestThemeBundle(), host, mapIndex);
  engine.loadMap(mapIndex);
  engine.runState.state = GameState.PLAYING;
  return engine;
}

function resumeAfterReload(checkpoint?: RunCheckpoint): GameEngine {
  setActivePinia(createPinia());
  usePersistStore().load();
  return resumeInSameTab(checkpoint);
}

// The stores keep what they hold, as they do from Save and Quit to Continue.
function resumeInSameTab(checkpoint = loadRunCheckpoint()!): GameEngine {
  const engine = startEngine(checkpoint.mapIndex, checkpoint);
  expect(engine.restoreCheckpoint(checkpoint)).toBe(true);
  engine.runState.state = GameState.PLAYING;
  return engine;
}

function clearWave(engine: GameEngine, wave: number): void {
  while (engine.waveManager!.currentWave < wave) engine.waveManager!.startNextWave();
  engine.waveManager!.queue.length = 0;
  engine.enemyManager!.clear();
  engine.update(1 / 60);
}

// Until the returned function runs, storage refuses writes to the key, as a full one would.
function refuseWrites(refusedKey: string): () => void {
  const storage = localStorage;
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => storage.getItem(key),
    removeItem: (key: string) => storage.removeItem(key),
    setItem: (key: string, text: string) => {
      if (key === refusedKey) throw new DOMException("full", "QuotaExceededError");
      storage.setItem(key, text);
    },
  });
  return () => vi.unstubAllGlobals();
}

// A boss kill and a milestone reached by timer expiry: both pay at once, neither saves a checkpoint.
function earnMilestoneWaveRewards(engine: GameEngine): void {
  engine.waveManager!.startNextWave();
  engine.onBossKilled();
  engine.onWaveExpired(firstMilestoneWave);
  engine.flushPersist();
}

describe("gem rewards of a run resumed after a reload", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
  });

  it("pays the boss and milestone after the checkpoint once, however often the page reloads", () => {
    let engine = startEngine();
    clearWave(engine, lastClearedWave);
    earnMilestoneWaveRewards(engine);
    const bankedGems = usePersistStore().gems;
    const breakdown = structuredClone(engine.runState.gemBreakdown);
    const runGems = engine.runState.runGemsEarned;
    expect(bankedGems).toBeGreaterThan(0);

    for (let reload = 0; reload < 3; reload++) {
      engine = resumeAfterReload();
      expect(engine.runState.currentWave).toBe(lastClearedWave);
      earnMilestoneWaveRewards(engine);
      expect(usePersistStore().gems).toBe(bankedGems);
    }
    // Replaying the first claim still shows the first-time bonus the player was paid.
    expect(engine.runState.gemBreakdown).toEqual(breakdown);
    expect(engine.runState.runGemsEarned).toBe(runGems);

    engine.onBossKilled();
    engine.flushPersist();
    expect(engine.runState.runGemsEarned).toBeGreaterThan(runGems);
    expect(usePersistStore().gems - bankedGems).toBe(engine.runState.runGemsEarned - runGems);
  });

  it("counts replayed gems across a second checkpoint", () => {
    let engine = startEngine();
    clearWave(engine, 2);
    for (let kills = 0; kills < 3; kills++) engine.onBossKilled();
    engine.flushPersist();
    const bankedGems = usePersistStore().gems;

    engine = resumeAfterReload();
    engine.onBossKilled();
    clearWave(engine, 3);
    engine = resumeAfterReload();
    engine.onBossKilled();
    engine.onBossKilled();
    engine.flushPersist();
    expect(engine.runState.runGemsEarned).toBe(bankedGems);
    expect(usePersistStore().gems).toBe(bankedGems);
  });

  it("pays in full from a checkpoint saved before the banked rewards were recorded", () => {
    const engine = startEngine();
    clearWave(engine, lastClearedWave);
    const { banked: _banked, ...olderCheckpoint } = loadRunCheckpoint()!;
    earnMilestoneWaveRewards(engine);
    const bankedGems = usePersistStore().gems;

    const resumed = resumeAfterReload(olderCheckpoint as RunCheckpoint);
    earnMilestoneWaveRewards(resumed);
    expect(usePersistStore().gems - bankedGems).toBe(resumed.runState.runGemsEarned);
  });
});

describe("the refund for the cheaper third add-on", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
  });

  // What the previous version left in storage: a save at version 7, and maybe a run to continue.
  function storeVersion7Save(gems: number): void {
    const store = usePersistStore();
    store.unlocked.basic!.addons = [true, true, true];
    store.gems = gems;
    localStorage.setItem(storageKey, JSON.stringify({ ...store.$state, saveVersion: 7 }));
  }

  function reloadStore() {
    setActivePinia(createPinia());
    const store = usePersistStore();
    store.load();
    return store;
  }

  it("is paid once over reloads before and after the first save", () => {
    storeVersion7Save(30);
    expect(reloadStore().gems).toBe(430);
    const store = reloadStore();
    expect(store.gems).toBe(430);
    store.save();
    expect(reloadStore().gems).toBe(430);
    reloadStore().save();
    expect(reloadStore().gems).toBe(430);
  });

  it("is paid once when a run saved before the update is continued", () => {
    const beforeUpdate = startEngine();
    clearWave(beforeUpdate, lastClearedWave);
    storeVersion7Save(30);

    for (let reload = 0; reload < 3; reload++) {
      const engine = resumeAfterReload();
      earnMilestoneWaveRewards(engine);
      expect(usePersistStore().gems).toBe(430 + engine.runState.runGemsEarned);
    }
  });

  it("is paid once when the save needed a repair, and not again from the repaired save", () => {
    vi.spyOn(console, "warn").mockImplementation(() => {});
    storeVersion7Save(30);
    const damaged = { ...JSON.parse(localStorage.getItem(storageKey)!), soundEnabled: "loud" };
    localStorage.setItem(storageKey, JSON.stringify(damaged));
    const repaired = reloadStore();
    expect(repaired.gems).toBe(430);
    repaired.save();
    expect(reloadStore().gems).toBe(430);

    // A version that cannot be read may be the current one, so nothing is paid.
    const saved = JSON.parse(localStorage.getItem(storageKey)!);
    localStorage.setItem(storageKey, JSON.stringify({ ...saved, saveVersion: null }));
    expect(reloadStore().gems).toBe(430);
    vi.restoreAllMocks();
  });
});

describe("rewards when storage is full or the tab is hidden", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
  });
  afterEach(() => vi.unstubAllGlobals());

  it("saves the gems a checkpoint counts as paid before the checkpoint", () => {
    const engine = startEngine();
    engine.onBossKilled();
    clearWave(engine, firstMilestoneWave);
    // No flush by the worker: that one waits for the page to draw, which a hidden tab does not.
    const checkpoint = loadRunCheckpoint()!;
    expect(checkpoint.milestoneRewardsClaimed[firstMilestoneWave]).toBe(true);
    setActivePinia(createPinia());
    usePersistStore().load();
    expect(usePersistStore().gems).toBe(checkpoint.runGemsEarned);
  });

  it("pays bosses again on resume when storage refused the save that held them", () => {
    let engine = startEngine();
    clearWave(engine, 2);
    const acceptWrites = refuseWrites(storageKey);
    for (let kills = 0; kills < 3; kills++) engine.onBossKilled();
    engine.flushPersist();
    clearWave(engine, 3);
    acceptWrites();

    engine = resumeAfterReload();
    expect(engine.runState.currentWave).toBe(2);
    expect(usePersistStore().gems).toBe(0);
    for (let kills = 0; kills < 3; kills++) engine.onBossKilled();
    engine.flushPersist();
    expect(usePersistStore().gems).toBe(engine.runState.runGemsEarned);
  });

  describe("and the run is left and continued", () => {
    const bossKills = 3;

    function killBosses(engine: GameEngine): void {
      for (let kills = 0; kills < bossKills; kills++) engine.onBossKilled();
      engine.flushPersist();
    }

    function expectPaidOnce(engine: GameEngine): void {
      expect(engine.runState.runGemsEarned).toBeGreaterThan(0);
      expect(usePersistStore().gems).toBe(engine.runState.runGemsEarned);
    }

    function refusedRun(): () => void {
      const engine = startEngine();
      clearWave(engine, 2);
      const acceptWrites = refuseWrites(storageKey);
      killBosses(engine);
      return acceptWrites;
    }

    it("pays once in the same tab when the save on leaving succeeds", () => {
      const acceptWrites = refusedRun();
      acceptWrites();
      for (let round = 0; round < 3; round++) {
        expect(usePersistStore().save()).toBe(true);
        const engine = resumeInSameTab();
        killBosses(engine);
        expectPaidOnce(engine);
      }
      const reloaded = resumeAfterReload();
      killBosses(reloaded);
      expectPaidOnce(reloaded);
    });

    it("pays once in the same tab while storage still refuses, and after it accepts again", () => {
      const acceptWrites = refusedRun();
      expect(usePersistStore().save()).toBe(false);
      let engine = resumeInSameTab();
      killBosses(engine);
      expectPaidOnce(engine);
      acceptWrites();
      killBosses(engine);
      expectPaidOnce(engine);
      engine = resumeAfterReload();
      for (let round = 0; round < 2; round++) killBosses(engine);
      expectPaidOnce(engine);
    });

    it("pays again after a reload only what storage never got", () => {
      const acceptWrites = refusedRun();
      acceptWrites();
      let engine = resumeAfterReload();
      expect(usePersistStore().gems).toBe(0);
      killBosses(engine);
      expectPaidOnce(engine);

      // Any later save holds the gems, here the one of the sound button.
      const refuseAgain = refuseWrites(storageKey);
      killBosses(engine);
      refuseAgain();
      usePersistStore().toggleSoundEnabled();
      engine = resumeAfterReload();
      for (let round = 0; round < 2; round++) killBosses(engine);
      expectPaidOnce(engine);
    });

    it("notes them on the older run when a new run's save is the first to succeed", () => {
      const acceptWrites = refusedRun();
      const newRun = startEngine(1);
      acceptWrites();
      newRun.endGame(false);
      newRun.flushPersist();
      const gemsBefore = usePersistStore().gems;
      const engine = resumeAfterReload();
      expect(engine.runState.mapIndex).toBe(0);
      killBosses(engine);
      expect(usePersistStore().gems).toBe(gemsBefore);
    });
  });

  it("stores the next checkpoint once a save goes through again", () => {
    const engine = startEngine();
    const acceptWrites = refuseWrites(storageKey);
    clearWave(engine, 1);
    expect(loadRunCheckpoint()).toBeNull();
    acceptWrites();
    clearWave(engine, 2);
    expect(loadRunCheckpoint()?.wave).toBe(2);
  });
});

describe("the wave a run can be resumed at", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
  });
  afterEach(() => vi.unstubAllGlobals());

  it("follows the stored checkpoint of this run, not the wave being played", () => {
    let engine = startEngine();
    expect(useGameStore().resumeWave).toBeNull();
    clearWave(engine, 2);
    expect(useGameStore().resumeWave).toBe(3);
    engine.waveManager!.startNextWave();
    engine.onWaveExpired(3);
    expect(useGameStore().resumeWave).toBe(3);

    const acceptWrites = refuseWrites(checkpointStorageKey);
    clearWave(engine, 4);
    acceptWrites();
    expect(useGameStore().resumeWave).toBe(3);

    engine = resumeAfterReload();
    expect(useGameStore().resumeWave).toBe(3);
    engine.endGame(false);
    expect(useGameStore().resumeWave).toBeNull();
  });

  it("is not that of another run", () => {
    clearWave(startEngine(), 2);
    startEngine(1);
    expect(useGameStore().resumeWave).toBeNull();
  });
});

describe("the stored checkpoint of an older run", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
    const olderRun = startEngine();
    clearWave(olderRun, 2);
  });

  it("survives a new run that is quit before its first clear", () => {
    const olderCheckpoint = loadRunCheckpoint();
    const newRun = startEngine(1);
    newRun.onBossKilled();
    newRun.flushPersist();
    newRun.endGame(false);
    newRun.flushPersist();
    expect(loadRunCheckpoint()).toEqual(olderCheckpoint);
    expect(olderCheckpoint?.mapIndex).toBe(0);
  });

  it("is neither changed nor dropped by a new run whose own checkpoint storage refused", () => {
    const olderCheckpoint = loadRunCheckpoint();
    const newRun = startEngine(1);
    const acceptWrites = refuseWrites(checkpointStorageKey);
    clearWave(newRun, 1);
    acceptWrites();
    newRun.onBossKilled();
    newRun.flushPersist();
    expect(loadRunCheckpoint()).toEqual(olderCheckpoint);
    newRun.endGame(false);
    expect(loadRunCheckpoint()).toEqual(olderCheckpoint);
  });

  it("is dropped when a new run that cleared a wave ends", () => {
    const newRun = startEngine(1);
    clearWave(newRun, 1);
    expect(loadRunCheckpoint()?.mapIndex).toBe(1);
    newRun.endGame(false);
    expect(loadRunCheckpoint()).toBeNull();
  });

  it("is dropped when the resumed run ends", () => {
    const resumed = resumeAfterReload();
    resumed.endGame(false);
    resumed.flushPersist();
    expect(loadRunCheckpoint()).toBeNull();
  });

  it("is dropped when it could not be restored and that run ends", () => {
    const checkpoint = loadRunCheckpoint()!;
    const engine = startEngine(0, checkpoint);
    engine.grid = null;
    expect(engine.restoreCheckpoint(checkpoint)).toBe(false);
    engine.endGame(false);
    expect(loadRunCheckpoint()).toBeNull();
  });
});
