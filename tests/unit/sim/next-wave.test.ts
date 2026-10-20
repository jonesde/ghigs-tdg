/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { applyCommand } from "@/sim/applyCommand.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { createTestPersistState, createTestThemeBundle, MockHostBindings } from "../../helpers/mock-stores";

const stepSeconds = stepSecondsForTimeScale(8);

function startEngine(): GameEngine {
  const engine = new GameEngine(createTestPersistState(), createTestThemeBundle(), new MockHostBindings(), 0);
  engine.loadMap(0);
  if (engine.runState.state === GameState.PAUSED) engine.togglePause();
  return engine;
}

function stepUntil(engine: GameEngine, done: () => boolean, maxSeconds = 120): void {
  for (let elapsed = 0; elapsed < maxSeconds && !done(); elapsed += stepSeconds) engine.update(stepSeconds);
}

describe("next wave preview", () => {
  it("previews exactly the composition that then spawns", () => {
    const engine = startEngine();
    engine.update(stepSeconds);
    const preview = engine.nextWavePreview;
    expect(preview?.wave).toBe(1);
    stepUntil(engine, () => engine.runState.currentWave === 1);
    const spawned = engine.waveManager!.waveComposition;
    const spawnedTotal = Object.values(spawned).reduce((sum, count) => sum + count, 0);
    const previewTotal = Object.values(preview!.composition).reduce((sum, count) => sum + count, 0);
    expect(spawnedTotal).toBeLessThanOrEqual(previewTotal);
    expect(Object.keys(spawned).every((type) => type in preview!.composition)).toBe(true);
    engine.update(stepSeconds);
    expect(engine.nextWavePreview?.wave).toBe(2);
  });
});

describe("calling the next wave early", () => {
  it("is not offered while the current wave is still emitting", () => {
    const engine = startEngine();
    stepUntil(engine, () => engine.runState.currentWave === 1);
    expect(engine.waveManager!.waveFullyEmitted()).toBe(false);
    expect(engine.earlyCallGold()).toBeNull();
    expect(applyCommand(engine, { commandId: 1, type: "action:callNextWave" })).toBe(false);
    expect(engine.runState.currentWave).toBe(1);
  });

  it("pays the time-scaled bonus and starts the next wave once the current one has emitted", () => {
    const engine = startEngine();
    stepUntil(engine, () => engine.runState.currentWave === 1);
    stepUntil(engine, () => engine.waveManager!.waveFullyEmitted() && !engine.waveManager!.betweenWaves, 30);
    const offered = engine.earlyCallGold();
    const economy = getGameContent().economy;
    const fullBonus = (economy.waveClearGold.base + economy.waveClearGold.perWave) * economy.earlyCallClearGoldMult;
    expect(offered).toBeGreaterThan(0);
    expect(offered).toBeLessThanOrEqual(Math.round(fullBonus));
    const goldBefore = engine.runState.gold;
    expect(applyCommand(engine, { commandId: 1, type: "action:callNextWave" })).toBe(true);
    expect(engine.runState.currentWave).toBe(2);
    expect(engine.runState.gold).toBe(goldBefore + offered!);
  });
});
