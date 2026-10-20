// Smooth motion between worker snapshots. The worker posts on its own clock, so a
// display frame can see zero, one, or two new snapshots. The renderer draws one
// snapshot interval behind: each entity eases from its previous snapshot position
// to its latest one across the measured interval, so motion never stops and starts.

const minimumIntervalMs = 8;
const maximumIntervalMs = 120;
const intervalSmoothing = 0.2;

export class SnapshotClock {
  private latestFrameId = -1;
  private latestArrivedAtMs = 0;
  private intervalMs = 1000 / 60;

  // Returns true when frameId is a snapshot this clock has not seen yet.
  observe(frameId: number, nowMs: number): boolean {
    if (frameId === this.latestFrameId) return false;
    if (this.latestFrameId >= 0) {
      const measured = Math.min(maximumIntervalMs, Math.max(minimumIntervalMs, nowMs - this.latestArrivedAtMs));
      this.intervalMs += (measured - this.intervalMs) * intervalSmoothing;
    }
    this.latestFrameId = frameId;
    this.latestArrivedAtMs = nowMs;
    return true;
  }

  // 0 right as the latest snapshot lands, 1 one interval later and after.
  blend(nowMs: number): number {
    return Math.min(1, Math.max(0, (nowMs - this.latestArrivedAtMs) / this.intervalMs));
  }

  reset(): void {
    this.latestFrameId = -1;
    this.latestArrivedAtMs = 0;
  }
}

export class MotionTrack {
  previousX = 0;
  previousY = 0;
  previousAngle = 0;
  currentX = 0;
  currentY = 0;
  currentAngle = 0;

  constructor(x: number, y: number, angle: number) {
    this.reset(x, y, angle);
  }

  reset(x: number, y: number, angle: number): void {
    this.previousX = x;
    this.currentX = x;
    this.previousY = y;
    this.currentY = y;
    this.previousAngle = angle;
    this.currentAngle = angle;
  }

  push(x: number, y: number, angle: number): void {
    this.previousX = this.currentX;
    this.previousY = this.currentY;
    this.previousAngle = this.currentAngle;
    this.currentX = x;
    this.currentY = y;
    this.currentAngle = angle;
  }

  x(blend: number): number {
    return this.previousX + (this.currentX - this.previousX) * blend;
  }

  y(blend: number): number {
    return this.previousY + (this.currentY - this.previousY) * blend;
  }

  // Shortest way around the circle, so a heading crossing ±π does not spin.
  angle(blend: number): number {
    let delta = this.currentAngle - this.previousAngle;
    if (delta > Math.PI) delta -= Math.PI * 2;
    else if (delta < -Math.PI) delta += Math.PI * 2;
    return this.previousAngle + delta * blend;
  }
}
