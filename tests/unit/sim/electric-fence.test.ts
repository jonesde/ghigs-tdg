/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { firingRange } from "../../helpers/firing-range.js";

const silent = { playSound() {} };

describe("Electric Fence", () => {
  // At normal speed and at 8x, for enemies of different ages.
  it.each([1, 8].map(stepSecondsForTimeScale))("stuns for its full time with every zap, at a step of %f s", (step) => {
    for (const ageSteps of [0, 7, 40, 333, 1201]) {
      const range = firingRange("sturdyWall", 5, []);
      const { fenceStun } = range.tower.stats;
      const enemy = range.placeAt(20, 0);
      const { x, y } = enemy;
      for (let count = 0; count < ageSteps; count++) enemy.computeIntent(step, null);
      const secondsPerZap: number[] = [];
      const applyStun = enemy.applyStun.bind(enemy);
      vi.spyOn(enemy, "applyStun").mockImplementation((duration) => {
        applyStun(duration);
        secondsPerZap.push(enemy.stunTimer);
      });
      for (let elapsed = 0; elapsed < 20; elapsed += step) {
        Object.assign(enemy, { x, y });
        range.tower.update(step, range.enemyManager, range.projectileManager, silent);
        enemy.computeIntent(step, null);
      }
      expect(secondsPerZap.length).toBeGreaterThan(15);
      for (const seconds of secondsPerZap) expect(seconds).toBeCloseTo(fenceStun, 6);
    }
  });
});
