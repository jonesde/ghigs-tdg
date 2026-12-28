import { describe, expect, it } from "vitest";
import { fireClipFrameIndex } from "@/render/fireClip.js";

describe("fireClipFrameIndex", () => {
  it("plays discharge, settle, rest for equal shares of the clip, then stays at rest", () => {
    const frames = [0, 0.09, 0.11, 0.19, 0.21, 0.29, 0.31, 5].map((elapsed) => fireClipFrameIndex(elapsed, 0.3, 3));
    expect(frames).toEqual([1, 1, 2, 2, 0, 0, 0, 0]);
  });

  it("rests when a turret has one frame, none, or a clip without length", () => {
    expect(fireClipFrameIndex(0, 0.3, 1)).toBe(0);
    expect(fireClipFrameIndex(0, 0.3, 0)).toBe(0);
    expect(fireClipFrameIndex(0, 0, 3)).toBe(0);
  });
});
