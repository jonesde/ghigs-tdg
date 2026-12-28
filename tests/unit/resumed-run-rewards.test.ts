import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { MainThreadHostBindings } from "@/sim-adapters/MainThreadHostBindings.js";
import type { SoundManager } from "@/sound/SoundManager.js";
import { usePersistStore } from "@/stores/persist.js";
import { loadRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { createTestThemeBundle } from "../helpers/mock-stores";

const firstMilestoneWave = getGameContent().economy.milestoneWaves[0]!;
const lastClearedWave = firstMilestoneWave - 1;

// The engine writes straight through the main-thread host, so gems and checkpoint land
// in the same storage a page reload would read.
function startEngine(mapIndex = 0): GameEngine {
  const savedState = JSON.parse(JSON.stringify(usePersistStore().$state));
  const host = new MainThreadHostBindings({ play: () => {} } as unknown as SoundManager);
  const engine = new GameEngine(savedState, createTestThemeBundle(), host, mapIndex);
  engine.loadMap(mapIndex);
  engine.runState.state = GameState.PLAYING;
  return engine;
}

function resumeAfterReload(checkpoint = loadRunCheckpoint()!): GameEngine {
  setActivePinia(createPinia());
  usePersistStore().load();
  const engine = startEngine();
  expect(engine.restoreCheckpoint(checkpoint)).toBe(true);
  engine.runState.state = GameState.PLAYING;
  return engine;
}

function flushPersist(engine: GameEngine): void {
  const { gems, themeProgress, activeWaves, runHistory } = structuredClone(engine.persistState);
  engine.host.schedulePersistSave({
    gems,
    themeProgress,
    activeWaves,
    runHistory,
    bankedRewards: engine.storedCheckpointRewards(),
  });
}

function clearWave(engine: GameEngine, wave: number): void {
  while (engine.waveManager!.currentWave < wave) engine.waveManager!.startNextWave();
  engine.waveManager!.queue.length = 0;
  engine.enemyManager!.clear();
  engine.update(1 / 60);
  flushPersist(engine);
}

// A boss kill and a milestone reached by timer expiry: both pay at once, neither saves a checkpoint.
function earnMilestoneWaveRewards(engine: GameEngine): void {
  engine.waveManager!.startNextWave();
  engine.onBossKilled();
  engine.onWaveExpired(firstMilestoneWave);
  flushPersist(engine);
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
    flushPersist(engine);
    expect(engine.runState.runGemsEarned).toBeGreaterThan(runGems);
    expect(usePersistStore().gems - bankedGems).toBe(engine.runState.runGemsEarned - runGems);
  });

  it("counts replayed gems across a second checkpoint", () => {
    let engine = startEngine();
    clearWave(engine, 2);
    for (let kills = 0; kills < 3; kills++) engine.onBossKilled();
    flushPersist(engine);
    const bankedGems = usePersistStore().gems;

    engine = resumeAfterReload();
    engine.onBossKilled();
    clearWave(engine, 3);
    engine = resumeAfterReload();
    engine.onBossKilled();
    engine.onBossKilled();
    flushPersist(engine);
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
    flushPersist(newRun);
    newRun.endGame(false);
    flushPersist(newRun);
    expect(loadRunCheckpoint()).toEqual(olderCheckpoint);
    expect(olderCheckpoint?.mapIndex).toBe(0);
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
    flushPersist(resumed);
    expect(loadRunCheckpoint()).toBeNull();
  });

  it("is dropped when it could not be restored and that run ends", () => {
    const checkpoint = loadRunCheckpoint()!;
    const engine = startEngine();
    engine.grid = null;
    expect(engine.restoreCheckpoint(checkpoint)).toBe(false);
    engine.endGame(false);
    expect(loadRunCheckpoint()).toBeNull();
  });
});
