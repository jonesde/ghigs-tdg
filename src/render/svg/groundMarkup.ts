import { contrastRatio, mixHexColors } from "@/render/themes/hexColor.js";
import { type RegionGroundMeta, TILE_KINDS, type TileKind } from "@/render/themes/index.js";
import { corridorWallInsetWorld } from "@/sim/navmesh/navmeshConfig.js";
import {
  type CellOutlineOptions,
  type CellRegion,
  diagonalContactRadius,
  type OutlinePiece,
  outlineRuns,
  regionPathData,
  traceCellRegions,
  type VertexCorner,
} from "./cellRegionOutline.js";
import { GRID_TILE_SIZE as TILE_SIZE } from "./types.js";

export interface GroundTile {
  type: "terrain" | "path" | "base" | "spawn" | "void";
  height: number;
}

export interface GroundMap {
  width: number;
  height: number;
  tiles: GroundTile[][];
  regionId?: number;
  originTileX?: number;
  originTileY?: number;
}

// For a region the theme does not have.
export const fallbackGround: RegionGroundMeta = {
  surfaces: {
    path: { fill: "#1a1f1a", detail: "", decorations: [] },
    terrain1: { fill: "#5d6b5d", detail: "", decorations: [] },
    terrain2: { fill: "#475347", detail: "", decorations: [] },
    terrain3: { fill: "#333d33", detail: "", decorations: [] },
    terrain4: { fill: "#222922", detail: "", decorations: [] },
  },
  tone: "",
  cliff: "#2a302a",
  rim: "#a9b5a9",
  track: "#1e241e",
  void: "#0b0d0b",
};

const outsideLevel = -1;
const walkableLevel = 0;
const highestLevel = 4;

const detailPatternSize = 180;
const tonePatternSize = 252;

// The straight cut enemies slide along at an inside corner of the corridor (corridorWalls.ts),
// so nobody walks over a drawn corner. Its two joints still fit twice on one 36-unit edge.
const pathCorner: VertexCorner = { chamfer: corridorWallInsetWorld(TILE_SIZE), radius: 4 };
const terrainCorner: VertexCorner = { chamfer: 0, radius: 7 };
const diagonalCorner: VertexCorner = { chamfer: 0, radius: diagonalContactRadius };
const squareCorner: VertexCorner = { chamfer: 0, radius: 0 };

const shadowStep = 2.5;
const shadowOpacity = 0.42;
const rimWidth = 0.9;
const boardEdgeWidth = 2.4;
// Covers the longest shadow and the widest bank that run over the edge of the board.
const voidMargin = 24;

// How far the lit bank usually lies between the cliff and the rim color.
const litBankShare = 0.45;
const litBankShares = Array.from({ length: 21 }, (_, step) => step / 20).sort(
  (first, second) => Math.abs(first - litBankShare) - Math.abs(second - litBankShare),
);
// Below this contrast to a surface beside it, a bank a few pixels wide disappears, and with it
// the width that tells a low step from a high one.
const lowestBankContrast = 1.3;

const trackInset = 7;
const trackBendRadius = 11;

function bankWidth(levelDifference: number): number {
  return 0.4 + 0.8 * levelDifference;
}

export function surfaceOfLevel(level: number): TileKind {
  return TILE_KINDS[level]!;
}

// Path, spawn, and base share level 0 and draw no edge between them. Void and everything
// beyond the board lie below them.
export function groundLevelAt(map: GroundMap, cellX: number, cellY: number): number {
  const tile = map.tiles[cellY]?.[cellX];
  if (!tile || tile.type === "void") return outsideLevel;
  if (tile.type !== "terrain") return walkableLevel;
  return Math.min(highestLevel, Math.max(1, tile.height));
}

// A height step or a path that reaches a straight board edge runs off it at full width.
function meetsStraightBorder(levels: readonly number[]): boolean {
  return levels.filter((level) => level === outsideLevel).length === 2;
}

// The levels of the four cells around a vertex decide its corner for every height level at
// once. A corner that differed between levels would let a higher level stick out past the
// ground that carries it.
export function groundVertexCorner(
  northwest: number,
  northeast: number,
  southwest: number,
  southeast: number,
): VertexCorner {
  const touchesDiagonally =
    Math.min(northwest, southeast) > Math.max(northeast, southwest) ||
    Math.min(northeast, southwest) > Math.max(northwest, southeast);
  if (touchesDiagonally) return diagonalCorner;
  const levels = [northwest, northeast, southwest, southeast];
  if (meetsStraightBorder(levels)) return squareCorner;
  return levels.filter((level) => level !== walkableLevel).length === 1 ? pathCorner : terrainCorner;
}

