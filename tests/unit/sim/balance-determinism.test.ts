/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { createGreedyBot } from "../../balance/greedyBot";
import { runBalance } from "../../balance/harness";

function greedyRun() {
  const bot = createGreedyBot({
    name: "determinism",
    towerTypes: ["basic", "sniper", "ice"],
    variants: { basic: "B", sniper: "A", ice: "B" },
    allowBase: true,
  });
  return runBalance({ bot, mapIndex: 0, profile: "mid", maxWave: 12 });
}

describe("headless balance run determinism", () => {
  it("replays the same seed and command stream to identical wave metrics", () => {
    const first = greedyRun();
    const second = greedyRun();
    expect(first.waves.length).toBeGreaterThan(5);
    expect(second.waves).toEqual(first.waves);
    expect(second.finalWave).toBe(first.finalWave);
  });
});
