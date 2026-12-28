import { contrastRatio, mixHexColors } from "@/render/themes/hexColor.js";
import { type RegionGroundMeta, TILE_KINDS, type TileKind } from "@/render/themes/index.js";
import { corridorWallInsetWorld } from "@/sim/navmesh/navmeshConfig.js";
import {
  type CellOutlineOptions,
  type CellRegion,
  diagonalContactRadius,
  isLitEdge,
  type OutlineCorner,
  type OutlinePiece,
  outlineRuns,
  regionPathData,
  shadowPathData,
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
const shadowOpacity = 0.48;
const rimWidth = 0.9;
const shadedRimOpacity = 0.25;
const litRimOpacity = 0.75;
const boardEdgeWidth = 2.4;
// Covers the longest shadow and the widest bank that run over the edge of the board.
const voidMargin = 24;

// How far a lit or a shaded stroke runs on under the corner between them. Without it the ground
// would show through where the two antialiased ends meet.
const strokeOverrun = 0.5;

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
export function groundLevelRegions(map: GroundMap): CellRegion[][] {
  return TILE_KINDS.map((_, level) =>
    traceCellRegions({
      ...groundOutline(map),
      includesCell: (cellX, cellY) => groundLevelAt(map, cellX, cellY) >= level,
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

interface StrokeTone {
  color: string;
  opacity: number;
}

// A stroke along an outline, of which other layers hide one half.
interface LitStroke {
  visibleWidth: number;
  // Which side of the outline shows, seen from the outlined surface.
  visibleSide: "inner" | "outer";
  // From 0 for the shaded side to 1 for the lit one.
  toneAt(lightShare: number): StrokeTone;
}

// Draws strokes around surfaces that are lit from the north-west. North and west sides have one
// tone, south and east sides another, and around a corner between the two the light turns with
// the direction. Every such corner lies on a grid vertex, and the light changes along the same
// diagonal on all of them, so a gradient in a tile that repeats from vertex to vertex colors all
// corners of one shape with one path.
class LitStrokePainter {
  private turnIds = new Map<string, string>();
  private patterns = "";

  constructor(private regionId: number) {}

  strokeMarkup(
    layer: string,
    regions: readonly CellRegion[],
    includesPiece: (piece: OutlinePiece) => boolean,
    stroke: LitStroke,
  ): string {
    const turnPaints = new Map<string, string>();
    const runNameOf = (piece: OutlinePiece): string | null => {
      if (!includesPiece(piece)) return null;
      const startsLit = isLitEdge(piece.edge ?? piece.corner!.before);
      const endsLit = isLitEdge(piece.edge ?? piece.corner!.after);
      if (startsLit === endsLit) return startsLit ? "lit" : "shaded";
      const { convex, shape } = piece.corner!;
      const name = `${convex} ${shape.chamfer} ${shape.radius}`;
      if (!turnPaints.has(name)) turnPaints.set(name, this.turnPaint(piece.corner!, stroke));
      return name;
    };
    // Overlapping transparent strokes would add up.
    const isOpaque = stroke.toneAt(0).opacity === 1 && stroke.toneAt(1).opacity === 1;
    const runs = outlineRuns(regions, runNameOf, (name) => (isOpaque && !turnPaints.has(name) ? strokeOverrun : 0));
    const solidPaint = (lightShare: number): string => {
      const { color, opacity } = stroke.toneAt(lightShare);
      return `stroke="${color}"${opacity === 1 ? "" : ` stroke-opacity="${opacity}"`}`;
    };
    const width = `stroke-width="${Number((stroke.visibleWidth * 2).toFixed(2))}"`;
    return [
      strokedPath(layer, runs.get("shaded"), `${solidPaint(0)} ${width}`),
      strokedPath(layer, runs.get("lit"), `${solidPaint(1)} ${width}`),
      ...[...turnPaints].map(([name, paint]) => strokedPath(layer, runs.get(name), `stroke="${paint}" ${width}`)),
    ].join("");
  }

  patternMarkup(): string {
    return this.patterns;
  }

  private turnPaint({ convex, shape }: OutlineCorner, stroke: LitStroke): string {
    // Positions are sums of x and y from the vertex. On the inside of the curve a stroke reaches
    // closer to the middle of the corner than the outline does, and at the joint its whole width
    // has to have the tone of the straight edge.
    const showsInsideOfCurve = convex === (stroke.visibleSide === "inner");
    const end = Math.max(0.5, shape.chamfer + shape.radius - (showsInsideOfCurve ? stroke.visibleWidth : 0));
    const cutEnd = Math.max(0, shape.chamfer - shape.radius * Math.SQRT2);
    const stops = [
      [0, 0],
      ...(cutEnd > 0
        ? [
            [(end - cutEnd) / (2 * end), 0.5],
            [(end + cutEnd) / (2 * end), 0.5],
          ]
        : []),
      [1, 1],
    ].map(([offset, turned]) => {
      const { color, opacity } = stroke.toneAt(convex ? 1 - turned! : turned!);
      const opacityAttribute = opacity === 1 ? "" : ` stop-opacity="${opacity}"`;
      return `<stop offset="${Number(offset!.toFixed(3))}" stop-color="${color}"${opacityAttribute}/>`;
    });
    // The content of a tile starts at its top left corner, half a tile before the vertex.
    const [from, to] = [-end / 2, end / 2].map((position) => Number((TILE_SIZE / 2 + position).toFixed(2)));
    const gradient = `x1="${from}" y1="${from}" x2="${to}" y2="${to}">${stops.join("")}`;
    let turnId = this.turnIds.get(gradient);
    if (!turnId) {
      turnId = `ground-r${this.regionId}-turn-${this.turnIds.size}`;
      this.turnIds.set(gradient, turnId);
      const tileStart = -TILE_SIZE / 2;
      this.patterns +=
        `<linearGradient id="${turnId}-light" gradientUnits="userSpaceOnUse" ${gradient}</linearGradient>` +
        `<pattern id="${turnId}" patternUnits="userSpaceOnUse" x="${tileStart}" y="${tileStart}" ` +
        `width="${TILE_SIZE}" height="${TILE_SIZE}">` +
        `<path d="M0 0h${TILE_SIZE}v${TILE_SIZE}h${-TILE_SIZE}z" fill="url(#${turnId}-light)"/></pattern>`;
    }
    return `url(#${turnId}) ${stroke.toneAt(0.5).color}`;
  }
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

// The levels that receive a bank from one piece of the outline of `level`. The bank and the rim of
// a wall belong to its topmost level. The levels below share the outline and would repeat them.
function bankReceivers(map: GroundMap, piece: OutlinePiece, level: number): number[] {
  if (piece.corner) {
    const { before, after, convex } = piece.corner;
    const insideLevels = [groundLevelAt(map, before.insideX, before.insideY)];
    if (!convex) {
      const middleX = before.insideX + after.insideX - before.outsideX;
      const middleY = before.insideY + after.insideY - before.outsideY;
      insideLevels.push(groundLevelAt(map, after.insideX, after.insideY), groundLevelAt(map, middleX, middleY));
    }
    if (Math.min(...insideLevels) !== level) return [];
    // Where the ground below changes at the corner, both banks follow the curve. Each one then
    // leaves its own ground gradually and narrows to nothing instead of being cut off.
    const receivers = [before, after].map((edge) => groundLevelAt(map, edge.outsideX, edge.outsideY));
    return receivers.filter((receivingLevel) => receivingLevel !== outsideLevel);
  }
  const { insideX, insideY, outsideX, outsideY } = piece.edge!;
  const upperLevel = groundLevelAt(map, insideX, insideY);
  const lowerLevel = groundLevelAt(map, outsideX, outsideY);
  const receivers = upperLevel === level && lowerLevel !== outsideLevel ? [lowerLevel] : [];
  // Where the wall or the ground before it changes its height at an end of this edge, the
  // rounded corner of the lower wall or of the higher ground reaches along the edge.
  for (const side of [-1, 1]) {
    const stepX = (outsideY - insideY) * side;
    const stepY = (outsideX - insideX) * side;
    const sharedWall = Math.min(upperLevel, groundLevelAt(map, insideX + stepX, insideY + stepY));
    if (sharedWall !== level) continue;
    const sharedGround = Math.max(lowerLevel, groundLevelAt(map, outsideX + stepX, outsideY + stepY));
    if (sharedGround !== outsideLevel && sharedGround < sharedWall) receivers.push(sharedGround);
  }
  return receivers;
}

export function groundMarkup(map: GroundMap, ground: RegionGroundMeta): string {
  const regionId = map.regionId ?? 0;
  const regions = groundLevelRegions(map);
  const levelAt = (cellX: number, cellY: number): number => groundLevelAt(map, cellX, cellY);
  const shadedBankColor = mixHexColors(ground.cliff, "#000000", 0.2);
  // Black turns gray on sand and snow. The dark tone of the region's own cliffs keeps the hue.
  const shadowColor = mixHexColors(ground.cliff, "#000000", 0.6);
  const painter = new LitStrokePainter(regionId);

  // The shadow and the banks a surface receives end with it, and so does its rim. Without the
  // clip they would lie on the lower ground beside it as well, on top of the shadow that ground
  // has already.
  const clippedToLevel = (level: number, surfacePathData: string, content: string): string => {
    if (level === walkableLevel || !content) return content;
    const clipId = `ground-r${regionId}-${surfaceOfLevel(level)}-area`;
    return (
      `<clipPath id="${clipId}"><path d="${surfacePathData}"/></clipPath>` +
      `<g clip-path="url(#${clipId})">${content}</g>`
    );
  };

  // One path for all higher levels, so overlapping shadows do not add up. The length follows
  // the drop. A connected set that nowhere borders the receiving level is left out.
  const receivedShadowPathData = (receivingLevel: number): string => {
    let pathData = "";
    for (let level = receivingLevel + 1; level <= highestLevel; level++) {
      const offset = (level - receivingLevel) * shadowStep;
      // A cell that touches the receiving level only at its south-east corner point would lay a
      // dark square there. The notch takes out exactly that square.
      const notchSizeAt = ({ before, after, convex }: OutlineCorner): number => {
        if (!convex || before.facing !== "east" || after.facing !== "south") return 0;
        const touchesAtPoint =
          levelAt(before.outsideX, after.outsideY) === receivingLevel &&
          levelAt(before.outsideX, before.outsideY) !== receivingLevel &&
          levelAt(after.outsideX, after.outsideY) !== receivingLevel;
        return touchesAtPoint ? offset : 0;
      };
      for (const region of regions[level]!) {
        const bordersReceiver = region.rings.some((ring) =>
          ring.some(({ edge }) => edge && levelAt(edge.outsideX, edge.outsideY) === receivingLevel),
        );
        if (bordersReceiver) pathData += shadowPathData(region, offset, notchSizeAt);
      }
    }
    return pathData;
  };

  // Strokes along the outline of each higher level. The next surface covers their inner half.
  const bankMarkup = (receivingLevel: number): string => {
    let markup = "";
    for (let level = receivingLevel + 1; level <= highestLevel; level++) {
      const isReceived = (piece: OutlinePiece): boolean => bankReceivers(map, piece, level).includes(receivingLevel);
      const litColor = litBankColor(ground, receivingLevel, level, shadedBankColor);
      markup += painter.strokeMarkup("bank", regions[level]!, isReceived, {
        visibleWidth: bankWidth(level - receivingLevel),
        visibleSide: "outer",
        toneAt: (lightShare) => ({ color: mixHexColors(shadedBankColor, litColor, lightShare), opacity: 1 }),
      });
    }
    return markup;
  };

  const rimMarkup = (level: number): string =>
    painter.strokeMarkup("rim", regions[level]!, (piece) => bankReceivers(map, piece, level).length > 0, {
      visibleWidth: rimWidth,
      visibleSide: "inner",
      toneAt: (lightShare) => ({
        color: ground.rim,
        opacity: shadedRimOpacity + (litRimOpacity - shadedRimOpacity) * lightShare,
      }),
    });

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
    const shadow = filledPath(
      "shadow",
      receivedShadowPathData(level),
      `fill="${shadowColor}" fill-opacity="${shadowOpacity}"`,
    );
    const rim = level > walkableLevel ? rimMarkup(level) : "";
    markup += clippedToLevel(level, surfacePathData, shadow + bankMarkup(level) + rim);
  }

  const boardPathData = joinedPathData(regions[walkableLevel]!);
  if (ground.tone) {
    markup += filledPath("tone", boardPathData, `fill="url(#${groundPatternId(regionId, "tone")}) none"`);
  }
  const litEdgeColor = mixHexColors(ground.cliff, ground.rim, litBankShare);
  markup += painter.strokeMarkup("board-edge", regions[walkableLevel]!, () => true, {
    visibleWidth: boardEdgeWidth,
    visibleSide: "inner",
    toneAt: (lightShare) => ({ color: mixHexColors(shadedBankColor, litEdgeColor, lightShare), opacity: 1 }),
  });

  // Cuts off what runs over the board outline. One fill does for all layers, where a clip path
  // would have to go around each of them.
  const { originX, originY } = groundOutline(map);
  const coverWidth = map.width * TILE_SIZE + voidMargin * 2;
  const coverHeight = map.height * TILE_SIZE + voidMargin * 2;
  const coverFrame = `M${originX - voidMargin} ${originY - voidMargin}h${coverWidth}v${coverHeight}h${-coverWidth}z`;
  const coverPathData = `${coverFrame}${boardPathData}`;
  return (
    painter.patternMarkup() + markup + filledPath("void", coverPathData, `fill="${ground.void}" fill-rule="evenodd"`)
  );
}