function vertexLevels(map: GroundMap, vertexX: number, vertexY: number): [number, number, number, number] {
  return [
    groundLevelAt(map, vertexX - 1, vertexY - 1),
    groundLevelAt(map, vertexX, vertexY - 1),
    groundLevelAt(map, vertexX - 1, vertexY),
    groundLevelAt(map, vertexX, vertexY),
  ];
}

function groundOutline(map: GroundMap): Omit<CellOutlineOptions, "includesCell"> {
  return {
    width: map.width,
    height: map.height,
    tileSize: TILE_SIZE,
    originX: (map.originTileX ?? 0) * TILE_SIZE,
    originY: (map.originTileY ?? 0) * TILE_SIZE,
    cornerAtVertex: (vertexX, vertexY) => groundVertexCorner(...vertexLevels(map, vertexX, vertexY)),
  };
}

// The cells at one height level or above it, for every level from 0 (the whole board) to 4.
export function groundLevelRegions(map: GroundMap, inset = 0): CellRegion[][] {
  return TILE_KINDS.map((_, level) =>
    traceCellRegions({
      ...groundOutline(map),
      includesCell: (cellX, cellY) => groundLevelAt(map, cellX, cellY) >= level,
      insetAtEdge: () => inset,
    }),
  );
}

// The worn middle of the path. It keeps its distance from terrain and runs off the board
// where the path does.
export function trackRegions(map: GroundMap): CellRegion[] {
  return traceCellRegions({
    ...groundOutline(map),
    includesCell: (cellX, cellY) => groundLevelAt(map, cellX, cellY) === walkableLevel,
    cornerAtVertex: (vertexX, vertexY) => {
      const levels = vertexLevels(map, vertexX, vertexY);
      if (meetsStraightBorder(levels)) return squareCorner;
      // Around a terrain corner the cut moves out with the inset and gets longer.
      return levels.filter((level) => level === walkableLevel).length === 3
        ? { chamfer: pathCorner.chamfer + trackInset * (2 - Math.SQRT2), radius: pathCorner.radius }
        : { chamfer: 0, radius: trackBendRadius };
    },
    insetAtEdge: (edge) => (groundLevelAt(map, edge.outsideX, edge.outsideY) === outsideLevel ? 0 : trackInset),
  });
}

export function groundPatternId(regionId: number, surface: TileKind | "tone"): string {
  return `ground-r${regionId}-${surface}`;
}

export function groundDecorationId(regionId: number, surface: TileKind, decorationIndex: number): string {
  return `ground-r${regionId}-${surface}-decoration-${decorationIndex}`;
}

function artContent(svgText: string): string {
  return svgText.replace(/^\s*<svg[^>]*>/, "").replace(/<\/svg>\s*$/, "");
}

function patternMarkup(patternId: string, size: number, art: string): string {
  if (!art) return "";
  return (
    `<pattern id="${patternId}" patternUnits="userSpaceOnUse" width="${size}" height="${size}">` +
    `${artContent(art)}</pattern>`
  );
}

// Patterns and decoration symbols of one region. Pattern units are world coordinates, which
// stay put when a progressive board grows, so the texture does not slide.
export function groundDefsMarkup(ground: RegionGroundMeta, regionId: number): string {
  const parts = TILE_KINDS.map((surface) =>
    patternMarkup(groundPatternId(regionId, surface), detailPatternSize, ground.surfaces[surface].detail),
  );
  parts.push(patternMarkup(groundPatternId(regionId, "tone"), tonePatternSize, ground.tone));
  for (const surface of TILE_KINDS) {
    for (const [index, art] of ground.surfaces[surface].decorations.entries()) {
      if (!art) continue;
      const symbolId = groundDecorationId(regionId, surface, index);
      parts.push(`<symbol id="${symbolId}" viewBox="0 0 36 36">${artContent(art)}</symbol>`);
    }
  }
  return parts.join("");
}

function filledPath(layer: string, pathData: string, paint: string): string {
  return pathData ? `<path data-ground="${layer}" d="${pathData}" ${paint}/>` : "";
}

function strokedPath(layer: string, pathData: string | undefined, paint: string): string {
  return pathData ? `<path data-ground="${layer}" d="${pathData}" fill="none" ${paint}/>` : "";
}

