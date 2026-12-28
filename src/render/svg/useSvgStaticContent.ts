import { computed, toRaw } from "vue";
import type { MapThemeAnimation, MapThemeData } from "@/render/themes/index.js";
import { towerPortraitContent } from "@/render/themes/towerPortrait.js";
import type { Grid } from "@/sim/grid/Grid.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { buildMarkPatternMarkup, type DecoratedMap } from "./GroundDecorationLayer.js";
import { fallbackGround, groundDefsMarkup, groundMarkup } from "./groundMarkup.js";
import { GRID_TILE_SIZE as TILE_SIZE } from "./types.js";

interface BaseSvgParams {
  x: number;
  y: number;
  size: number;
  regionId?: number;
}

function renderBaseSvg(params: BaseSvgParams): string {
  const { x, y, size } = params;
  const padding = size * 0.15;
  const cornerR = size * 0.6;
  const width = size * 2.7;
  const height = size * 2.7;
  const centerX = x + padding + width / 2;
  const centerY = y + padding + height / 2;

  const mainPath = [
    `M${x + padding + cornerR},${y + padding}`,
    `L${x + padding + width - cornerR},${y + padding}`,
    `A${cornerR},${cornerR} 0 0 1 ${x + padding + width},${y + padding + cornerR}`,
    `L${x + padding + width},${y + padding + height - cornerR}`,
    `A${cornerR},${cornerR} 0 0 1 ${x + padding + width - cornerR},${y + padding + height}`,
    `L${x + padding + cornerR},${y + padding + height}`,
    `A${cornerR},${cornerR} 0 0 1 ${x + padding},${y + padding + height - cornerR}`,
    `L${x + padding},${y + padding + cornerR}`,
    `A${cornerR},${cornerR} 0 0 1 ${x + padding + cornerR},${y + padding}`,
    "Z",
  ].join(" ");

  const innerStrokePath = [
    `M${x + padding + cornerR + 3},${y + padding + 4}`,
    `L${x + padding + width - cornerR - 3},${y + padding + 4}`,
    `A${cornerR - 6},${cornerR - 6} 0 0 1 ${x + padding + width - 3},${y + padding + cornerR + 3}`,
    `L${x + padding + width - 3},${y + padding + height - cornerR - 3}`,
    `A${cornerR - 6},${cornerR - 6} 0 0 1 ${x + padding + width - cornerR - 3},${y + padding + height - 3}`,
    `L${x + padding + cornerR + 3},${y + padding + height - 3}`,
    `A${cornerR - 6},${cornerR - 6} 0 0 1 ${x + padding + 3},${y + padding + height - cornerR - 3}`,
    `L${x + padding + 3},${y + padding + cornerR + 3}`,
    `A${cornerR - 6},${cornerR - 6} 0 0 1 ${x + padding + cornerR + 3},${y + padding + 3}`,
    "Z",
  ].join(" ");

  const gemSize = size * 0.12;
  const gems: [number, number][] = [
    [x + padding + cornerR + 2, y + padding + cornerR + 2],
    [x + padding + width - cornerR - 2, y + padding + cornerR + 2],
    [x + padding + cornerR + 2, y + padding + height - cornerR - 2],
    [x + padding + width - cornerR - 2, y + padding + height - cornerR - 2],
  ];

  const gemCircles = gems
    .map(([gemX, gemY]) => {
      const highlightR = gemSize * 0.4;
      const highlightX = gemX - gemSize * 0.25;
      const highlightY = gemY - gemSize * 0.25;
      return (
        `<circle cx="${gemX}" cy="${gemY}" r="${gemSize}" fill="var(--color-gem)" stroke="var(--color-gem)" stroke-opacity="0.6" stroke-width="1"/>` +
        `<circle cx="${highlightX}" cy="${highlightY}" r="${highlightR}" fill="rgba(255,255,255,0.5)"/>`
      );
    })
    .join("\n      ");

  const emblemR = size * 0.55;
  const hexPointsMain: string[] = [];
  for (let i = 0; i < 6; i++) {
    const angle = (i * Math.PI) / 3 - Math.PI / 6;
    const emblemX = centerX + Math.cos(angle) * emblemR;
    const emblemY = centerY + Math.sin(angle) * emblemR;
    hexPointsMain.push(`${emblemX},${emblemY}`);
  }

  const innerR = emblemR * 0.55;
  const hexPointsInner: string[] = [];
  for (let i = 0; i < 6; i++) {
    const angle = (i * Math.PI) / 3;
    const emblemX = centerX + Math.cos(angle) * innerR;
    const emblemY = centerY + Math.sin(angle) * innerR;
    hexPointsInner.push(`${emblemX},${emblemY}`);
  }

  const highlightR = innerR * 0.35;
  const highlightX = centerX - innerR * 0.15;
  const highlightY = centerY - innerR * 0.15;

  return (
    `<g id="base-structure">` +
    `<path d="${mainPath}" fill="url(#base-gradient)" stroke="var(--color-accent)" stroke-width="2.5"/>` +
    `<path d="${innerStrokePath}" fill="none" stroke="var(--color-accent)" stroke-opacity="0.3" stroke-width="1"/>` +
    gemCircles +
    `<polygon points="${hexPointsMain.join(" ")}" fill="var(--color-accent-soft)" stroke="var(--color-accent)" stroke-width="1.5"/>` +
    `<polygon points="${hexPointsInner.join(" ")}" fill="var(--color-accent)"/>` +
    `<circle cx="${highlightX}" cy="${highlightY}" r="${highlightR}" fill="rgba(255,255,255,0.45)"/>` +
    `</g>`
  );
}

