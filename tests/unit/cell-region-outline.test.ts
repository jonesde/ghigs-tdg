import { describe, expect, it } from "vitest";
import {
  type CellOutlineOptions,
  cellRegionPath,
  diagonalContactRadius,
  outlineRuns,
  regionPathData,
  shadowPathData,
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

describe("shadowPathData", () => {
  const noNotch = () => 0;

  it("darkens exactly what the set covers on its way to the south-east", () => {
    const shapes = [
      ["#"],
      ["####", "#..#", "#..#", "####"],
      ["##..", ".##.", "..##", "#..#"],
      ["#.#.#", "#####", "..#..", ".###.", "#...#"],
      ["#.#.", ".#.#", "#.#."],
    ];
    const jitters = [-0.6, 0, 0.6].flatMap((x) => [-0.6, 0, 0.6].map((y) => ({ x, y })));
    for (const rows of shapes) {
      for (const chamfer of [0, 3]) {
        const regions = traceCellRegions(outlineOptions(rows, { cornerAtVertex: () => ({ chamfer, radius: 1 }) }));
        const covers = nonzeroFill(regions.flatMap((region) => pathPolygons(regionPathData(region))));
        const isDark = nonzeroFill(regions.flatMap((region) => pathPolygons(shadowPathData(region, 4, noNotch))));
        const isOnTheWay = (x: number, y: number): boolean =>
          Array.from({ length: 41 }, (_, step) => step / 10).some((moved) => covers({ x: x - moved, y: y - moved }));
        let compared = 0;
        for (let x = -1.13; x < rows[0]!.length * 10 + 6; x += 0.9) {
          for (let y = -1.07; y < rows.length * 10 + 6; y += 0.9) {
            const expected = isOnTheWay(x, y);
            // The surface of the set hides its own shadow, and right at the border both answers are fine.
            if (covers({ x, y }) || jitters.some((jitter) => isOnTheWay(x + jitter.x, y + jitter.y) !== expected)) {
              continue;
            }
            compared++;
            if (isDark({ x, y }) !== expected) expect.fail(`${rows.join("/")}, cut ${chamfer}: ${x}, ${y}`);
          }
        }
        expect(compared).toBeGreaterThan(40);
      }
    }
  });

  it("starts at the full length where a wall runs off the board", () => {
    const [region] = traceCellRegions(outlineOptions(["#..", "...", "..."]));
    const isDark = nonzeroFill(pathPolygons(shadowPathData(region!, 4, noNotch)));
    for (const along of [0.1, 2, 9]) {
      expect(isDark({ x: 13.9, y: along })).toBe(true);
      expect(isDark({ x: along, y: 13.9 })).toBe(true);
    }
    expect(isDark({ x: 14.1, y: 2 })).toBe(false);
    expect(isDark({ x: 2, y: 14.1 })).toBe(false);
  });

  it("takes a square notch out of the corners that have one, whatever their rounding", () => {
    for (const radius of [1, 2, 4]) {
      const corners = { cornerAtVertex: () => ({ chamfer: 0, radius }) };
      const [region] = traceCellRegions(outlineOptions(["#"], corners));
      const pathData = shadowPathData(region!, 3, ({ before, after }) =>
        before.facing === "east" && after.facing === "south" ? 3 : 0,
      );
      const isDark = nonzeroFill(pathPolygons(pathData));
      expect(isDark({ x: 10.1, y: 10.1 })).toBe(false);
      expect(isDark({ x: 12.9, y: 12.9 })).toBe(false);
      expect(isDark({ x: 9.9, y: 12.9 })).toBe(true);
      expect(isDark({ x: 12.9, y: 9.9 })).toBe(true);
      expect(isDark({ x: 5, y: 5 })).toBe(true);
    }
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

  it("lets both ends of a run go straight on under its neighbors by the overrun of its name", () => {
    const rounded = { cornerAtVertex: () => ({ chamfer: 0, radius: 2 }) };
    const runs = outlineRuns(
      traceCellRegions(outlineOptions(["#"], rounded)),
      (piece) => (piece.edge ? piece.edge.facing : piece.corner!.before.facing === "north" ? "turn" : null),
      (name) => (name === "turn" ? 0 : 0.5),
    );
    expect(Object.fromEntries(runs)).toEqual({
      north: "M1.5 0h7",
      turn: "M8 0q2 0 2 2",
      east: "M10 1.5v7",
      south: "M8.5 10h-7",
      west: "M0 8.5v-7",
    });
  });

  it("does not split a run at the point where tracing began", () => {
    const runs = outlineRuns(traceCellRegions(outlineOptions(["#"])), (piece) => {
      const facings = piece.edge ? [piece.edge.facing] : [piece.corner!.before.facing, piece.corner!.after.facing];
      return facings.every((facing) => facing === "north" || facing === "west") ? "lit" : null;
    });
    expect(runs.get("lit")).toBe("M0 10v-10h10");
  });
});