function joinedPathData(regions: readonly CellRegion[]): string {
  return regions.map((region) => regionPathData(region)).join("");
}

type Shading = "lit" | "side" | "shaded";

// Light comes from the north-west. The two corners that face across the light are neither.
function pieceShading(piece: OutlinePiece): Shading {
  const facings = piece.edge ? [piece.edge.facing] : [piece.corner!.before.facing, piece.corner!.after.facing];
  const litFacings = facings.filter((facing) => facing === "north" || facing === "west");
  if (litFacings.length === facings.length) return "lit";
  return litFacings.length === 0 ? "shaded" : "side";
}

// Four terrain fills leave no single color between cliff and rim that differs from all of them, so
// each pair of surfaces gets the nearest one that differs from both, and from the shaded bank.
function litBankColor(ground: RegionGroundMeta, lowerLevel: number, upperLevel: number, shadedColor: string): string {
  const { fill: lowerFill } = ground.surfaces[surfaceOfLevel(lowerLevel)];
  const { fill: upperFill } = ground.surfaces[surfaceOfLevel(upperLevel)];
  const colors = litBankShares.map((share) => mixHexColors(ground.cliff, ground.rim, share));
  const standsOut = (color: string): boolean =>
    [lowerFill, upperFill, shadedColor].every((other) => contrastRatio(color, other) >= lowestBankContrast);
  return colors.find(standsOut) ?? colors[0]!;
}

function everyShading(paintOf: (shading: Shading) => string): string {
  return (["side", "shaded", "lit"] as const).map(paintOf).join("");
}