export interface BoardMap extends DecoratedMap {
  base: { x: number; y: number } | null;
}

function stripSvgWrapper(svgText: string): string {
  const openTagMatch = svgText.match(/^<svg[^>]*>/);
  const closeTagMatch = svgText.match(/<\/svg>\s*$/);
  if (openTagMatch && closeTagMatch) {
    return svgText.slice(openTagMatch[0].length, svgText.length - closeTagMatch[0].length);
  }
  return svgText;
}

function symbolMarkup(symbolId: string, viewBox: string, art: string): string {
  return `<symbol id="${symbolId}" viewBox="${viewBox}">${stripSvgWrapper(art)}</symbol>`;
}

function frameSymbols(
  symbolPrefix: string,
  viewBox: string,
  animation: MapThemeAnimation | null | undefined,
): string[] {
  const frames = animation?.referenceImages ?? [];
  return frames.map((frame, frameIndex) => symbolMarkup(`${symbolPrefix}${frameIndex}`, viewBox, frame.svg));
}

const enemyViewBox = "-1 -1 2 2";
const turretViewBox = "-16 -16 32 32";
const tileViewBox = "0 0 36 36";

// The moving parts of towers and enemies. Only the SVG entity managers draw them, and they are
// most of a theme, so a run on the WebGL renderer keeps them out of the page.
function unitSymbols(theme: MapThemeData): string {
  const symbolParts: string[] = [];
  for (const [typeId, enemyVisual] of Object.entries(theme.enemies)) {
    symbolParts.push(...frameSymbols(`enemy-${typeId}-f`, enemyViewBox, enemyVisual.walking));
    symbolParts.push(...frameSymbols(`enemy-${typeId}-attack-f`, enemyViewBox, enemyVisual.attack));
  }
  for (const [typeId, towerVisual] of Object.entries(theme.towers)) {
    if (towerVisual.mount) symbolParts.push(symbolMarkup(`tower-${typeId}-mount`, tileViewBox, towerVisual.mount));
    symbolParts.push(...frameSymbols(`tower-${typeId}-f`, turretViewBox, towerVisual.animation));
  }
  return symbolParts.join("\n");
}

// Tower pictures of the build preview, spawns, and map sites, which both renderers use.
function boardSymbols(theme: MapThemeData): string {
  const symbolParts: string[] = [];
  for (const [typeId, towerVisual] of Object.entries(theme.towers)) {
    const portrait = towerPortraitContent(towerVisual);
    if (portrait) symbolParts.push(symbolMarkup(`tower-${typeId}-portrait`, tileViewBox, portrait));
  }

  const spawnFallback = `<rect x="2" y="2" width="32" height="32" fill="rgba(255,50,50,0.5)"/>`;
  for (const state of ["closed", "open", "transition"] as const) {
    symbolParts.push(symbolMarkup(`spawn-${state}`, tileViewBox, theme.spawns?.[state] ?? spawnFallback));
  }

  // MapSiteLayer falls back to its procedural marks when the theme ships no `sites` block.
  const siteArt = theme.sites;
  if (siteArt) {
    for (const [kind, content] of Object.entries(siteArt.buildings)) {
      symbolParts.push(symbolMarkup(`site-building-${kind}`, tileViewBox, content));
    }
    for (const [state, content] of Object.entries(siteArt.caches)) {
      symbolParts.push(symbolMarkup(`site-cache-${state}`, tileViewBox, content));
    }
    if (siteArt.supplyDrop) symbolParts.push(symbolMarkup("site-supply-drop", tileViewBox, siteArt.supplyDrop));
  }

  return symbolParts.join("\n");
}

