import { describe, expect, it } from "vitest";
import { regionPathData } from "@/render/svg/cellRegionOutline.js";
import {
  fallbackGround,
  type GroundMap,
  groundDefsMarkup,
  groundLevelAt,
  groundLevelRegions,
  groundMarkup,
  groundVertexCorner,
  trackRegions,
} from "@/render/svg/groundMarkup.js";
import { type RegionGroundMeta, TILE_KINDS, type TileKind } from "@/render/themes/index.js";
import { generateRandomMap, getMap } from "@/sim/grid/Map.js";
import {
  boardToGeneratedMap,
  boardWithPlayerStamp,
  legalSites,
  type ProgressiveConfig,
  replayProgressiveBoard,
} from "@/sim/grid/ProgressiveMap.js";
import { corridorWallInsetWorld } from "@/sim/navmesh/navmeshConfig.js";
import { nonzeroFill, type PathPoint, pathPolygons } from "../helpers/path-geometry.js";

const catalogMapCount = 36;
const tileSize = 36;

// One character per cell: 1-4 terrain, "." path, "s" spawn, "b" base, " " void.
function mapOf(rows: string[], overrides: Partial<GroundMap> = {}): GroundMap {
  const tileOf = (cell: string): GroundMap["tiles"][number][number] => {
    if (cell === " ") return { type: "void", height: 0 };
    if (cell === ".") return { type: "path", height: 1 };
    if (cell === "s") return { type: "spawn", height: 1 };
    if (cell === "b") return { type: "base", height: 1 };
    return { type: "terrain", height: Number(cell) };
  };
  return { width: rows[0]!.length, height: rows.length, tiles: rows.map((row) => [...row].map(tileOf)), ...overrides };
}

const ground: RegionGroundMeta = {
  ...fallbackGround,
  surfaces: Object.fromEntries(
    TILE_KINDS.map((surface, index) => [
      surface,
      { fill: `#${index}0${index}0${index}0`, detail: "", decorations: [] },
    ]),
  ) as unknown as RegionGroundMeta["surfaces"],
  void: "#0a0b0c",
};

interface GroundPath {
  layer: string;
  pathData: string;
  attributes: Record<string, string>;
}

