/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { createTestPersistState, createTestThemeBundle, MockHostBindings } from "../../helpers/mock-stores";

const stepSeconds = stepSecondsForTimeScale(8);
const { victoryWave, preEmptiveWaveTimer } = getGameContent().economy;

function startVictoryWave(): GameEngine {
  const engine = new GameEngine(createTestPersistState(), createTestThemeBundle(), new MockHostBindings(), 0);
  engine.loadMap(0);
  engine.runState.state = GameState.PLAYING;
  engine.waveManager!.currentWave = victoryWave - 1;
  engine.waveManager!.startNextWave();
  return engine;
}

describe("victory wave", () => {
  it("emits every boss past the wave timer before the run is won, and reports its end once", () => {
    const engine = startVictoryWave();
    const waveManager = engine.waveManager!;
    for (const entry of waveManager.queue) entry.delay *= 2;
    const bossCount = waveManager.bossesThisWave;
    expect(bossCount).toBeGreaterThan(0);
    const waveCleared = vi.spyOn(engine, "onWaveCleared");
    const waveExpired = vi.spyOn(engine, "onWaveExpired");
    let elapsed = 0;
    for (; elapsed < preEmptiveWaveTimer * 3 && engine.runState.state === GameState.PLAYING; elapsed += stepSeconds) {
      engine.update(stepSeconds);
      engine.enemyManager!.clear();
    }
    expect(engine.runState.state).toBe(GameState.VICTORY);
    expect(elapsed).toBeGreaterThan(preEmptiveWaveTimer);
    expect(engine.runState.bossesSpawned).toBe(bossCount);
    expect(waveManager.queue).toHaveLength(0);
    expect(waveCleared.mock.calls.length + waveExpired.mock.calls.length).toBe(1);
  });

  it("reports a full clear once when the last enemy falls before the wave timer", () => {
    const engine = startVictoryWave();
    const waveManager = engine.waveManager!;
    waveManager.queue.length = 0;
    const waveCleared = vi.spyOn(engine, "onWaveCleared");
    const waveExpired = vi.spyOn(engine, "onWaveExpired");
    engine.update(stepSeconds);
    engine.update(stepSeconds);
    expect(engine.runState.state).toBe(GameState.VICTORY);
    expect(waveCleared).toHaveBeenCalledTimes(1);
    expect(waveExpired).not.toHaveBeenCalled();
  });
});
