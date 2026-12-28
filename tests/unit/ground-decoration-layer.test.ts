import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { cellHash, hashShare, hasLowestHashAround } from "@/render/svg/cellHash.js";
import { regionPathData } from "@/render/svg/cellRegionOutline.js";
import { type DecoratedMap, GroundDecorationLayer } from "@/render/svg/GroundDecorationLayer.js";
import { fallbackGround, groundDefsMarkup, groundLevelRegions } from "@/render/svg/groundMarkup.js";
import type { RegionGroundMeta } from "@/render/themes/index.js";
import { Grid } from "@/sim/grid/Grid.js";
import { nonzeroFill, pathPolygons } from "../helpers/path-geometry.js";

const prop = '<svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="6"/></svg>';

const decoratedGround: RegionGroundMeta = {
  ...fallbackGround,
  surfaces: {
    ...fallbackGround.surfaces,
    path: { fill: "#1a1f1a", detail: "", decorations: [prop, prop] },
    terrain2: { fill: "#475347", detail: "", decorations: [prop, prop, prop] },
  },
};

function terrainMap(width: number, height: number, origin = { originTileX: 0, originTileY: 0 }): DecoratedMap {
  const tiles = Array.from({ length: height }, () =>
    Array.from({ length: width }, () => ({ type: "terrain" as const, height: 2 })),
  );
  return { width, height, tiles, seed: 1337, regionId: 1, ...origin };
}

function pathMap(width: number, height: number): DecoratedMap {
  const tiles = Array.from({ length: height }, () =>
    Array.from({ length: width }, () => ({ type: "path" as const, height: 1 })),
  );
  return { ...terrainMap(width, height), tiles };
}

interface PropBox {
  href: string;
  tileX: number;
  tileY: number;
  // Distance of the middle of the prop from the middle of its cell.
  offsetX: number;
  offsetY: number;
  scale: number;
}

function propBox(element: SVGUseElement): PropBox {
  const [left, top, width, height] = ["x", "y", "width", "height"].map((name) => Number(element.getAttribute(name)));
  expect(width).toBe(height);
  const [middleX, middleY] = [left! + width! / 2, top! + height! / 2];
  const [tileX, tileY] = [Math.floor(middleX / 36), Math.floor(middleY / 36)];
  return {
    href: element.getAttribute("href")!,
    tileX,
    tileY,
    offsetX: middleX - (tileX + 0.5) * 36,
    offsetY: middleY - (tileY + 0.5) * 36,
    scale: width! / 36,
  };
}

const gridOf = (map: DecoratedMap): Grid => new Grid({ ...map, spawns: [], base: { x: -5, y: -5 } });

