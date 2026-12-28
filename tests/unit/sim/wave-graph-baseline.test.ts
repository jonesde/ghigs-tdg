/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import type { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { type WaveGraphDot, waveGraphIntervalSeconds } from "@/sim/SimulationSnapshot.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";
import { baseSelectionId } from "@/sim/towers/BaseDefense.js";
import { buildBasic, freshEngine } from "../../helpers/simFixtures";

function firstDot(engine: GameEngine): WaveGraphDot {
  engine.runState.state = GameState.PLAYING;
  for (let elapsed = 0; elapsed <= waveGraphIntervalSeconds + 1; elapsed += fixedDeltaSeconds) {
    engine.waveManager!.queue.length = 0;
    engine.update(fixedDeltaSeconds);
    const dot = engine.waveGraphTracker!.getDots()[0];
    if (dot) return dot;
  }
  throw new Error("no dot within the first interval");
}

describe("wave graph first dot", () => {
  it("shows the starting health with the Extra Health add-on included", () => {
    const engine = freshEngine();
    engine.persistState.generalAddons.extraHealth = 2;
    engine.loadMap(0);
    const dot = firstDot(engine);
    expect(engine.runState.baseHealth).toBe(engine.runState.maxBaseHealth);
    expect(dot.baseHealth).toBe(engine.runState.maxBaseHealth);
  });

  it("starts a resumed run from the restored health and none of the saved damage", () => {
    const saved = freshEngine();
    const tower = buildBasic(saved);
    tower.totalDamageDealt = 50_000;
    saved.baseDefense!.totalDamageDealt = 7_000;
    saved.runState.gold = 10_000;
    saved.selectTowerById(baseSelectionId);
    saved.upgradeSelected();
    expect(saved.baseDefense!.level).toBe(2);
    saved.runState.baseHealth = saved.runState.maxBaseHealth;
    const checkpoint = saved.captureCheckpoint()!;

    const resumed = freshEngine();
    expect(resumed.restoreCheckpoint(checkpoint)).toBe(true);
    const dot = firstDot(resumed);
    expect(dot.damage).toBe(0);
    expect(dot.baseHealth).toBe(checkpoint.baseHealth);
  });
});
