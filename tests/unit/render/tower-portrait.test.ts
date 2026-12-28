import { describe, expect, it } from "vitest";
import type { TowerVisualMeta } from "@/render/themes/index.js";
import { towerPortraitContent } from "@/render/themes/towerPortrait.js";

const look = { name: "Tower", color: "#8fb4ff", icon: "T" };
const mount = '<svg viewBox="0 0 36 36"><defs><linearGradient id="theme-basic-steel"/></defs><rect id="mount"/></svg>';
const fireClip = {
  duration: 0.3,
  referenceImages: [
    { svg: '<svg viewBox="-16 -16 32 32"><circle id="rest"/></svg>' },
    { svg: '<svg viewBox="-16 -16 32 32"><circle id="discharge"/></svg>' },
  ],
};

function drawPortrait(visual: TowerVisualMeta): SVGSVGElement {
  const picture = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  picture.innerHTML = towerPortraitContent(visual);
  return picture;
}

describe("towerPortraitContent", () => {
  it("puts the turret's rest frame on the mount, sized and turned like a new tower", () => {
    const picture = drawPortrait({ ...look, mount, animation: fireClip });
    const drawnIds = Array.from(picture.querySelectorAll("rect, circle"), (shape) => shape.id);
    expect(drawnIds).toEqual(["mount", "rest"]);
    // 32 art units become 32.4 of the tile's 36, around its center.
    expect(picture.querySelector("#rest")!.parentElement!.getAttribute("transform")).toBe(
      "translate(18 18) rotate(-45) scale(1.0125)",
    );
    expect(picture.querySelector("#mount")!.closest("[transform]")).toBeNull();
  });

  it("keeps the gradients and drops the svg wrappers, so it fits into any 36-unit box", () => {
    const content = towerPortraitContent({ ...look, mount, animation: fireClip });
    expect(content).toContain('<linearGradient id="theme-basic-steel"/>');
    expect(content).not.toContain("svg");
  });

  it("draws a tower without a turret as its mount alone, and one without a mount as its turret", () => {
    const wall = drawPortrait({ ...look, mount, animation: null });
    expect(wall.querySelectorAll("rect, circle")).toHaveLength(1);
    expect(wall.querySelector("#mount")).not.toBeNull();
    expect(wall.querySelector("[transform]")).toBeNull();
    const turretOnly = drawPortrait({ ...look, animation: fireClip });
    expect(Array.from(turretOnly.querySelectorAll("rect, circle"), (shape) => shape.id)).toEqual(["rest"]);
  });

  it("gives currentColor art the tower's color", () => {
    const picture = drawPortrait({ ...look, animation: fireClip });
    expect(picture.querySelector("#rest")!.closest("[color]")!.getAttribute("color")).toBe("#8fb4ff");
  });

  it("is empty without any art, so callers can fall back to the icon", () => {
    expect(towerPortraitContent({ ...look, animation: null })).toBe("");
    expect(towerPortraitContent({ ...look, animation: { duration: 0.3, referenceImages: [] } })).toBe("");
  });
});