describe("GroundDecorationLayer", () => {
  let decorationLayer: SVGGElement;
  let buildMarkLayer: SVGGElement;
  let layer: GroundDecorationLayer;

  beforeEach(() => {
    decorationLayer = document.createElementNS("http://www.w3.org/2000/svg", "g");
    buildMarkLayer = document.createElementNS("http://www.w3.org/2000/svg", "g");
    layer = new GroundDecorationLayer();
    layer.init(decorationLayer, buildMarkLayer);
  });

  afterEach(() => layer.dispose());

  const shownElements = (): SVGUseElement[] =>
    [...decorationLayer.querySelectorAll("use")].filter((element) => element.style.display !== "none");
  const shownBoxes = (): PropBox[] => shownElements().map(propBox);
  const shownPositions = (): string[] =>
    shownElements().map((element) => `${element.getAttribute("x")},${element.getAttribute("y")}`);
  const isMarked = () => nonzeroFill(pathPolygons(buildMarkLayer.querySelector("path")!.getAttribute("d") ?? ""));

  it("decorates about one terrain cell in nine and one path cell in eighteen", () => {
    const shownShare = (map: DecoratedMap): number => {
      layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: false });
      return shownElements().length / (map.width * map.height);
    };
    const terrainShare = shownShare(terrainMap(90, 90));
    expect(terrainShare).toBeGreaterThan(1 / 9.6);
    expect(terrainShare).toBeLessThan(1 / 8.4);
    const pathShare = shownShare(pathMap(90, 90));
    expect(pathShare).toBeGreaterThan(1 / 20);
    expect(pathShare).toBeLessThan(1 / 16);
  });

  it("never decorates two cells that touch, so no two neighbors show the same prop", () => {
    const map = terrainMap(60, 60);
    for (let tileY = 0; tileY < 60; tileY++) {
      for (let tileX = 0; tileX < 60; tileX++) {
        if (cellHash(9, tileX, tileY) % 3 === 0) map.tiles[tileY]![tileX] = { type: "path", height: 1 };
      }
    }
    layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: false });
    const decorated = new Set(shownBoxes().map(({ tileX, tileY }) => `${tileX},${tileY}`));
    expect(decorated.size).toBeGreaterThan(200);
    for (const { tileX, tileY } of shownBoxes()) {
      for (const [stepX, stepY] of [
        [1, 0],
        [0, 1],
        [1, 1],
        [-1, 1],
      ] as const) {
        expect(decorated.has(`${tileX + stepX},${tileY + stepY}`), `${tileX},${tileY}`).toBe(false);
      }
    }
  });

  it("moves every prop up to 4 units off the middle of its cell and scales it between 0.88 and 1", () => {
    const map = terrainMap(60, 60);
    layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: false });
    const boxes = shownBoxes();
    for (const values of [boxes.map((box) => box.offsetX), boxes.map((box) => box.offsetY)]) {
      expect(Math.min(...values)).toBeGreaterThanOrEqual(-4.02);
      expect(Math.max(...values)).toBeLessThanOrEqual(4.02);
      // Spread over the whole range, so props of one row do not line up.
      expect(Math.min(...values)).toBeLessThan(-3.5);
      expect(Math.max(...values)).toBeGreaterThan(3.5);
      expect(values.filter((value) => Math.abs(value) < 1).length / values.length).toBeLessThan(0.4);
    }
    const scales = boxes.map((box) => box.scale);
    expect(Math.min(...scales)).toBeCloseTo(0.88, 2);
    expect(Math.max(...scales)).toBeCloseTo(1, 2);
    expect(new Set(boxes.map((box) => `${box.offsetX.toFixed(1)},${box.offsetY.toFixed(1)}`)).size).toBeGreaterThan(
      boxes.length * 0.7,
    );
  });

  it("keeps every prop inside its terrain where the corners of the cell are cut off toward the path", () => {
    const map = pathMap(80, 80);
    // Single cells with path all around have all four corners cut off.
    for (let tileY = 0; tileY < 80; tileY++) {
      for (let tileX = 0; tileX < 80; tileX++) {
        if (hasLowestHashAround(map.seed, tileX, tileY)) map.tiles[tileY]![tileX] = { type: "terrain", height: 2 };
      }
    }
    const ground = {
      ...decoratedGround,
      surfaces: { ...decoratedGround.surfaces, path: fallbackGround.surfaces.path },
    };
    layer.sync({ map, grid: gridOf(map), ground, buildMode: false });
    const terrain = nonzeroFill(groundLevelRegions(map)[2]!.flatMap((region) => pathPolygons(regionPathData(region))));
    expect(shownBoxes().length).toBeGreaterThan(500);
    for (const { tileX, tileY, offsetX, offsetY, scale } of shownBoxes()) {
      for (let direction = 0; direction < 32; direction++) {
        const angle = (direction / 32) * 2 * Math.PI;
        const point = {
          x: (tileX + 0.5) * 36 + offsetX + Math.cos(angle) * 12 * scale,
          y: (tileY + 0.5) * 36 + offsetY + Math.sin(angle) * 12 * scale,
        };
        if (!terrain(point)) expect.fail(`the prop of ${tileX}, ${tileY} leaves its terrain at angle ${angle}`);
      }
    }
  });

  it("uses every prop of a surface, and only pictures the ground defines", () => {
    const map = terrainMap(40, 40);
    layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: false });
    const usedSymbols = new Set(shownElements().map((element) => element.getAttribute("href")));
    expect([...usedSymbols].sort()).toEqual([0, 1, 2].map((index) => `#ground-r1-terrain2-decoration-${index}`));
    const defs = groundDefsMarkup(decoratedGround, 1);
    for (const href of usedSymbols) expect(defs).toContain(`<symbol id="${href!.slice(1)}" viewBox="0 0 36 36">`);
  });

  it("draws nothing for a surface without decorations, and nothing before the grid exists", () => {
    const map = terrainMap(20, 20);
    layer.sync({ map, grid: gridOf(map), ground: fallbackGround, buildMode: false });
    expect(decorationLayer.children).toHaveLength(0);
    layer.sync({ map, grid: null, ground: decoratedGround, buildMode: true });
    expect(shownElements()).toEqual([]);
    expect(buildMarkLayer.querySelector("path")!.getAttribute("d") ?? "").toBe("");
  });

  it("never draws under a tower or a site, and puts the prop back when the cell is free again", () => {
    const map = terrainMap(30, 30);
    const grid = gridOf(map);
    const sync = () => layer.sync({ map, grid, ground: decoratedGround, buildMode: false });
    sync();
    const before = shownPositions();
    const cells = shownBoxes();
    grid.registerTower(cells[0]!.tileX, cells[0]!.tileY);
    grid.setReservedTerrain([`${cells[1]!.tileX},${cells[1]!.tileY}`]);
    sync();
    expect(shownPositions()).toEqual(before.slice(2));
    grid.unregisterTower(cells[0]!.tileX, cells[0]!.tileY);
    grid.setReservedTerrain([]);
    sync();
    expect(shownPositions()).toEqual(before);
  });

  it("changes no prop when the board grows west and north, whatever lies on the new cells", () => {
    const placedProps = (): string[] =>
      shownElements().map((element) =>
        ["href", "x", "y", "width", "height"].map((name) => element.getAttribute(name)).join(" "),
      );
    const map = terrainMap(20, 20);
    layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: false });
    const before = placedProps();
    for (const type of ["terrain", "path", "void"] as const) {
      const grown = terrainMap(25, 25, { originTileX: -5, originTileY: -5 });
      for (let tileY = 0; tileY < 25; tileY++) {
        for (let tileX = 0; tileX < 25; tileX++) {
          if (tileX < 5 || tileY < 5) grown.tiles[tileY]![tileX] = { type, height: 2 };
        }
      }
      layer.sync({ map: grown, grid: gridOf(grown), ground: decoratedGround, buildMode: false });
      const after = placedProps();
      expect(before.length).toBeGreaterThan(30);
      expect(
        before.filter((placed) => !after.includes(placed)),
        type,
      ).toEqual([]);
      if (type !== "void") expect(after.length).toBeGreaterThan(before.length);
    }
  });

  it("marks the buildable cells while a tower type is selected, as one path", () => {
    const map = terrainMap(4, 2, { originTileX: -1, originTileY: 0 });
    map.tiles[1]![2]!.type = "path";
    map.tiles[1]![3] = { type: "void", height: 0 } as never;
    const grid = gridOf(map);
    grid.registerTower(1, 0);
    layer.sync({ map, grid, ground: decoratedGround, buildMode: true });
    expect(buildMarkLayer.children).toHaveLength(1);
    expect(buildMarkLayer.querySelector("path")!.getAttribute("fill")).toContain("url(#ground-build-marks)");
    const marked = isMarked();
    for (const [tileX, tileY] of [
      [0, 0],
      [1, 0],
      [2, 1],
      [3, 0],
      [3, 1],
    ] as const) {
      const isBuildable = grid.canBuild(tileX, tileY);
      expect(marked({ x: (tileX - 1 + 0.5) * 36, y: (tileY + 0.5) * 36 }), `${tileX},${tileY}`).toBe(isBuildable);
    }
    layer.sync({ map, grid, ground: decoratedGround, buildMode: false });
    expect(buildMarkLayer.querySelector("path")!.getAttribute("d")).toBe("");
  });

  it("removes its elements on dispose", () => {
    const map = terrainMap(20, 20);
    layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: true });
    layer.dispose();
    expect(decorationLayer.children).toHaveLength(0);
    expect(buildMarkLayer.children).toHaveLength(0);
  });
});

