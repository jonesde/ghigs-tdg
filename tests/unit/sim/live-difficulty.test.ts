/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { applyCommand } from "@/sim/applyCommand.js";
import { computeEnemyWaveStats } from "@/sim/enemies/enemyWaveStats.js";
import type { GameEngine } from "@/sim/GameEngine.js";
import { gemMultiplierForRegionLevel } from "@/sim/grid/ProgressiveMap.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { freshEngine } from "../../helpers/simFixtures";

const { economy, enemies } = getGameContent();
const spawnedLevel = 3;
const spawnedWave = 7;

function engineAt(tick: number): GameEngine {
  const engine = freshEngine(0);
  engine.setDifficulty(tick);
  return engine;
}

function moveSlider(engine: GameEngine, tick: number): void {
  expect(applyCommand(engine, { commandId: 1, type: "action:setDifficulty", tick })).toBe(true);
}

function spawnMinion(engine: GameEngine) {
  return engine.enemyManager!.spawn("minion", spawnedLevel, 0, spawnedWave)!;
}

function minionStatsAt(tick: number) {
  const { maxHp, attackDamage, baseAttackDamage } = computeEnemyWaveStats(
    enemies.types.minion!,
    spawnedLevel,
    spawnedWave,
    tick,
    1,
  );
  return { maxHp, attackDamage, baseAttackDamage };
}

function gemMultAt(tick: number): number {
  return 1 + economy.difficultyMultGemBase * economy.difficultyMultTick * tick;
}

function bossGems(engine: GameEngine): number {
  const before = engine.runState.runGemsEarned;
  engine.onBossKilled();
  return engine.runState.runGemsEarned - before;
}

function bossGemsAt(engine: GameEngine, tick: number): number {
  const { regionId, level } = engine.runState.map!;
  return Math.ceil(Math.ceil(gemMultAt(tick)) * gemMultiplierForRegionLevel(regionId, level));
}

describe("changing the difficulty during a run", () => {
  it("gives the new health, damage, and leak damage only to enemies that spawn afterwards", () => {
    const engine = engineAt(0);
    const spawnedBefore = spawnMinion(engine);
    moveSlider(engine, 8);
    const spawnedAfter = spawnMinion(engine);
    expect(spawnedBefore).toMatchObject(minionStatsAt(0));
    expect(spawnedAfter).toMatchObject(minionStatsAt(8));
    expect(spawnedAfter.baseAttackDamage).toBeCloseTo(3 * spawnedBefore.baseAttackDamage);
    moveSlider(engine, 0);
    expect(spawnMinion(engine)).toMatchObject(minionStatsAt(0));
  });

  it("pays gems at the lowest difficulty an enemy spawned at, whatever the slider says later", () => {
    const engine = engineAt(12);
    expect(bossGemsAt(engine, 12)).toBeGreaterThan(bossGemsAt(engine, 0));
    spawnMinion(engine);
    expect(bossGems(engine)).toBe(bossGemsAt(engine, 12));
    moveSlider(engine, 0);
    spawnMinion(engine);
    moveSlider(engine, 12);
    spawnMinion(engine);
    expect(bossGems(engine)).toBe(bossGemsAt(engine, 0));

    engine.onWaveCleared(economy.milestoneWaves[0]!);
    const { milestones, waveCompletion } = engine.runState.gemBreakdown;
    expect(milestones.afterDiff).toBe(milestones.base);
    engine.waveManager!.currentWave = 30;
    engine.endGame(false);
    expect(waveCompletion.base).toBeGreaterThan(0);
    expect(waveCompletion.afterDiff).toBe(waveCompletion.base);
  });

  it("does not count a difficulty no enemy spawned at, but never pays above the current one", () => {
    const engine = engineAt(0);
    moveSlider(engine, 12);
    spawnMinion(engine);
    expect(bossGems(engine)).toBe(bossGemsAt(engine, 12));
    moveSlider(engine, 0);
    expect(bossGems(engine)).toBe(bossGemsAt(engine, 0));
    moveSlider(engine, 12);
    expect(bossGems(engine)).toBe(bossGemsAt(engine, 12));
    expect(buildSnapshot(engine, 0).meta.lowestDifficultyTick).toBe(12);
  });

  it("keeps the lowest difficulty in the checkpoint, and reads an older checkpoint as played at one", () => {
    const engine = engineAt(4);
    spawnMinion(engine);
    moveSlider(engine, 12);
    spawnMinion(engine);
    engine.enemyManager!.clear();
    const checkpoint = JSON.parse(JSON.stringify(engine.captureCheckpoint())) as RunCheckpoint;
    expect(checkpoint).toMatchObject({ difficultyTick: 12, lowestDifficultyTick: 4 });

    const resumed = engineAt(12);
    expect(resumed.restoreCheckpoint(checkpoint)).toBe(true);
    expect(bossGems(resumed)).toBe(bossGemsAt(resumed, 4));

    const { lowestDifficultyTick: _lowest, ...olderCheckpoint } = { ...checkpoint, difficultyTick: 0 };
    const resumedOlder = engineAt(0);
    expect(resumedOlder.restoreCheckpoint(olderCheckpoint)).toBe(true);
    moveSlider(resumedOlder, 12);
    expect(bossGems(resumedOlder)).toBe(bossGemsAt(resumedOlder, 0));
  });
});
