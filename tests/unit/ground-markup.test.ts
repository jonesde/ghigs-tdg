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
import { getMap } from "@/sim/grid/Map.js";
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
    expect(markup).not.toContain('fill="url(#');
    expect(markup).not.toContain('d=""');
    // A pattern takes the coordinate system of its element, so a transform would slide it.
    expect(markup).not.toContain("transform");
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
    expect(strokeWidths(["....", ".11.", "...."])).toEqual([2.4, 2.4, 2.4]);
    const threeSteps = strokeWidths(["....", ".33.", "...."]);
    expect(Math.max(...threeSteps)).toBeCloseTo(5.6, 6);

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
    const rims = layersOf(mapOf(["...", ".3.", "..."]), "rim");
    const points = rims.flatMap((path) => pathPolygons(path.pathData).flat());
    const halfStroke = Number(rims[0]!.attributes["stroke-width"]) / 2;
    expect(Math.min(...points.map((point) => point.x)) - halfStroke).toBeCloseTo(tileSize, 6);
    expect(Math.max(...points.map((point) => point.y)) + halfStroke).toBeCloseTo(tileSize * 2, 6);
    const firstShading = rims.filter(
      (path) => path.attributes["stroke-opacity"] === rims[0]!.attributes["stroke-opacity"],
    );
    expect(firstShading).toHaveLength(1);
  });
});

describe("board outline", () => {
  it("draws an edge band that stays inside the map rectangle", () => {
    const bands = layersOf(mapOf(["12", ".."]), "board-edge");
    expect(bands.length).toBeGreaterThan(0);
    for (const band of bands) {
      const halfStroke = Number(band.attributes["stroke-width"]) / 2;
      for (const { x, y } of pathPolygons(band.pathData).flat()) {
        expect(Math.min(x, y) - halfStroke).toBeGreaterThanOrEqual(-1e-9);
        expect(Math.max(x, y) + halfStroke).toBeLessThanOrEqual(2 * tileSize + 1e-9);
      }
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