describe("cellHash", () => {
  it("depends on the map seed and the absolute cell alone", () => {
    expect(cellHash(5, -3, 8)).toBe(cellHash(5, -3, 8));
    expect(new Set([cellHash(5, -3, 8), cellHash(6, -3, 8), cellHash(5, 8, -3), cellHash(5, -3, 9)]).size).toBe(4);
  });

  it("spreads small remainders without rows or diagonals", () => {
    const isPicked = (tileX: number, tileY: number): boolean => cellHash(42, tileX, tileY) % 7 === 0;
    let picked = 0;
    const pickedNeighbors = { right: 0, below: 0, diagonal: 0, antidiagonal: 0 };
    for (let tileY = 0; tileY < 100; tileY++) {
      for (let tileX = 0; tileX < 100; tileX++) {
        if (!isPicked(tileX, tileY)) continue;
        picked++;
        if (isPicked(tileX + 1, tileY)) pickedNeighbors.right++;
        if (isPicked(tileX, tileY + 1)) pickedNeighbors.below++;
        if (isPicked(tileX + 1, tileY + 1)) pickedNeighbors.diagonal++;
        if (isPicked(tileX - 1, tileY + 1)) pickedNeighbors.antidiagonal++;
      }
    }
    expect(picked / 10000).toBeCloseTo(1 / 7, 1);
    for (const [direction, count] of Object.entries(pickedNeighbors)) {
      expect(count / picked, direction).toBeLessThan(0.25);
      expect(count / picked, direction).toBeGreaterThan(0.06);
    }
  });
});

