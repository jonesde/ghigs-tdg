import type { SimulationSnapshot } from "@/sim/SimulationSnapshot.js";

// A hidden tab stops acking, so the first snapshot after it can be minutes ahead.
// One second outlasts every flash, bolt, and pop, and is above the longest step a
// slow main thread produces at 8x.
export const maximumAnimDtSeconds = 1;

// The ack backpressure gate can hold one posted snapshot across multiple rAF
// frames; main-thread animation must advance once per snapshot, not once per
// rendered frame, or it outruns the simulation. The same signal gates effect
// spawns: addLightningEffect re-adds with a fresh seed per call, so a held
// snapshot must not re-spawn its bolts on repeated renders.
export function isNewSnapshotRendered(
  snapshot: SimulationSnapshot,
  lastRenderedFrameId: number | null,
  lastRenderedWorkerGeneration: number | null,
): boolean {
  return (
    snapshot.frameId !== lastRenderedFrameId ||
    (snapshot.meta.workerGeneration ?? null) !== lastRenderedWorkerGeneration
  );
}

// Simulated time since the previously rendered snapshot. The ack gate skips posts
// while the main thread is busy, so one snapshot can cover several worker ticks and
// lastScaledDt (one tick) is only the fallback for the first frame of a run. A new
// run restarts simSeconds at 0 with the same generation, hence the backwards check.
export function snapshotAnimDt(
  snapshot: SimulationSnapshot,
  lastRenderedFrameId: number | null,
  lastRenderedWorkerGeneration: number | null,
  lastRenderedSimSeconds: number | null,
): number {
  if (!isNewSnapshotRendered(snapshot, lastRenderedFrameId, lastRenderedWorkerGeneration)) return 0;
  const { simSeconds, lastScaledDt } = snapshot.meta;
  const sameRun = (snapshot.meta.workerGeneration ?? null) === lastRenderedWorkerGeneration;
  if (!sameRun || simSeconds === undefined || lastRenderedSimSeconds === null || simSeconds < lastRenderedSimSeconds) {
    return lastScaledDt;
  }
  return Math.min(maximumAnimDtSeconds, simSeconds - lastRenderedSimSeconds);
}
