// A catalog map as the game draws it: the ground string, the props where the game puts them, and
// what stands where. theme_art/scene.py bundles this file, so it always runs the renderer modules of
// the working tree. It reads { regionId, maps, ground, columns, rows } and writes JSON.
import { readFileSync } from "node:fs";
import { JSDOM } from "jsdom";
import { resolveThemeMaps } from "@/content/themeMaps.ts";
import { GroundDecorationLayer } from "@/render/svg/GroundDecorationLayer.ts";
import { groundDefsMarkup, groundLevelAt, groundMarkup } from "@/render/svg/groundMarkup.ts";
import { SVG_NS, GRID_TILE_SIZE as TILE_SIZE } from "@/render/svg/types.ts";
import { Grid } from "@/sim/grid/Grid.ts";
import { getMap } from "@/sim/grid/Map.ts";

const { regionId, maps, ground, columns, rows } = JSON.parse(readFileSync(0, "utf8"));
const catalog = resolveThemeMaps(maps);

function sectionAroundBase(map) {
  const place = (middle, shown, whole) => Math.min(Math.max(0, middle - Math.floor(shown / 2)), whole - shown);
  const shownColumns = Math.min(columns, map.width);
  const shownRows = Math.min(rows, map.height);
  return {
    left: place(map.base.x, shownColumns, map.width),
    top: place(map.base.y, shownRows, map.height),
    columns: shownColumns,
    rows: shownRows,
  };
}

function rarestSurfaceCount(map) {
  const section = sectionAroundBase(map);
  const counts = [0, 0, 0, 0, 0];
  for (let row = section.top; row < section.top + section.rows; row++) {
    for (let column = section.left; column < section.left + section.columns; column++) {
      counts[groundLevelAt(map, column, row)] += 1;
    }
  }
  return Math.min(...counts);
}

// The level that shows the most of every surface around its base.
const map = Array.from({ length: catalog.mapsPerRegion }, (_, level) =>
  getMap(regionId * catalog.mapsPerRegion + level, catalog),
).reduce((best, candidate) => (rarestSurfaceCount(candidate) > rarestSurfaceCount(best) ? candidate : best));

globalThis.document = new JSDOM().window.document;
const decorationLayer = document.createElementNS(SVG_NS, "g");
const decorations = new GroundDecorationLayer();
decorations.init(decorationLayer, document.createElementNS(SVG_NS, "g"));
decorations.sync({ map, grid: new Grid(map), ground, buildMode: false });
// A prop may stand off the middle of its cell, but its own middle never leaves the cell.
const cellOfProp = (element, start, extent) =>
  Math.floor((Number(element.getAttribute(start)) + Number(element.getAttribute(extent)) / 2) / TILE_SIZE);
const props = [...decorationLayer.children]
  .filter((element) => element.style.display !== "none")
  .map((element) => ({
    column: cellOfProp(element, "x", "width"),
    row: cellOfProp(element, "y", "height"),
    markup: element.outerHTML,
  }));

const cells = map.tiles.map((tiles, row) =>
  tiles.map((tile, column) => ({ type: tile.type, height: groundLevelAt(map, column, row) })),
);
const markup = `<defs>${groundDefsMarkup(ground, regionId)}</defs>${groundMarkup(map, ground)}`;
const section = sectionAroundBase(map);
process.stdout.write(JSON.stringify({ section, cells, spawns: map.spawns, base: map.base, props, markup }));
