import type { RegionGroundMeta } from "@/render/themes/index.js";
import type { Grid } from "@/sim/grid/Grid.js";
import { cellHash } from "./cellHash.js";
import { type GroundMap, groundDecorationId, groundLevelAt, surfaceOfLevel } from "./groundMarkup.js";
import { SVG_NS, GRID_TILE_SIZE as TILE_SIZE } from "./types.js";

export interface DecoratedMap extends GroundMap {
  seed: number;
}

export interface GroundDecorationState {
  map: DecoratedMap | null;
  // Null until the run is mounted. Pass the raw grid: reading thousands of cells through the
  // store's proxy would subscribe the caller to every one of them.
  grid: Pick<Grid, "canBuild"> | null;
  ground: RegionGroundMeta;
  buildMode: boolean;
}

const cellsPerDecoration = 7;
const buildMarkPatternId = "ground-build-marks";
const buildMarkInset = 3;
const buildMarkLength = 5;

interface PlacedDecoration {
  tileX: number;
  tileY: number;
  element: SVGUseElement;
  shown: boolean;
}

// Corner marks of one tile. The dark line under the light one keeps them readable on snow.
export function buildMarkPatternMarkup(): string {
  const near = buildMarkInset;
  const far = TILE_SIZE - buildMarkInset;
  const corners =
    `M${near} ${near + buildMarkLength}V${near}h${buildMarkLength}` +
    `M${far - buildMarkLength} ${near}H${far}v${buildMarkLength}` +
    `M${far} ${far - buildMarkLength}V${far}h${-buildMarkLength}` +
    `M${near + buildMarkLength} ${far}H${near}v${-buildMarkLength}`;
  return (
    `<pattern id="${buildMarkPatternId}" patternUnits="userSpaceOnUse" width="${TILE_SIZE}" height="${TILE_SIZE}">` +
    `<path d="${corners}" fill="none" stroke="#000" stroke-opacity="0.2" stroke-width="2"/>` +
    `<path d="${corners}" fill="none" stroke="#fff" stroke-opacity="0.55" stroke-width="1"/></pattern>`
  );
}

// One rectangle per horizontal run of free cells, all in one path.
function buildableCellsPathData(map: DecoratedMap, grid: Pick<Grid, "canBuild">): string {
  let pathData = "";
  for (let tileY = 0; tileY < map.height; tileY++) {
    let runStart = -1;
    for (let tileX = 0; tileX <= map.width; tileX++) {
      const isFree = tileX < map.width && grid.canBuild(tileX, tileY);
      if (isFree && runStart < 0) runStart = tileX;
      if (isFree || runStart < 0) continue;
      const left = ((map.originTileX ?? 0) + runStart) * TILE_SIZE;
      const top = ((map.originTileY ?? 0) + tileY) * TILE_SIZE;
      const runWidth = (tileX - runStart) * TILE_SIZE;
      pathData += `M${left} ${top}h${runWidth}v${TILE_SIZE}h${-runWidth}z`;
      runStart = -1;
    }
  }
  return pathData;
}

// Props on free ground and the build-mode marks. Both follow the towers and sites on the
// board, which the ground markup never reads, so placing a tower does not rebuild the terrain.
export class GroundDecorationLayer {
  private decorationLayer: SVGGElement | null = null;
  private markPath: SVGPathElement | null = null;
  private decorations: PlacedDecoration[] = [];
  private decoratedMap: DecoratedMap | null = null;
  private decoratedGround: RegionGroundMeta | null = null;
  private markPathData = "";

  init(decorationLayer: SVGGElement, buildMarkLayer: SVGGElement): void {
    this.decorationLayer = decorationLayer;
    this.markPath = document.createElementNS(SVG_NS, "path");
    this.markPath.setAttribute("fill", `url(#${buildMarkPatternId}) none`);
    buildMarkLayer.appendChild(this.markPath);
  }

  sync({ map, grid, ground, buildMode }: GroundDecorationState): void {
    if (map !== this.decoratedMap || ground !== this.decoratedGround) this.placeDecorations(map, ground);
    for (const decoration of this.decorations) {
      const shown = grid?.canBuild(decoration.tileX, decoration.tileY) ?? false;
      if (shown === decoration.shown) continue;
      decoration.shown = shown;
      decoration.element.style.display = shown ? "" : "none";
    }
    const markPathData = buildMode && map && grid ? buildableCellsPathData(map, grid) : "";
    if (markPathData !== this.markPathData) this.markPath?.setAttribute("d", markPathData);
    this.markPathData = markPathData;
  }

  dispose(): void {
    this.removeDecorations();
    this.markPath?.remove();
    this.markPath = null;
    this.markPathData = "";
    this.decorationLayer = null;
    this.decoratedMap = null;
    this.decoratedGround = null;
  }

  private placeDecorations(map: DecoratedMap | null, ground: RegionGroundMeta): void {
    this.removeDecorations();
    this.decoratedMap = map;
    this.decoratedGround = ground;
    if (!map || !this.decorationLayer) return;
    const originTileX = map.originTileX ?? 0;
    const originTileY = map.originTileY ?? 0;
    for (let tileY = 0; tileY < map.height; tileY++) {
      for (let tileX = 0; tileX < map.width; tileX++) {
        const level = groundLevelAt(map, tileX, tileY);
        if (level < 0) continue;
        const surface = surfaceOfLevel(level);
        const artCount = ground.surfaces[surface].decorations.length;
        const hash = cellHash(map.seed, originTileX + tileX, originTileY + tileY);
        if (artCount === 0 || hash % cellsPerDecoration !== 0) continue;
        const artIndex = Math.floor(hash / cellsPerDecoration) % artCount;
        if (!ground.surfaces[surface].decorations[artIndex]) continue;
        const element = document.createElementNS(SVG_NS, "use");
        element.setAttribute("href", `#${groundDecorationId(map.regionId ?? 0, surface, artIndex)}`);
        element.setAttribute("x", String((originTileX + tileX) * TILE_SIZE));
        element.setAttribute("y", String((originTileY + tileY) * TILE_SIZE));
        element.setAttribute("width", String(TILE_SIZE));
        element.setAttribute("height", String(TILE_SIZE));
        element.style.display = "none";
        this.decorationLayer.appendChild(element);
        this.decorations.push({ tileX, tileY, element, shown: false });
      }
    }
  }

  private removeDecorations(): void {
    for (const decoration of this.decorations) decoration.element.remove();
    this.decorations = [];
  }
}
