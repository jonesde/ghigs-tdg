import { describe, expect, it } from "vitest";
import {
  type CellOutlineOptions,
  cellRegionPath,
  diagonalContactRadius,
  outlineRuns,
  regionPathData,
  traceCellRegions,
} from "@/render/svg/cellRegionOutline.js";
import { nonzeroFill, pathPolygons, signedArea } from "../helpers/path-geometry.js";

const squareCorner = { chamfer: 0, radius: 0 };

// "#" is a cell of the region. One unit per cell unless a test says otherwise.
function outlineOptions(rows: string[], overrides: Partial<CellOutlineOptions> = {}): CellOutlineOptions {
  return {
    width: rows[0]!.length,
    height: rows.length,
    tileSize: 10,
    originX: 0,
    originY: 0,
    includesCell: (cellX, cellY) => rows[cellY]![cellX] === "#",
    cornerAtVertex: () => squareCorner,
    ...overrides,
  };
}

describe("cellRegionPath", () => {
  it("draws one closed clockwise ring around a single cell, in world coordinates", () => {
    const paths = cellRegionPath(outlineOptions(["...", ".#.", "..."], { originX: -20, originY: 5 }));
    expect(paths).toEqual(["M-10 15h10v10h-10v-10z"]);
    expect(signedArea(pathPolygons(paths[0]!)[0]!)).toBe(100);
  });

  it("merges straight runs, so a long wall is one command", () => {
    expect(cellRegionPath(outlineOptions(["####"]))).toEqual(["M0 0h40v10h-40v-10z"]);
  });

  it("turns the ring of a hole the other way, so the nonzero rule leaves it open", () => {
    const [pathData, ...rest] = cellRegionPath(outlineOptions(["####", "#..#", "####"]));
    expect(rest).toEqual([]);
    const polygons = pathPolygons(pathData!);
    expect(polygons.map(signedArea)).toEqual([1200, -200]);
    const isFilled = nonzeroFill(polygons);
    expect(isFilled({ x: 5, y: 15 })).toBe(true);
    expect(isFilled({ x: 15, y: 15 })).toBe(false);
  });

  it("keeps two moved copies in one path solid where they overlap", () => {
    const [region] = traceCellRegions(outlineOptions(["###", "#.#", "###"]));
    const isFilled = nonzeroFill(pathPolygons(regionPathData(region!) + regionPathData(region!, 4, 4)));
    expect(isFilled({ x: 5, y: 5 })).toBe(true);
    // In the hole of the first copy, under the moved wall of the second.
    expect(isFilled({ x: 12, y: 12 })).toBe(true);
    expect(isFilled({ x: 17, y: 17 })).toBe(false);
  });

  it("gives every connected set its own path", () => {
    expect(cellRegionPath(outlineOptions(["#.#"]))).toHaveLength(2);
    expect(cellRegionPath(outlineOptions(["#.#", "###"]))).toHaveLength(1);
  });

  it("keeps cells that touch only diagonally apart, with a cut of at most two units", () => {
    const wideCorner = { cornerAtVertex: () => ({ chamfer: 4, radius: 1 }) };
    const paths = cellRegionPath(outlineOptions(["#.", ".#"], wideCorner));
    expect(paths).toHaveLength(2);
    const isFilled = nonzeroFill(pathPolygons(paths.join("")));
    // The free corner of the first cell is cut, the corner at the contact is not.
    expect(isFilled({ x: 1, y: 1 })).toBe(false);
    expect(isFilled({ x: 10 - diagonalContactRadius / 2, y: 10 - diagonalContactRadius / 2 })).toBe(true);
    expect(isFilled({ x: 10 + diagonalContactRadius / 2, y: 10 + diagonalContactRadius / 2 })).toBe(true);
  });

  it("does not pinch a diagonal contact between cells that are connected elsewhere", () => {
    // The two cells at the lower right corner of the middle touch diagonally, and the ring
    // that passes there twice still encloses the middle as outside.
    const paths = cellRegionPath(outlineOptions(["###", "#.#", "##."]));
    expect(paths).toHaveLength(1);
    const isFilled = nonzeroFill(pathPolygons(paths[0]!));
    expect(isFilled({ x: 15, y: 15 })).toBe(false);
    expect(isFilled({ x: 25, y: 25 })).toBe(false);
    for (const [x, y] of [
      [5, 5],
      [25, 15],
      [15, 25],
    ])
      expect(isFilled({ x: x!, y: y! })).toBe(true);
  });

  it("cuts a corner straight where its vertex asks for a chamfer and rounds it otherwise", () => {
    const pathData = cellRegionPath(
      outlineOptions(["#"], {
        cornerAtVertex: (vertexX, vertexY) =>
          vertexX === 0 && vertexY === 0 ? { chamfer: 4, radius: 1 } : { chamfer: 0, radius: 2 },
      }),
    )[0]!;
    const isFilled = nonzeroFill(pathPolygons(pathData));
    expect(isFilled({ x: 1.8, y: 1.8 })).toBe(false);
    expect(isFilled({ x: 2.2, y: 2.2 })).toBe(true);
    expect(isFilled({ x: 9.3, y: 9.3 })).toBe(true);
    expect(isFilled({ x: 9.7, y: 9.7 })).toBe(false);
  });

  it("asks for the corner by vertex alone", () => {
    const asked = new Set<string>();
    cellRegionPath(
      outlineOptions(["##", "#."], {
        cornerAtVertex: (vertexX, vertexY) => {
          asked.add(`${vertexX},${vertexY}`);
          return squareCorner;
        },
      }),
    );
    expect([...asked].sort()).toEqual(["0,0", "0,2", "1,1", "1,2", "2,0", "2,1"]);
  });

  it("shrinks an outer ring and widens a hole by the inset", () => {
    const paths = cellRegionPath(outlineOptions(["###", "#.#", "###"], { insetAtEdge: () => 2 }));
    expect(pathPolygons(paths[0]!).map(signedArea)).toEqual([26 * 26, -14 * 14]);
  });

  it("runs off an edge with no inset and steps between two insets on one straight run", () => {
    const [pathData] = cellRegionPath(
      outlineOptions(["##", "##"], { insetAtEdge: (edge) => (edge.facing === "north" && edge.insideX === 1 ? 0 : 3) }),
    );
    const isFilled = nonzeroFill(pathPolygons(pathData!));
    expect(isFilled({ x: 13, y: 1 })).toBe(true);
    expect(isFilled({ x: 6, y: 1 })).toBe(false);
    expect(isFilled({ x: 6, y: 4 })).toBe(true);
    expect(isFilled({ x: 18, y: 5 })).toBe(false);
  });

  it("shrinks corners that need more room than the edge between them", () => {
    const [pathData] = cellRegionPath(outlineOptions(["#"], { cornerAtVertex: () => ({ chamfer: 0, radius: 9 }) }));
    const [polygon] = pathPolygons(pathData!);
    for (const { x, y } of polygon!) {
      expect(Math.min(x, y)).toBeGreaterThanOrEqual(0);
      expect(Math.max(x, y)).toBeLessThanOrEqual(10);
    }
    expect(signedArea(polygon!)).toBeGreaterThan(60);
  });
});

describe("outlineRuns", () => {
  it("collects consecutive pieces of one name and leaves out the unnamed ones", () => {
    const regions = traceCellRegions(outlineOptions(["##"]));
    const runs = outlineRuns(regions, (piece) => {
      if (!piece.edge) return null;
      return piece.edge.facing === "north" ? "top" : piece.edge.facing === "south" ? "bottom" : null;
    });
    expect(Object.fromEntries(runs)).toEqual({ top: "M0 0h20", bottom: "M20 10h-20" });
  });

  it("closes a ring that has one name all the way round", () => {
    const runs = outlineRuns(traceCellRegions(outlineOptions(["#"])), () => "edge");
    expect(runs.get("edge")).toBe("M0 0h10v10h-10v-10z");
  });

  it("does not split a run at the point where tracing began", () => {
    const runs = outlineRuns(traceCellRegions(outlineOptions(["#"])), (piece) => {
      const facings = piece.edge ? [piece.edge.facing] : [piece.corner!.before.facing, piece.corner!.after.facing];
      return facings.every((facing) => facing === "north" || facing === "west") ? "lit" : null;
    });
    expect(runs.get("lit")).toBe("M0 10v-10h10");
  });
});