// Level i (1..9) maps to saturate 0.9 down to 0.1 (full grayscale at max slow).
const SLOW_SATURATE_LEVELS: readonly number[] = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1];

export function buildStaticFiltersContent(): string {
  const glowFilter = `<filter id="glow"><feGaussianBlur in="SourceGraphic" stdDeviation="1.5" result="blurred" /><feMerge><feMergeNode in="blurred" /><feMergeNode in="SourceGraphic" /></feMerge></filter>`;

  const slowFilters: string[] = [];
  for (let i = 1; i <= 9; i++) {
    const saturateValue = SLOW_SATURATE_LEVELS[i - 1]!;
    const slowFilter = `<filter id="slow-${i}"><feColorMatrix type="saturate" values="${saturateValue}" /></filter>`;
    slowFilters.push(slowFilter);
  }

  return `${glowFilter}\n${slowFilters.join("\n")}`;
}

const baseGradientMarkup =
  `<linearGradient id="base-gradient" x1="0%" y1="0%" x2="100%" y2="100%">` +
  `<stop offset="0%" stop-color="#4a3e2c" />` +
  `<stop offset="100%" stop-color="#241d14" />` +
  `</linearGradient>`;

function renderBaseStructure(base: { x: number; y: number }, regionBaseSvg: string, map: BoardMap): string {
  const translateX = ((map.originTileX ?? 0) + base.x - 1) * TILE_SIZE;
  const translateY = ((map.originTileY ?? 0) + base.y - 1) * TILE_SIZE;
  if (regionBaseSvg) {
    return `<g id="base-structure" transform="translate(${translateX}, ${translateY})">${stripSvgWrapper(regionBaseSvg)}</g>`;
  }
  return renderBaseSvg({ x: translateX, y: translateY, size: TILE_SIZE });
}

export function useSvgStaticContent(
  currentMap: { value: BoardMap | null },
  currentGrid?: { value: Pick<Grid, "getBaseEdgeSegments"> | null },
) {
  const themeStore = useMapThemeStore();
  const drawnTheme = computed(() => themeStore.activeTheme ?? themeStore.defaultTheme);
  const regionId = computed(() => currentMap.value?.regionId ?? 0);
  const regionVisual = computed(() => drawnTheme.value?.regions.find((region) => region.id === regionId.value));
  const regionGround = computed(() => toRaw(regionVisual.value?.ground) ?? fallbackGround);

  const symbolDefsContent = computed(
    () =>
      buildStaticFiltersContent() +
      baseGradientMarkup +
      buildMarkPatternMarkup() +
      (drawnTheme.value ? boardSymbols(drawnTheme.value) : ""),
  );
  const unitSymbolsContent = computed(() => (drawnTheme.value ? unitSymbols(drawnTheme.value) : ""));
  const groundDefsContent = computed(() => groundDefsMarkup(regionGround.value, regionId.value));

  // The terrain alone. A map is replaced, never changed in place, so reading the raw object
  // follows every change without a subscription per cell. Nothing about towers or sites may
  // enter this string: v-html replaces the whole ground whenever it changes.
  const groundContent = computed(() => {
    const map = currentMap.value;
    return map ? groundMarkup(toRaw(map), regionGround.value) : "";
  });

  const baseContent = computed(() => {
    const map = currentMap.value;
    if (!map?.base) return "";
    let markup = renderBaseStructure(map.base, regionVisual.value?.base ?? "", map);
    // Red target-edge overlay: one <line> per exposed base-edge segment whose
    // outward tile is traversable (path/spawn). This mirrors `Grid.getBaseEdgeSegments`
    // used by Enemy.ts for base-attacking target selection, so the drawn edge is
    // exactly the edge enemies press toward — never a terrain-backed face.
    for (const segment of currentGrid?.value?.getBaseEdgeSegments() ?? []) {
      markup += `<line x1="${segment.x1}" y1="${segment.y1}" x2="${segment.x2}" y2="${segment.y2}" stroke="rgba(255,40,40,0.85)" stroke-width="2" filter="url(#glow)" />`;
    }
    return markup;
  });

  return { symbolDefsContent, unitSymbolsContent, groundDefsContent, groundContent, baseContent, regionGround };
}