describe("hasLowestHashAround", () => {
  it("picks about one cell in nine, at every seed and on both sides of the origin", () => {
    for (const mapSeed of [1, 42, 1337]) {
      let picked = 0;
      for (let tileY = -60; tileY < 60; tileY++) {
        for (let tileX = -60; tileX < 60; tileX++) if (hasLowestHashAround(mapSeed, tileX, tileY)) picked++;
      }
      expect(120 ** 2 / picked, `seed ${mapSeed}`).toBeCloseTo(9, 0);
    }
  });
});

describe("hashShare", () => {
  it("reads a share from 0 to 1 from the bits it is asked for", () => {
    expect(hashShare(0b1011_0000, 4, 4)).toBeCloseTo(11 / 15, 9);
    expect(hashShare(0xffffffff, 27, 5)).toBe(1);
    expect(hashShare(0xffffff00, 0, 8)).toBe(0);
  });

  it("stays spread over the whole range for the cells with the lowest hash", () => {
    const shares: number[] = [];
    for (let tileY = 0; tileY < 150; tileY++) {
      for (let tileX = 0; tileX < 150; tileX++) {
        if (hasLowestHashAround(5, tileX, tileY)) shares.push(hashShare(cellHash(5, tileX, tileY), 11, 4));
      }
    }
    expect(shares.reduce((total, share) => total + share, 0) / shares.length).toBeCloseTo(0.5, 1);
    for (let step = 0; step <= 15; step++) {
      const sameStep = shares.filter((share) => Math.round(share * 15) === step).length;
      expect((sameStep / shares.length) * 16, `step ${step}`).toBeGreaterThan(0.7);
    }
  });
});
