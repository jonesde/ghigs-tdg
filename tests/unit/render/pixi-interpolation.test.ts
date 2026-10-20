/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { colorToNumber, mixColor } from "@/render/pixi/glowTextures.js";
import { MotionTrack, SnapshotClock } from "@/render/pixi/interpolation.js";

describe("SnapshotClock", () => {
  it("reports a new frame once and blends across the measured interval", () => {
    const clock = new SnapshotClock();
    expect(clock.observe(1, 0)).toBe(true);
    expect(clock.observe(1, 5)).toBe(false);
    for (let frame = 2; frame <= 20; frame++) clock.observe(frame, (frame - 1) * 20);
    const arrivedAt = 19 * 20;
    expect(clock.blend(arrivedAt)).toBe(0);
    expect(clock.blend(arrivedAt + 10)).toBeGreaterThan(0.4);
    expect(clock.blend(arrivedAt + 10)).toBeLessThan(0.6);
    expect(clock.blend(arrivedAt + 500)).toBe(1);
  });
});

describe("MotionTrack", () => {
  it("eases position from the previous snapshot to the latest one", () => {
    const track = new MotionTrack(0, 0, 0);
    track.push(10, -4, 0);
    expect(track.x(0)).toBe(0);
    expect(track.x(0.5)).toBe(5);
    expect(track.y(1)).toBe(-4);
  });

  it("turns the short way across the ±π seam", () => {
    const track = new MotionTrack(0, 0, Math.PI - 0.1);
    track.push(0, 0, -Math.PI + 0.1);
    expect(Math.abs(track.angle(0.5))).toBeCloseTo(Math.PI, 6);
  });
});

describe("color helpers", () => {
  it("parses hex and rgb colors and mixes channels", () => {
    expect(colorToNumber("#ff8000")).toBe(0xff8000);
    expect(colorToNumber("#f80")).toBe(0xff8800);
    expect(colorToNumber("rgba(16, 32, 48, 0.5)")).toBe(0x102030);
    expect(colorToNumber("not a color", 0x123456)).toBe(0x123456);
    expect(mixColor(0x000000, 0xffffff, 0.5)).toBe(0x808080);
  });
});