function pathsOf(markup: string): GroundPath[] {
  return [...markup.matchAll(/<path data-ground="([^"]*)" d="([^"]*)"([^>]*)\/>/g)].map((match) => ({
    layer: match[1]!,
    pathData: match[2]!,
    attributes: Object.fromEntries([...match[3]!.matchAll(/([\w-]+)="([^"]*)"/g)].map((pair) => [pair[1]!, pair[2]!])),
  }));
}

// How many shadows show at a point: every opaque surface covers what was painted before it.
function visibleShadowCount(markup: string): (point: PathPoint) => number {
  const page = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  page.innerHTML = markup;
  const fillOf = (element: Element) => nonzeroFill(pathPolygons(element.getAttribute("d")!));
  const layers = [...page.querySelectorAll("path[data-ground]")].flatMap((element) => {
    const layer = element.getAttribute("data-ground")!;
    const isSurface = (TILE_KINDS as readonly string[]).includes(layer);
    if (!isSurface && layer !== "shadow") return [];
    const clipId = element
      .closest("[clip-path]")
      ?.getAttribute("clip-path")
      ?.match(/^url\(#(.+)\)$/)?.[1];
    const clip = clipId ? fillOf(page.querySelector(`clipPath[id="${clipId}"] > path`)!) : null;
    return [{ isSurface, fill: fillOf(element), clip }];
  });
  return (point) => {
    let count = 0;
    for (const { isSurface, fill, clip } of layers) {
      if (!fill(point) || (clip && !clip(point))) continue;
      count = isSurface ? 0 : count + 1;
    }
    return count;
  };
}

function layersOf(map: GroundMap, layer: string, groundArt = ground): GroundPath[] {
  return pathsOf(groundMarkup(map, groundArt)).filter((path) => path.layer === layer);
}

// A paint server reference inside the markup, resolved to its element.
function referencedElement(page: Element, paint: string): Element {
  return page.querySelector(`[id="${paint.match(/url\(#([^)]+)\)/)![1]}"]`)!;
}

interface Tone {
  color: string;
  opacity: number;
}

// The tone a stroke has at a point: its own color, or that of the gradient in its pattern tile.
// Between two stops only the share of the way is known, so the tone is null there.
function toneOfStroke(page: Element, stroke: Element): (point: PathPoint) => Tone | null {
  const paint = stroke.getAttribute("stroke")!;
  if (!paint.startsWith("url")) {
    const tone = { color: paint, opacity: Number(stroke.getAttribute("stroke-opacity") ?? 1) };
    return () => tone;
  }
  const pattern = referencedElement(page, paint);
  const gradient = referencedElement(page, pattern.querySelector("path")!.getAttribute("fill")!);
  const numberOf = (element: Element, name: string): number => Number(element.getAttribute(name));
  const [from, to] = [numberOf(gradient, "x1"), numberOf(gradient, "x2")];
  expect([numberOf(gradient, "y1"), numberOf(gradient, "y2")]).toEqual([from, to]);
  const stops = [...gradient.querySelectorAll("stop")].map((stop) => ({
    offset: numberOf(stop, "offset"),
    color: stop.getAttribute("stop-color")!,
    opacity: Number(stop.getAttribute("stop-opacity") ?? 1),
  }));
  const inTile = (position: number, start: number, size: number): number => (((position - start) % size) + size) % size;
  return ({ x, y }) => {
    const tileX = inTile(x, numberOf(pattern, "x"), numberOf(pattern, "width"));
    const tileY = inTile(y, numberOf(pattern, "y"), numberOf(pattern, "height"));
    const share = ((tileX + tileY) / 2 - from) / (to - from);
    const last = stops[stops.length - 1]!;
    // Path data and gradients are rounded to hundredths of a unit.
    if (share <= 0.003) return { color: stops[0]!.color, opacity: stops[0]!.opacity };
    if (share >= 0.997) return { color: last.color, opacity: last.opacity };
    const next = stops.findIndex((stop) => stop.offset > share);
    const [before, after] = [stops[next - 1]!, stops[next]!];
    return before.color === after.color && before.opacity === after.opacity
      ? { color: before.color, opacity: before.opacity }
      : null;
  };
}

function groundPage(map: GroundMap, groundArt = ground): Element {
  const page = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  page.innerHTML = groundMarkup(map, groundArt);
  return page;
}

function regionFill(regions: ReturnType<typeof groundLevelRegions>[number]): (point: PathPoint) => boolean {
  return nonzeroFill(regions.flatMap((region) => pathPolygons(regionPathData(region))));
}

const cellCenter = (cellX: number, cellY: number): PathPoint => ({
  x: (cellX + 0.5) * tileSize,
  y: (cellY + 0.5) * tileSize,
});

describe("surfaces", () => {
  it("paints the levels from the path up, each one opaque in its own fill", () => {
    const paths = pathsOf(groundMarkup(mapOf(["1234", "...."]), ground));
    const surfaces = paths.filter((path) => (TILE_KINDS as readonly string[]).includes(path.layer));
    expect(surfaces.map((path) => path.layer)).toEqual([...TILE_KINDS]);
    expect(surfaces.map((path) => path.attributes.fill)).toEqual(TILE_KINDS.map((kind) => ground.surfaces[kind].fill));
    // A surface covers its own cells and all higher ones, so nothing shines through at an edge.
    const isTerrain2 = nonzeroFill(pathPolygons(surfaces[2]!.pathData));
    expect([0, 1, 2, 3].map((cellX) => isTerrain2(cellCenter(cellX, 0)))).toEqual([false, true, true, true]);
    expect(isTerrain2(cellCenter(1, 1))).toBe(false);
  });

  it("clamps terrain outside the four steps and leaves out levels the board does not have", () => {
    const map = mapOf(["12"]);
    map.tiles[0]![0]!.height = 0;
    map.tiles[0]![1]!.height = 9;
    expect([groundLevelAt(map, 0, 0), groundLevelAt(map, 1, 0)]).toEqual([1, 4]);
    expect(layersOf(mapOf(["11"]), "terrain2")).toEqual([]);
  });

  it("paints detail over its surface and the tone once over the board, with a color if the pattern is missing", () => {
    const surfaces = structuredClone(ground.surfaces);
    surfaces.terrain1.detail = '<svg viewBox="0 0 180 180"><path d="M0 0h9" stroke="#fff"/></svg>';
    const textured = { ...ground, surfaces, tone: '<svg viewBox="0 0 252 252"><circle r="4"/></svg>' };
    const paths = pathsOf(groundMarkup(mapOf(["12.."], { regionId: 2 }), textured));
    const layers = paths.map((path) => path.layer);
    expect(layers.indexOf("terrain1-detail")).toBe(layers.indexOf("terrain1") + 1);
    expect(paths[layers.indexOf("terrain1-detail")]!.attributes.fill).toBe("url(#ground-r2-terrain1) #101010");
    expect(layers.filter((layer) => layer === "tone")).toHaveLength(1);
    expect(paths[layers.indexOf("tone")]!.attributes.fill).toBe("url(#ground-r2-tone) none");
    // After every surface and its banks, so it adds up nowhere.
    expect(layers.indexOf("tone")).toBeGreaterThan(Math.max(layers.lastIndexOf("rim"), layers.lastIndexOf("bank")));

    const defs = groundDefsMarkup(textured, 2);
    expect(defs).toContain('<pattern id="ground-r2-terrain1" patternUnits="userSpaceOnUse" width="180" height="180">');
    expect(defs).toContain('<pattern id="ground-r2-tone" patternUnits="userSpaceOnUse" width="252" height="252">');
    expect(defs).not.toContain("<svg");
    const markup = groundMarkup(mapOf(["12.."], { regionId: 2 }), textured);
    for (const [, id] of markup.matchAll(/url\(#([^)]+)\)/g)) expect(defs + markup).toContain(`id="${id}"`);
  });

  it("paints fill, texture, shadow, bank, and rim of each level in this order, and nothing after them twice", () => {
    const surfaces = structuredClone(ground.surfaces);
    for (const surface of Object.values(surfaces))
      surface.detail = '<svg viewBox="0 0 180 180"><path d="M0 0h9"/></svg>';
    const textured = { ...ground, surfaces, tone: '<svg viewBox="0 0 252 252"><circle r="4"/></svg>' };
    const layers = pathsOf(groundMarkup(mapOf(["......", ".1234.", "......"]), textured)).map((path) => path.layer);
    // A bank, a rim, and the board edge are one path per direction to the light.
    const strokedLayers = ["bank", "rim", "board-edge"];
    const order = layers.filter((layer, index) => !strokedLayers.includes(layer) || layer !== layers[index - 1]);
    expect(order).toEqual([
      ...["path", "track", "path-detail", "shadow", "bank"],
      ...["terrain1", "terrain1-detail", "shadow", "bank", "rim"],
      ...["terrain2", "terrain2-detail", "shadow", "bank", "rim"],
      ...["terrain3", "terrain3-detail", "shadow", "bank", "rim"],
      ...["terrain4", "terrain4-detail", "rim"],
      ...["tone", "board-edge", "void"],
    ]);
  });

  it("emits nothing for empty art and never moves an element", () => {
    const markup = groundMarkup(mapOf(["12.34"]), ground);
    expect(groundDefsMarkup(ground, 0)).toBe("");
    for (const { attributes } of pathsOf(markup)) expect(attributes.fill).not.toContain("url(#");
    expect(markup).not.toContain('d=""');
    // A pattern takes the coordinate system of its element, so a transform would slide it.
    expect(markup).not.toContain("transform");
  });

  it("needs few elements and little text for the largest board", () => {
    const markup = groundMarkup(generateRandomMap(50, 50, "canyon", 0, 6, 7), ground);
    expect(markup.length).toBeLessThan(90_000);
    expect(pathsOf(markup).length).toBeLessThan(100);
  });

  it("draws the same board the same way every time", () => {
    const map = getMap(7);
    expect(groundMarkup(structuredClone(map), ground)).toBe(groundMarkup(map, ground));
  });
});

describe("height steps", () => {
  const strokeWidths = (rows: string[]): number[] =>
    layersOf(mapOf(rows), "bank").map((path) => Number(path.attributes["stroke-width"]));

  it("draws a wider bank and a longer shadow for a higher step", () => {
    // One stroke for the lit side, one for the shaded side, and one for the corners between them.
    expect(strokeWidths(["....", ".11.", "...."])).toEqual([2.4, 2.4, 2.4]);
    expect(strokeWidths(["....", ".33.", "...."])).toEqual([5.6, 5.6, 5.6]);

    const shadowReach = (rows: string[]): number => {
      const [shadow] = layersOf(mapOf(rows), "shadow");
      const points = pathPolygons(shadow!.pathData).flat();
      return Math.max(...points.map((point) => point.x)) - 3 * tileSize;
    };
    const oneStep = shadowReach(["....", ".11.", "...."]);
    expect(oneStep).toBeGreaterThan(0);
    expect(shadowReach(["....", ".33.", "...."])).toBeCloseTo(oneStep * 3, 6);
  });

  it("keeps a one-step bank at least a pixel wide with 25 rows on a 900 pixel high play area", () => {
    const visibleWidth = Math.min(...strokeWidths(["...", ".1.", "..."])) / 2;
    expect((visibleWidth * 900) / (25 * tileSize)).toBeGreaterThanOrEqual(1);
  });

  it("separates a one-step drop between terrains from a two-step drop", () => {
    const widthAt = (rows: string[]): number => Math.max(...strokeWidths(rows));
    expect(widthAt(["12"])).toBeLessThan(widthAt(["24"]));
    expect(widthAt(["24"])).toBeLessThan(widthAt([".4"]));
  });

  it("draws no edge between path, spawn, and base, nor between cells of one height", () => {
    for (const rows of [["s.b."], ["2222"]]) {
      expect(layersOf(mapOf(rows), "bank"), rows[0]).toEqual([]);
      expect(layersOf(mapOf(rows), "rim"), rows[0]).toEqual([]);
      expect(layersOf(mapOf(rows), "shadow"), rows[0]).toEqual([]);
    }
  });

  it("draws an edge between the path and the lowest terrain", () => {
    expect(layersOf(mapOf([".1"]), "bank")).toHaveLength(1);
    expect(layersOf(mapOf([".1"]), "rim")).toHaveLength(1);
  });

  it("lights banks that face north and west and darkens the ones that face south and east", () => {
    const colorTowards = (rows: string[]): string => {
      const strokes = layersOf(mapOf(rows), "bank").map((path) => path.attributes.stroke!);
      expect(strokes, rows.join("/")).toHaveLength(1);
      return strokes[0]!;
    };
    const north = colorTowards([".", "1"]);
    const west = colorTowards([".1"]);
    const south = colorTowards(["1", "."]);
    const east = colorTowards(["1."]);
    expect(north).toBe(west);
    expect(south).toBe(east);
    expect(Number.parseInt(north.slice(1, 3), 16)).toBeGreaterThan(Number.parseInt(south.slice(1, 3), 16));
  });

  it("lets a wide bank follow the curve of its wall where the ground below changes, so it narrows gradually", () => {
    const banks = layersOf(mapOf(["....", ".31.", "...."]), "bank");
    const highBanks = banks.filter((path) => path.attributes["stroke-width"] === "5.6");
    const points = highBanks.flatMap((path) => pathPolygons(path.pathData).flat());
    const onSouthSide = points.filter((point) => point.x > 1.5 * tileSize && point.y > 1.5 * tileSize);
    // The south side of the high cell ends 7 units before the low one, and its bank turns north there.
    expect(Math.max(...onSouthSide.map((point) => point.x))).toBeCloseTo(2 * tileSize, 6);
    expect(Math.min(...onSouthSide.map((point) => point.y))).toBeLessThan(2 * tileSize - 6);
    // The low wall keeps its own bank under that curve.
    const lowBanks = banks.filter((path) => path.attributes["stroke-width"] === "2.4");
    const lowPoints = lowBanks.flatMap((path) => pathPolygons(path.pathData).flat());
    const lowSouthSide = lowPoints.filter((point) => Math.abs(point.y - 2 * tileSize) < 1e-6);
    expect(Math.min(...lowSouthSide.map((point) => point.x))).toBeLessThan(2 * tileSize - 7);
  });

  it("shades a wall the same whatever other heights its terrain borders", () => {
    for (const rows of [
      ["4....", "4....", "....."],
      ["41...", "4....", "....."],
      ["4321.", "4....", "....."],
    ]) {
      const shadowCount = visibleShadowCount(groundMarkup(mapOf(rows), ground));
      expect(shadowCount({ x: tileSize + 2, y: 1.7 * tileSize }), rows.join("/")).toBe(1);
      expect(shadowCount({ x: 3.5 * tileSize, y: 2.5 * tileSize }), rows.join("/")).toBe(0);
    }
  });

  it("lays no shadow where a high cell touches a lower one only at a corner point", () => {
    // The high cell also has a real edge with the lower level, on its west side. The number says
    // how far from the corner the ground is clear of the shadows of its other neighbors.
    for (const [rows, clearFrom] of [
      [["13.", "1.1"], 1],
      [["14 ", "1 1"], 1],
      [["132", "1.1"], 3],
      [["13.", "121"], 3],
      [[".31", ".1."], 5],
      [[".42", ".2."], 7],
    ] as const) {
      const shadowCount = visibleShadowCount(groundMarkup(mapOf([...rows]), ground));
      for (let stepX = clearFrom; stepX < 12; stepX++) {
        for (let stepY = clearFrom; stepY < 12; stepY++) {
          const point = { x: 2 * tileSize + stepX, y: tileSize + stepY };
          expect(shadowCount(point), `${rows.join("/")} at ${stepX}, ${stepY}`).toBe(0);
        }
      }
    }
  });

  it("lets the shadow of a wall reach the edge of the board that the wall runs off", () => {
    const shadowCount = visibleShadowCount(groundMarkup(mapOf(["411", "111"]), ground));
    for (const along of [0.2, 3, 0.5 * tileSize]) {
      expect(shadowCount({ x: tileSize + 7.3, y: along }), `beside the east wall at ${along}`).toBe(1);
      expect(shadowCount({ x: along, y: tileSize + 7.3 }), `below the south wall at ${along}`).toBe(1);
      expect(shadowCount({ x: tileSize + 7.7, y: along })).toBe(0);
    }
  });

  it("keeps the shadow along real edges up to such a corner", () => {
    const beside = visibleShadowCount(groundMarkup(mapOf(["3.", ".1"]), ground));
    expect(beside({ x: tileSize + 5, y: 0.6 * tileSize })).toBe(1);
    expect(beside({ x: 0.6 * tileSize, y: tileSize + 5 })).toBe(1);
    // The one-step wall between the high cell and the corner casts its short shadow to the end.
    const between = visibleShadowCount(groundMarkup(mapOf(["32", "21"]), ground));
    for (const along of [2, 4, 8, 20]) {
      expect(between({ x: tileSize + along, y: tileSize + 2 }), `south of the wall at ${along}`).toBe(1);
      expect(between({ x: tileSize + 2, y: tileSize + along }), `east of the wall at ${along}`).toBe(1);
      expect(between({ x: tileSize + 5, y: tileSize + 5 + along })).toBe(0);
    }
    // Ground that goes on around the high cell keeps the whole shadow, with its corner.
    const around = visibleShadowCount(groundMarkup(mapOf(["31", "11"]), ground));
    expect(around({ x: tileSize + 1, y: tileSize + 1 })).toBe(1);
  });

  it("leaves no shadow at any corner contact on progressive boards, which have many", () => {
    let contacts = 0;
    for (let seed = 1; seed <= 24; seed++) {
      const config: ProgressiveConfig = { regionId: seed % 3, level: 6, entryCount: 4, seed };
      const { board, catalog } = replayProgressiveBoard(config, []);
      const map = boardToGeneratedMap(config, board, catalog);
      const shadowCount = visibleShadowCount(groundMarkup(map, ground));
      for (let cellY = 1; cellY < map.height; cellY++) {
        for (let cellX = 1; cellX < map.width; cellX++) {
          const own = groundLevelAt(map, cellX, cellY);
          const [west, north] = [groundLevelAt(map, cellX - 1, cellY), groundLevelAt(map, cellX, cellY - 1)];
          const diagonal = groundLevelAt(map, cellX - 1, cellY - 1);
          if (own < 0 || west === own || north === own || diagonal <= Math.max(own, west, north)) continue;
          contacts++;
          const reachOf = (level: number): number => Math.max(0, level - own) * 2.5;
          // Inside the rounded corner of the cell, or of the shadow that two higher neighbors cast.
          const rounding = west > own && north > own ? 1.8 : 0.7;
          const point = {
            x: (map.originTileX! + cellX) * tileSize + reachOf(west) + rounding,
            y: (map.originTileY! + cellY) * tileSize + reachOf(north) + rounding,
          };
          if (shadowCount(point) !== 0) expect.fail(`seed ${seed}: shadow at the corner of ${cellX}, ${cellY}`);
        }
      }
    }
    expect(contacts).toBeGreaterThan(20);
  });

  it("never shows two shadows on top of each other on any catalog map", () => {
    let shaded = 0;
    for (let mapIndex = 0; mapIndex < catalogMapCount; mapIndex++) {
      const map = getMap(mapIndex);
      const shadowCount = visibleShadowCount(groundMarkup(map, ground));
      for (let y = 1.5; y < map.height * tileSize; y += 7) {
        for (let x = 1.5; x < map.width * tileSize; x += 7) {
          const count = shadowCount({ x, y });
          if (count > 1) expect.fail(`map ${mapIndex}: ${count} shadows at ${x}, ${y}`);
          shaded += count;
        }
      }
    }
    expect(shaded).toBeGreaterThan(1000);
  });

  it("ends the shadow and the banks a terrain receives at the outline of that terrain", () => {
    const page = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    page.innerHTML = groundMarkup(getMap(10), ground);
    let surface: Element | null = null;
    const received = new Set<string>();
    for (const element of page.querySelectorAll("path[data-ground]")) {
      const layer = element.getAttribute("data-ground")!;
      if ((TILE_KINDS as readonly string[]).includes(layer)) surface = element;
      if ((layer !== "shadow" && layer !== "bank") || surface!.getAttribute("data-ground") === "path") continue;
      const clipId = element.closest("[clip-path]")!.getAttribute("clip-path")!.slice("url(#".length, -1);
      expect(page.querySelector(`clipPath[id="${clipId}"] > path`)!.getAttribute("d")).toBe(surface!.getAttribute("d"));
      received.add(`${layer} on ${surface!.getAttribute("data-ground")}`);
    }
    expect(received.size).toBeGreaterThanOrEqual(4);
  });

  it("draws the rim inside its level and only on the topmost one of a tall wall", () => {
    const rims = [...groundPage(mapOf(["...", ".3.", "..."])).querySelectorAll('path[data-ground="rim"]')];
    // One for the lit side, one for the shaded side, and one for the corners between them.
    expect(rims).toHaveLength(3);
    for (const rim of rims) {
      expect(rim.closest("[clip-path]")!.getAttribute("clip-path")).toBe("url(#ground-r0-terrain3-area)");
    }
  });
});

describe("light around corners", () => {
  // Each map has one kind of step, so every layer has one lit and one shaded tone.
  const singleStepMaps = {
    "a corner cut off toward the path": ["....", ".33.", ".33.", "...."],
    "a rounded corner on lower terrain": ["1111", "1331", "1331", "1111"],
    "a hollow in terrain": ["3333", "3..3", "3..3", "3333"],
    "a diagonal contact": ["....", ".1..", "..1.", "...."],
    "a board with a notch": ["11  ", "11  ", "1111", "1111"],
  };
  const isLitDirection = (from: PathPoint, to: PathPoint): boolean => to.x - from.x > 1e-6 || to.y - from.y < -1e-6;

  it.each(Object.entries(singleStepMaps))("has no step in tone where a straight side meets %s", (_name, rows) => {
    const page = groundPage(mapOf(rows));
    let joints = 0;
    for (const layer of ["bank", "rim", "board-edge"]) {
      const strokes = [...page.querySelectorAll(`path[data-ground="${layer}"]`)];
      const solidTones = strokes
        .filter((stroke) => !stroke.getAttribute("stroke")!.startsWith("url"))
        .map((stroke) => toneOfStroke(page, stroke)({ x: 0, y: 0 })!);
      if (strokes.length === 0) continue;
      const [shadedTone, litTone] = solidTones;
      for (const stroke of strokes) {
        if (!stroke.getAttribute("stroke")!.startsWith("url")) continue;
        const toneAt = toneOfStroke(page, stroke);
        const halfWidth = Number(stroke.getAttribute("stroke-width")) / 2;
        // The region lies to the right of the outline. Banks show on its left, the others on its right.
        const visibleSide = layer === "bank" ? -1 : 1;
        for (const polygon of pathPolygons(stroke.getAttribute("d")!)) {
          const [start, second] = [polygon[0]!, polygon[1]!];
          const [beforeEnd, end] = [polygon[polygon.length - 2]!, polygon[polygon.length - 1]!];
          const alongAxis = (from: PathPoint, to: PathPoint): PathPoint =>
            Math.abs(to.x - from.x) > Math.abs(to.y - from.y)
              ? { x: Math.sign(to.x - from.x), y: 0 }
              : { x: 0, y: Math.sign(to.y - from.y) };
          for (const [joint, direction] of [
            [start, alongAxis(start, second)],
            [end, alongAxis(beforeEnd, end)],
          ] as const) {
            const expected = isLitDirection({ x: 0, y: 0 }, direction) ? litTone : shadedTone;
            for (const share of [0, 0.5, 1]) {
              const distance = halfWidth * share * visibleSide;
              const point = { x: joint.x - direction.y * distance, y: joint.y + direction.x * distance };
              expect(toneAt(point), `${layer} at ${point.x}, ${point.y}`).toEqual(expected);
            }
            joints++;
          }
        }
      }
    }
    expect(joints).toBeGreaterThan(3);
  });

  it("changes the tone evenly along the curve and keeps one tone on the straight cut of a corner", () => {
    const page = groundPage(mapOf(["...", ".3.", "..."]));
    const turn = page.querySelector('path[data-ground="bank"][stroke^="url"]')!;
    const gradient = referencedElement(
      page,
      referencedElement(page, turn.getAttribute("stroke")!).querySelector("path")!.getAttribute("fill")!,
    );
    const colors = [...gradient.querySelectorAll("stop")].map((stop) => stop.getAttribute("stop-color")!);
    const brightness = colors.map((color) => Number.parseInt(color.slice(1, 3), 16));
    expect(brightness[1]).toBe(brightness[2]);
    expect(brightness[1]! - brightness[3]!).toBeCloseTo(brightness[0]! - brightness[1]!, -1);
    const toneAt = toneOfStroke(page, turn);
    const vertex = { x: 2 * tileSize, y: tileSize };
    const chamfer = corridorWallInsetWorld(tileSize);
    const curveEnd = 4 * Math.SQRT1_2;
    for (const share of [0.01, 0.5, 0.99]) {
      const along = curveEnd + (chamfer - 2 * curveEnd) * share;
      const point = { x: vertex.x - chamfer + along, y: vertex.y + along };
      expect(toneAt(point)?.color, `cut at ${share}`).toBe(colors[1]);
    }
  });

  it("gives north-west and south-east corners the tone of the sides they connect", () => {
    const page = groundPage(mapOf(["...", ".3.", "..."]));
    const [shaded, lit] = [...page.querySelectorAll('path[data-ground="bank"]')].map((path) =>
      pathPolygons(path.getAttribute("d")!),
    );
    expect(shaded).toHaveLength(1);
    expect(lit).toHaveLength(1);
    const reaches = (polygon: PathPoint[], x: number, y: number): boolean =>
      polygon.some((point) => Math.abs(point.x - x) < 1e-6) && polygon.some((point) => Math.abs(point.y - y) < 1e-6);
    expect(reaches(lit![0]!, tileSize, tileSize)).toBe(true);
    expect(reaches(shaded![0]!, 2 * tileSize, 2 * tileSize)).toBe(true);
  });

  it("turns on every catalog map with tiles that are centered on the grid vertices", () => {
    for (let mapIndex = 0; mapIndex < catalogMapCount; mapIndex++) {
      const page = groundPage(getMap(mapIndex));
      const patterns = [...page.querySelectorAll("pattern")];
      expect(patterns.length).toBeGreaterThan(0);
      for (const pattern of patterns) {
        for (const side of ["x", "y"]) expect(Number(pattern.getAttribute(side))).toBe(-tileSize / 2);
        for (const size of ["width", "height"]) expect(Number(pattern.getAttribute(size))).toBe(tileSize);
      }
      for (const stroke of page.querySelectorAll('path[stroke^="url"]')) {
        expect(referencedElement(page, stroke.getAttribute("stroke")!)?.tagName).toBe("pattern");
      }
    }
  });
});

describe("board outline", () => {
  it("draws an edge band on the outline of the board, whose outer half the void color covers", () => {
    const paths = pathsOf(groundMarkup(mapOf(["12", ".."]), ground));
    const bands = paths.filter((path) => path.layer === "board-edge");
    expect(bands).toHaveLength(3);
    const board = pathPolygons(paths.find((path) => path.layer === "path")!.pathData).flat();
    const isOnBoardOutline = ({ x, y }: PathPoint): boolean =>
      board.some((point) => Math.hypot(point.x - x, point.y - y) < 0.51);
    for (const band of bands) {
      for (const point of pathPolygons(band.pathData).flat()) expect(isOnBoardOutline(point)).toBe(true);
      expect(paths.indexOf(band)).toBeLessThan(paths.findIndex((path) => path.layer === "void"));
    }
  });

  it("covers what runs over the south and east edge of the board with the void color, last", () => {
    const paths = pathsOf(groundMarkup(mapOf(["4."]), ground));
    const cover = paths[paths.length - 1]!;
    expect(cover.layer).toBe("void");
    expect(cover.attributes).toMatchObject({ fill: ground.void, "fill-rule": "evenodd" });
    const coverPolygons = pathPolygons(cover.pathData);
    const coverPoints = coverPolygons[0]!;
    const shadowPoints = paths
      .filter((path) => path.layer === "shadow")
      .flatMap((path) => pathPolygons(path.pathData).flat());
    expect(Math.max(...shadowPoints.map((point) => point.y))).toBeGreaterThan(tileSize);
    expect(Math.max(...shadowPoints.map((point) => point.y))).toBeLessThan(
      Math.max(...coverPoints.map((point) => point.y)),
    );
    // The board itself is the hole in the cover.
    expect(coverPolygons).toHaveLength(2);
  });

  it("covers void cells inside the map rectangle and leaves no surface on them", () => {
    const map = mapOf(["1 ", "11"]);
    const board = regionFill(groundLevelRegions(map)[0]!);
    expect(board(cellCenter(1, 0))).toBe(false);
    expect(board(cellCenter(0, 0))).toBe(true);
    expect(board(cellCenter(1, 1))).toBe(true);
  });
});

describe("corners", () => {
  it("cuts a terrain corner that faces the path where physics cuts the corridor wall", () => {
    const corner = groundVertexCorner(3, 0, 0, 0);
    expect(corner.chamfer).toBe(corridorWallInsetWorld(tileSize));
    expect(corner.radius).toBe(4);
    expect(groundVertexCorner(0, 2, 0, 0)).toEqual(corner);
    expect(groundVertexCorner(0, 0, 1, 0)).toEqual(corner);
    expect(groundVertexCorner(0, 0, 0, 4)).toEqual(corner);
    // Two such corners still fit on one side of a single cell.
    expect(2 * (corner.chamfer + corner.radius)).toBeLessThanOrEqual(tileSize);
  });

  it("leaves a corner on a straight board edge square, so steps and the path run off at full width", () => {
    expect(groundVertexCorner(-1, -1, 2, 0)).toEqual({ chamfer: 0, radius: 0 });
    expect(groundVertexCorner(-1, 1, -1, 3)).toEqual({ chamfer: 0, radius: 0 });
    const path = regionFill(trackRegions(mapOf(["1.1", "1.1"])));
    expect(path({ x: tileSize + 7.5, y: 0.5 })).toBe(true);
  });

  it("rounds other corners and barely touches a diagonal contact at any level", () => {
    expect(groundVertexCorner(1, 1, 1, 0).chamfer).toBe(0);
    expect(groundVertexCorner(3, 2, 0, 0)).toEqual(groundVertexCorner(1, 1, 1, 0));
    expect(groundVertexCorner(3, 0, 0, 1)).toEqual({ chamfer: 0, radius: 2 });
    expect(groundVertexCorner(1, 4, 3, 2)).toEqual({ chamfer: 0, radius: 2 });
    expect(groundVertexCorner(1, 0, 0, 1)).toEqual({ chamfer: 0, radius: 2 });
  });

  it("keeps every level inside the level below it on all catalog maps", () => {
    for (let mapIndex = 0; mapIndex < catalogMapCount; mapIndex++) {
      const levelPolygons = groundLevelRegions(getMap(mapIndex)).map((regions) =>
        regions.flatMap((region) => pathPolygons(regionPathData(region))),
      );
      for (let level = 1; level < levelPolygons.length; level++) {
        const isOnLowerLevel = nonzeroFill(levelPolygons[level - 1]!);
        for (const polygon of levelPolygons[level]!) {
          for (const [index, start] of polygon.entries()) {
            const end = polygon[(index + 1) % polygon.length]!;
            const length = Math.hypot(end.x - start.x, end.y - start.y);
            if (length < 0.05) continue;
            // Just inside the outline: the region lies to the right of its direction.
            const inside = {
              x: (start.x + end.x) / 2 - ((end.y - start.y) / length) * 0.05,
              y: (start.y + end.y) / 2 + ((end.x - start.x) / length) * 0.05,
            };
            if (!isOnLowerLevel(inside)) {
              expect.fail(`map ${mapIndex}: level ${level} leaves level ${level - 1} at ${inside.x}, ${inside.y}`);
            }
          }
        }
      }
    }
  });
});

describe("worn track", () => {
  it("keeps its distance from terrain", () => {
    const track = regionFill(trackRegions(mapOf(["111", "...", "111"])));
    expect(track(cellCenter(1, 1))).toBe(true);
    expect(track({ x: 54, y: tileSize + 6 })).toBe(false);
    expect(track({ x: 54, y: tileSize + 8 })).toBe(true);
  });

  it("runs off the board at an open mouth, against void and against the map edge", () => {
    const track = regionFill(trackRegions(mapOf(["11 11", "..s  ", "11 11"])));
    expect(track({ x: 3 * tileSize - 0.5, y: 54 })).toBe(true);
    expect(track({ x: 0.5, y: 54 })).toBe(true);
  });

  it("stays closed where two path cells touch only diagonally", () => {
    const track = regionFill(trackRegions(mapOf([".1", "1."])));
    expect(track({ x: tileSize - 1, y: tileSize - 1 })).toBe(false);
    expect(track(cellCenter(0, 0))).toBe(true);
    expect(track(cellCenter(1, 1))).toBe(true);
  });
});

describe("progressive growth", () => {
  const config: ProgressiveConfig = { regionId: 0, level: 6, entryCount: 4, seed: 9 };
  const start = replayProgressiveBoard(config, []);
  const startMap = boardToGeneratedMap(config, start.board, start.catalog);

  function mapGrownTowards(isWanted: (site: { blockX: number; blockY: number }) => boolean): GroundMap {
    for (let templateIndex = 0; templateIndex < start.catalog.length; templateIndex++) {
      const site = legalSites(start.board, start.catalog, templateIndex).find(isWanted);
      if (!site) continue;
      const { rotation, blockX, blockY } = site;
      const grown = boardWithPlayerStamp(start.board, start.catalog, templateIndex, rotation, blockX, blockY);
      if (grown) return boardToGeneratedMap(config, grown, start.catalog);
    }
    throw new Error("no block fits there");
  }

  const smallestBlock = (axis: "blockX" | "blockY"): number =>
    Math.min(...start.board.blocks.map((block) => block[axis]));

  it.each([
    ["west", "originTileX", mapGrownTowards((site) => site.blockX < smallestBlock("blockX"))],
    ["north", "originTileY", mapGrownTowards((site) => site.blockY < smallestBlock("blockY"))],
  ] as const)("leaves the existing ground as it was when the board grows %s", (_direction, originKey, grownMap) => {
    expect(grownMap[originKey]!).toBeLessThan(startMap[originKey]!);
    const outlinesOf = (map: GroundMap) => [...groundLevelRegions(map), trackRegions(map)].map(regionFill);
    const before = outlinesOf(startMap);
    const after = outlinesOf(grownMap);
    let comparedPoints = 0;
    for (let cellY = 0; cellY < startMap.height; cellY++) {
      for (let cellX = 0; cellX < startMap.width; cellX++) {
        // Ground next to the old border may change, because it has a new neighbor.
        const isAwayFromBorder = [-2, -1, 0, 1, 2].every((stepY) =>
          [-2, -1, 0, 1, 2].every((stepX) => groundLevelAt(startMap, cellX + stepX, cellY + stepY) >= 0),
        );
        if (!isAwayFromBorder) continue;
        for (let sampleY = 1.5; sampleY < tileSize; sampleY += 3) {
          for (let sampleX = 1.5; sampleX < tileSize; sampleX += 3) {
            const point = {
              x: (startMap.originTileX! + cellX) * tileSize + sampleX,
              y: (startMap.originTileY! + cellY) * tileSize + sampleY,
            };
            for (const [index, isFilled] of before.entries()) {
              if (isFilled(point) !== after[index]!(point))
                expect.fail(`outline ${index} moved at ${point.x}, ${point.y}`);
            }
            comparedPoints++;
          }
        }
      }
    }
    expect(comparedPoints).toBeGreaterThan(1000);
  });
});

describe("fallback ground", () => {
  it("covers every surface, for a region the theme does not have", () => {
    for (const surface of TILE_KINDS satisfies readonly TileKind[]) {
      expect(fallbackGround.surfaces[surface].fill).toMatch(/^#[0-9a-f]{6}$/);
    }
    expect(groundMarkup(mapOf([".1234"]), fallbackGround)).toContain(`fill="${fallbackGround.surfaces.terrain4.fill}"`);
  });
});
