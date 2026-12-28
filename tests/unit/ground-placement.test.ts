import { describe, expect, it } from "vitest";
import { groundLayerStyle, needsRepaintAtOnce, viewScale } from "@/render/svg/groundPlacement.js";
import type { ViewRect } from "@/render/svg/viewBoxTween.js";

const mapRect: ViewRect = { originX: -180, originY: 36, width: 900, height: 720 };

// Where the styled layer shows a world point, read back from the CSS alone.
function layerPixel(style: Record<string, string>, worldX: number, worldY: number): { x: number; y: number } {
  const [left, top, stretch] = style.transform!.match(/-?[\d.]+(?:e-?\d+)?/g)!.map(Number) as [number, number, number];
  const boxWidth = Number.parseFloat(style.width!);
  const boxHeight = Number.parseFloat(style.height!);
  return {
    x: left + ((worldX - mapRect.originX) / mapRect.width) * boxWidth * stretch,
    y: top + ((worldY - mapRect.originY) / mapRect.height) * boxHeight * stretch,
  };
}

// Where an SVG with this view box and `xMidYMid meet` shows it.
function viewBoxPixel(viewRect: ViewRect, width: number, height: number, worldX: number, worldY: number) {
  const scale = Math.min(width / viewRect.width, height / viewRect.height);
  return {
    x: width / 2 + (worldX - viewRect.originX - viewRect.width / 2) * scale,
    y: height / 2 + (worldY - viewRect.originY - viewRect.height / 2) * scale,
  };
}

describe("groundLayerStyle", () => {
  it.each([
    ["the fitted board", { originX: -300, originY: 36, width: 1140, height: 720 }, 1600, 1000],
    ["a close view", { originX: 120.5, originY: 200.25, width: 230.4, height: 144 }, 1600, 1000],
    ["a frame with another aspect than the viewport", { originX: 0, originY: 0, width: 400, height: 400 }, 1500, 700],
  ])("puts every world point of %s where the view box puts it", (_name, viewRect, width, height) => {
    for (const paintedScale of [0.7, 1, viewScale(viewRect, width, height)]) {
      const style = groundLayerStyle(mapRect, viewRect, width, height, paintedScale);
      for (const [worldX, worldY] of [
        [-180, 36],
        [720, 756],
        [150, 240],
      ] as const) {
        const expected = viewBoxPixel(viewRect, width, height, worldX, worldY);
        const actual = layerPixel(style, worldX, worldY);
        expect(actual.x).toBeCloseTo(expected.x, 6);
        expect(actual.y).toBeCloseTo(expected.y, 6);
      }
    }
  });

  it("keeps the painted box while the camera pans and zooms, so nothing is painted again", () => {
    const boxOf = (viewRect: ViewRect) => {
      const { width, height } = groundLayerStyle(mapRect, viewRect, 1600, 1000, 2);
      return { width, height };
    };
    const box = boxOf({ originX: 0, originY: 100, width: 800, height: 500 });
    expect(box).toEqual({ width: "1800px", height: "1440px" });
    expect(boxOf({ originX: 55.5, originY: 160, width: 800, height: 500 })).toEqual(box);
    expect(boxOf({ originX: 0, originY: 100, width: 640, height: 400 })).toEqual(box);
  });

  it("hides the ground until the viewport and the map are known", () => {
    const viewRect = { originX: 0, originY: 0, width: 100, height: 100 };
    expect(groundLayerStyle(null, viewRect, 800, 600, 1)).toEqual({ visibility: "hidden" });
    expect(groundLayerStyle(mapRect, null, 800, 600, 1)).toEqual({ visibility: "hidden" });
    expect(groundLayerStyle(mapRect, viewRect, 0, 0, 1)).toEqual({ visibility: "hidden" });
  });
});

describe("needsRepaintAtOnce", () => {
  it("paints the first frame and large zoom steps at once, and lets small ones rest first", () => {
    expect(needsRepaintAtOnce(1.3, 0)).toBe(true);
    expect(needsRepaintAtOnce(2, 2)).toBe(false);
    expect(needsRepaintAtOnce(2.4, 2)).toBe(false);
    expect(needsRepaintAtOnce(4, 2)).toBe(true);
    expect(needsRepaintAtOnce(1, 2)).toBe(true);
  });
});
