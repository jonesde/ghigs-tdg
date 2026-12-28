import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { cellHash } from "@/render/svg/cellHash.js";
import { type DecoratedMap, GroundDecorationLayer } from "@/render/svg/GroundDecorationLayer.js";
import { fallbackGround, groundDefsMarkup } from "@/render/svg/groundMarkup.js";
import type { RegionGroundMeta } from "@/render/themes/index.js";
import { Grid } from "@/sim/grid/Grid.js";
import { nonzeroFill, pathPolygons } from "../helpers/path-geometry.js";

const prop = '<svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="6"/></svg>';

const decoratedGround: RegionGroundMeta = {
  ...fallbackGround,
  surfaces: { ...fallbackGround.surfaces, terrain2: { fill: "#475347", detail: "", decorations: [prop, prop, prop] } },
};

function terrainMap(width: number, height: number, origin = { originTileX: 0, originTileY: 0 }): DecoratedMap {
  const tiles = Array.from({ length: height }, () =>
    Array.from({ length: width }, () => ({ type: "terrain" as const, height: 2 })),
  );
  return { width, height, tiles, seed: 1337, regionId: 1, ...origin };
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
  const shownPositions = (): string[] =>
    shownElements().map((element) => `${element.getAttribute("x")},${element.getAttribute("y")}`);
  const isMarked = () => nonzeroFill(pathPolygons(buildMarkLayer.querySelector("path")!.getAttribute("d") ?? ""));

  it("decorates about one free cell in seven, with every prop of the surface", () => {
    const map = terrainMap(40, 40);
    layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: false });
    expect(shownElements().length / 1600).toBeGreaterThan(1 / 9);
    expect(shownElements().length / 1600).toBeLessThan(1 / 5.5);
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
    const cells = shownElements().map((element) => ({
      tileX: Number(element.getAttribute("x")) / 36,
      tileY: Number(element.getAttribute("y")) / 36,
    }));
    grid.registerTower(cells[0]!.tileX, cells[0]!.tileY);
    grid.setReservedTerrain([`${cells[1]!.tileX},${cells[1]!.tileY}`]);
    sync();
    expect(shownPositions()).toEqual(before.slice(2));
    grid.unregisterTower(cells[0]!.tileX, cells[0]!.tileY);
    grid.setReservedTerrain([]);
    sync();
    expect(shownPositions()).toEqual(before);
  });

  it("keeps every prop in place when the board grows west and north", () => {
    const map = terrainMap(20, 20);
    layer.sync({ map, grid: gridOf(map), ground: decoratedGround, buildMode: false });
    const before = new Map(shownElements().map((element) => [positionOf(element), element.getAttribute("href")]));
    const grown = terrainMap(25, 25, { originTileX: -5, originTileY: -5 });
    layer.sync({ map: grown, grid: gridOf(grown), ground: decoratedGround, buildMode: false });
    const after = new Map(shownElements().map((element) => [positionOf(element), element.getAttribute("href")]));
    expect(after.size).toBeGreaterThan(before.size);
    for (const [position, href] of before) expect(after.get(position), position).toBe(href);
  });

  function positionOf(element: SVGUseElement): string {
    return `${element.getAttribute("x")},${element.getAttribute("y")}`;
  }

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
