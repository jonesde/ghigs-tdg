/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { isNewSnapshotRendered, maximumAnimDtSeconds, snapshotAnimDt } from "@/render/svg/snapshotAnimDt.js";
import type { SimulationSnapshot } from "@/sim/SimulationSnapshot.js";
import { decideSnapshotPost } from "@/sim/snapshotGate.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";

function snap(
  frameId: number,
  lastScaledDt: number,
  workerGeneration?: number,
  simSeconds?: number,
): SimulationSnapshot {
  return { frameId, meta: { lastScaledDt, workerGeneration, simSeconds } } as unknown as SimulationSnapshot;
}

describe("snapshotAnimDt", () => {
  it("returns 0 when the same (frameId, workerGeneration) snapshot renders again", () => {
    expect(snapshotAnimDt(snap(42, fixedDeltaSeconds, 1, 5), 42, 1, 5)).toBe(0);
  });

  it("covers every tick since the last rendered snapshot, not only the newest one", () => {
    expect(snapshotAnimDt(snap(43, fixedDeltaSeconds, 1, 5 + 4 * fixedDeltaSeconds), 42, 1, 5)).toBeCloseTo(
      4 * fixedDeltaSeconds,
      10,
    );
  });

  it("falls back to lastScaledDt for a new generation whose counters restarted", () => {
    expect(snapshotAnimDt(snap(1, fixedDeltaSeconds, 2, 9), 1, 1, 5)).toBe(fixedDeltaSeconds);
  });

  it("falls back to lastScaledDt for a new run in the same generation, whose clock restarted at 0", () => {
    expect(snapshotAnimDt(snap(1, fixedDeltaSeconds, 1, fixedDeltaSeconds), 900, 1, 300)).toBe(fixedDeltaSeconds);
  });

  it("falls back to lastScaledDt on the first rendered frame", () => {
    expect(snapshotAnimDt(snap(1, fixedDeltaSeconds, 1, 40), null, null, null)).toBe(fixedDeltaSeconds);
  });

  it("returns 0 for a snapshot a command forced out while paused", () => {
    expect(snapshotAnimDt(snap(43, 0, 1, 5), 42, 1, 5)).toBe(0);
    expect(snapshotAnimDt(snap(1, 0, 1, 5), null, null, null)).toBe(0);
  });

  it("bounds the step after a hidden tab", () => {
    expect(snapshotAnimDt(snap(43, fixedDeltaSeconds, 1, 605), 42, 1, 5)).toBe(maximumAnimDtSeconds);
  });

  it("treats an unstamped workerGeneration as null for both sides", () => {
    expect(snapshotAnimDt(snap(7, fixedDeltaSeconds), 7, null, 5)).toBe(0);
    expect(snapshotAnimDt(snap(6, fixedDeltaSeconds, undefined, 5.5), 7, null, 5)).toBeCloseTo(0.5, 10);
  });

  it.each([60, 40, 30, 20])("keeps the animation clock on simulated time at %i Hz rendering", (renderHz) => {
    const gate = { posted: false, awaitingAck: false };
    let latest: SimulationSnapshot | null = null;
    let lastFrameId: number | null = null;
    let lastSimSeconds: number | null = null;
    let animationSeconds = 0;
    let simSeconds = 0;
    let nextFrameAt = 0.004;
    for (let tick = 1; tick <= 600; tick++) {
      simSeconds = tick * fixedDeltaSeconds;
      const decision = decideSnapshotPost({
        hasPostedSnapshot: gate.posted,
        awaitingAck: gate.awaitingAck,
        lastScaledDt: fixedDeltaSeconds,
        stateMutatedThisTick: false,
        placementHoldActive: false,
        placementHoldPosted: false,
      });
      if (decision.post) {
        gate.posted = true;
        gate.awaitingAck = decision.awaitingAck;
        latest = snap(tick, fixedDeltaSeconds, 1, simSeconds);
      }
      while (nextFrameAt < simSeconds + fixedDeltaSeconds) {
        if (latest) {
          animationSeconds += snapshotAnimDt(latest, lastFrameId, lastFrameId === null ? null : 1, lastSimSeconds);
          lastFrameId = latest.frameId;
          lastSimSeconds = latest.meta.simSeconds ?? null;
          gate.awaitingAck = false;
        }
        nextFrameAt += 1 / renderHz;
      }
    }
    // The first snapshot is posted on tick 1, and the last tick may still wait for an ack.
    expect(Math.abs(animationSeconds - simSeconds)).toBeLessThan(2 / renderHz + fixedDeltaSeconds);
  });
});

describe("isNewSnapshotRendered", () => {
  it("is false when the same (frameId, workerGeneration) snapshot renders again", () => {
    expect(isNewSnapshotRendered(snap(42, fixedDeltaSeconds, 1), 42, 1)).toBe(false);
  });

  it("is true for a new frameId in the same generation", () => {
    expect(isNewSnapshotRendered(snap(43, fixedDeltaSeconds, 1), 42, 1)).toBe(true);
  });

  it("is true for a new generation whose frameId counter restarted", () => {
    expect(isNewSnapshotRendered(snap(1, fixedDeltaSeconds, 2), 1, 1)).toBe(true);
  });

  it("is true on the first rendered frame (no prior snapshot rendered)", () => {
    expect(isNewSnapshotRendered(snap(1, fixedDeltaSeconds, 1), null, null)).toBe(true);
  });

  it("treats an unstamped workerGeneration as null for both sides", () => {
    expect(isNewSnapshotRendered(snap(7, fixedDeltaSeconds), 7, null)).toBe(false);
    expect(isNewSnapshotRendered(snap(6, fixedDeltaSeconds), 7, null)).toBe(true);
  });

  it("is true for a paused-command post (dt 0) so its effects still spawn", () => {
    expect(isNewSnapshotRendered(snap(43, 0, 1), 42, 1)).toBe(true);
  });
});
