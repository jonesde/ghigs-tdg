/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { runBalance } from "../../balance/balanceRunner";
import { createGreedyBot } from "../../balance/greedyBot";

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
  // Two whole games; the default per-test timeout is too tight on a loaded machine.
  it("replays the same seed and command stream to identical wave metrics", () => {
    const first = greedyRun();
    const second = greedyRun();
    expect(first.waves.length).toBeGreaterThan(5);
    expect(second.waves).toEqual(first.waves);
    expect(second.finalWave).toBe(first.finalWave);
  }, 30_000);
});
