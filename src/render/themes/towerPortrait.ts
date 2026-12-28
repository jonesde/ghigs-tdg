import type { TowerVisualMeta } from "./index.js";

// The turret's share of the 36-unit tile, the same scale the placed tower is drawn at.
const turretDrawSize = 32.4;
const turretArtSize = 32;
const tileCenter = 18;
// Every new tower stands at this angle until it sees a target, so the picture in the build
// bar and the build preview match the tower the player gets.
const restingAngleDegrees = -45;

function innerSvgMarkup(svgText: string): string {
  const openTag = svgText.match(/^\s*<svg[^>]*>/)?.[0];
  if (!openTag) return svgText;
  return svgText.slice(openTag.length).replace(/<\/svg>\s*$/, "");
}

// Inner SVG for a 0 0 36 36 box: the mount with the turret's rest frame on it. Empty when the
// theme has no art for the tower. The color attribute gives art drawn with currentColor the
// tower's color wherever the picture is shown.
export function towerPortraitContent(visual: TowerVisualMeta): string {
  const mount = visual.mount ? innerSvgMarkup(visual.mount) : "";
  const restFrame = visual.animation?.referenceImages[0];
  const turret = restFrame
    ? `<g transform="translate(${tileCenter} ${tileCenter}) rotate(${restingAngleDegrees}) ` +
      `scale(${turretDrawSize / turretArtSize})">${innerSvgMarkup(restFrame.svg)}</g>`
    : "";
  if (!mount && !turret) return "";
  return `<g color="${visual.color}">${mount}${turret}</g>`;
}