export function groundMarkup(map: GroundMap, ground: RegionGroundMeta): string {
  const regionId = map.regionId ?? 0;
  const regions = groundLevelRegions(map);
  const levelAt = (cellX: number, cellY: number): number => groundLevelAt(map, cellX, cellY);
  const bankColors: Record<Shading, string> = {
    lit: mixHexColors(ground.cliff, ground.rim, litBankShare),
    side: mixHexColors(ground.cliff, ground.rim, 0.15),
    shaded: mixHexColors(ground.cliff, "#000000", 0.2),
  };

  // The shadow and the banks a surface receives end with it. Without the clip they would lie on
  // the lower ground beside it as well, on top of the shadow that ground has already.
  const clippedToLevel = (level: number, surfacePathData: string, content: string): string => {
    if (level === walkableLevel || !content) return content;
    const clipId = `ground-r${regionId}-${surfaceOfLevel(level)}-area`;
    return (
      `<clipPath id="${clipId}"><path d="${surfacePathData}"/></clipPath>` +
      `<g clip-path="url(#${clipId})">${content}</g>`
    );
  };

  // The highest of the lower surfaces an outline piece borders is the one it stands on.
  const lowerLevelAt = (piece: OutlinePiece): number => {
    if (piece.edge) return levelAt(piece.edge.outsideX, piece.edge.outsideY);
    const { before, after } = piece.corner!;
    return Math.max(levelAt(before.outsideX, before.outsideY), levelAt(after.outsideX, after.outsideY));
  };

  // One path for all higher levels, so overlapping shadows do not add up. The length follows
  // the drop. A connected set that nowhere borders the receiving level is left out.
  const shadowPathData = (receivingLevel: number): string => {
    let pathData = "";
    for (let level = receivingLevel + 1; level <= highestLevel; level++) {
      const offset = (level - receivingLevel) * shadowStep;
      for (const region of regions[level]!) {
        const bordersReceiver = region.rings.some((ring) =>
          ring.some((piece) => {
            if (piece.edge) return lowerLevelAt(piece) === receivingLevel;
            const { before, after, convex } = piece.corner!;
            if (!convex) return false;
            const diagonalX = before.outsideX + after.outsideX - before.insideX;
            const diagonalY = before.outsideY + after.outsideY - before.insideY;
            return levelAt(diagonalX, diagonalY) === receivingLevel;
          }),
        );
        if (bordersReceiver) pathData += regionPathData(region, offset, offset);
      }
    }
    return pathData;
  };

  // Strokes along the outline of each higher level. The next surface covers their inner half,
  // and where several levels share an edge the highest one is the widest.
  const bankMarkup = (receivingLevel: number): string => {
    let markup = "";
    for (let level = receivingLevel + 1; level <= highestLevel; level++) {
      const runs = outlineRuns(regions[level]!, (piece) =>
        lowerLevelAt(piece) === receivingLevel ? pieceShading(piece) : null,
      );
      const strokeWidth = Number((bankWidth(level - receivingLevel) * 2).toFixed(2));
      const colors = { ...bankColors, lit: litBankColor(ground, receivingLevel, level, bankColors.shaded) };
      markup += everyShading((shading) =>
        strokedPath(
          "bank",
          runs.get(shading),
          `stroke="${colors[shading]}" stroke-width="${strokeWidth}" stroke-linecap="round"`,
        ),
      );
    }
    return markup;
  };

  // The lowest of the cells an outline piece belongs to. A higher level on the same outline has
  // its own rim, so only the topmost one draws.
  const insideLevelAt = (piece: OutlinePiece): number => {
    if (piece.edge) return levelAt(piece.edge.insideX, piece.edge.insideY);
    const { before, after, convex } = piece.corner!;
    const beforeLevel = levelAt(before.insideX, before.insideY);
    if (convex) return beforeLevel;
    const middleX = before.insideX + after.insideX - before.outsideX;
    const middleY = before.insideY + after.insideY - before.outsideY;
    return Math.min(beforeLevel, levelAt(after.insideX, after.insideY), levelAt(middleX, middleY));
  };

  // Moving the outline in by half the stroke keeps the whole stroke inside its level.
  const rimRegions = groundLevelRegions(map, rimWidth / 2);
  const rimMarkup = (level: number): string => {
    const runs = outlineRuns(rimRegions[level]!, (piece) =>
      insideLevelAt(piece) === level && lowerLevelAt(piece) !== outsideLevel ? pieceShading(piece) : null,
    );
    const opacities: Record<Shading, number> = { lit: 0.75, side: 0.45, shaded: 0.25 };
    return everyShading((shading) =>
      strokedPath(
        "rim",
        runs.get(shading),
        `stroke="${ground.rim}" stroke-opacity="${opacities[shading]}" stroke-width="${rimWidth}"`,
      ),
    );
  };

  let markup = "";
  for (let level = 0; level <= highestLevel; level++) {
    const surface = surfaceOfLevel(level);
    const { fill, detail } = ground.surfaces[surface];
    const surfacePathData = joinedPathData(regions[level]!);
    markup += filledPath(surface, surfacePathData, `fill="${fill}"`);
    if (level === walkableLevel) {
      const trackPaint = `fill="${ground.track}" stroke="${ground.track}" stroke-width="3" stroke-opacity="0.45"`;
      markup += filledPath("track", joinedPathData(trackRegions(map)), trackPaint);
    }
    if (detail) {
      const pattern = `fill="url(#${groundPatternId(regionId, surface)}) ${fill}"`;
      markup += filledPath(`${surface}-detail`, surfacePathData, pattern);
    }
    const shadow = filledPath("shadow", shadowPathData(level), `fill="#000" fill-opacity="${shadowOpacity}"`);
    markup += clippedToLevel(level, surfacePathData, shadow + bankMarkup(level));
    if (level > walkableLevel) markup += rimMarkup(level);
  }

  const boardPathData = joinedPathData(regions[walkableLevel]!);
  if (ground.tone) {
    markup += filledPath("tone", boardPathData, `fill="url(#${groundPatternId(regionId, "tone")}) none"`);
  }
  const boardEdgeRuns = outlineRuns(
    traceCellRegions({
      ...groundOutline(map),
      includesCell: (cellX, cellY) => levelAt(cellX, cellY) !== outsideLevel,
      insetAtEdge: () => boardEdgeWidth / 2,
    }),
    pieceShading,
  );
  markup += everyShading((shading) =>
    strokedPath(
      "board-edge",
      boardEdgeRuns.get(shading),
      `stroke="${bankColors[shading]}" stroke-width="${boardEdgeWidth}"`,
    ),
  );

  // Cuts off what runs over the board outline. One fill does for all layers, where a clip path
  // would have to go around each of them.
  const { originX, originY } = groundOutline(map);
  const coverWidth = map.width * TILE_SIZE + voidMargin * 2;
  const coverHeight = map.height * TILE_SIZE + voidMargin * 2;
  const coverFrame = `M${originX - voidMargin} ${originY - voidMargin}h${coverWidth}v${coverHeight}h${-coverWidth}z`;
  const coverPathData = `${coverFrame}${boardPathData}`;
  return markup + filledPath("void", coverPathData, `fill="${ground.void}" fill-rule="evenodd"`);
}
