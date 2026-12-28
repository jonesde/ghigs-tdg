import type { MapsContent } from "@/content/schemas/maps.js";

import { DEFAULT_THEME_ID } from "@/content/themeIds.js";

export { DEFAULT_THEME_ID };

export interface MapThemeManifestEntry {
  id: string;
  label: string;
  file: string;
}

export const MAP_THEME_LOADERS: Record<string, MapThemeLoader> = {};

export type MapThemeId = string;

export interface MapTheme {
  id: string;
  label: string;
}

export interface MapThemeFrame {
  svg: string;
}

export interface MapThemeAnimation {
  duration: number;
  referenceImages: MapThemeFrame[];
}

export interface TowerVisualMeta {
  name: string;
  color: string;
  icon: string;
  // The part under the turret that never rotates, in 0 0 36 36.
  mount?: string;
  // The rotating turret, facing +X, in -16 -16 32 32. Null for a tower that never aims.
  animation: MapThemeAnimation | null;
  // The projectile, facing +X, in -16 -16 32 32.
  shot?: string;
}

export interface EnemyVisualMeta {
  name: string;
  color: string;
  shape: string;
  walking: MapThemeAnimation;
  attack?: MapThemeAnimation | null;
}

// level is the map level (1-12) for "level" nodes and the branch level (1, 5, 9, or 12)
// for "progressive" nodes, so connections read as from {level, 5} to {progressive, 5}.
export interface RegionMapNodeRef {
  kind: "level" | "progressive";
  level: number;
}

export interface RegionMapNode extends RegionMapNodeRef {
  x: number;
  y: number;
}

export interface RegionMapConnection {
  from: RegionMapNodeRef;
  to: RegionMapNodeRef;
}

// Node x/y coordinates live in the mapImage's viewBox space.
export interface RegionMapLayout {
  viewBox: string;
  nodes: RegionMapNode[];
  connections: RegionMapConnection[];
}

export const TILE_KINDS = ["path", "terrain1", "terrain2", "terrain3", "terrain4"] as const;
export type TileKind = (typeof TILE_KINDS)[number];

// One surface of the continuous ground. `detail` is a transparent overlay in 0 0 180 180
// (5 tiles) whose marks repeat across opposite edges. `decorations` are single props in
// 0 0 36 36, scattered on free cells. An empty string means nothing is drawn.
export interface GroundSurfaceMeta {
  fill: string;
  detail: string;
  decorations: string[];
}

// `tone` is a transparent overlay in 0 0 252 252 (7 tiles) over the whole board. `cliff`,
// `rim`, `track`, and `void` are hex colors: the bank below a height step, its lit edge, the
// worn middle of the path, and the area outside the board.
export interface RegionGroundMeta {
  surfaces: Record<TileKind, GroundSurfaceMeta>;
  tone: string;
  cliff: string;
  rim: string;
  track: string;
  void: string;
}

export interface RegionVisualMeta {
  id: number;
  name: string;
  ground: RegionGroundMeta;
  base: string;
  mapImage: string;
  mapLayout: RegionMapLayout;
}

export interface SpawnPointVisualMeta {
  closed: string;
  open: string;
  transition: string;
}

// Map site art (buildings, caches, boss packages), authored in the same
// 0 0 36 36 space as a tower mount. Absent when a theme ships none, and
// MapSiteLayer then draws its procedural marks instead.
export interface SiteArtMeta {
  buildings: Record<"armory" | "magazine" | "beacon" | "foundry" | "clocktower" | "aviary", string>;
  caches: Record<"sealed" | "unlocked" | "broken", string>;
  supplyDrop?: string;
}

// Particle shapes and the death clip, in -1 -1 2 2. Chips are white so they take the
// particle's color.
export interface EffectArtMeta {
  chips: string[];
  death: MapThemeAnimation;
}

export interface MapThemeData {
  id: string;
  label: string;
  menuBackground?: string;
  towers: Record<string, TowerVisualMeta>;
  enemies: Record<string, EnemyVisualMeta>;
  regions: RegionVisualMeta[];
  spawns?: SpawnPointVisualMeta;
  sites?: SiteArtMeta;
  effects?: EffectArtMeta;
  // Effective maps catalog for this world: the default maps content merged with
  // the theme's optional `maps` override (see resolveThemeMaps). Absent when the
  // theme carries no override — consumers then fall back to the default catalog.
  maps?: MapsContent;
}

export interface MapThemeLoader {
  load(): Promise<MapThemeData>;
}

// The menu card preview source: a theme's sidecar file carrying only its
// menuBackground, so painting a card background does not pull the theme's 700 to 900 KB
// of sprites, tiles and maps. The theme JSON still carries its own
// menuBackground; the sidecar is a duplicate the generators write together.
export interface MenuBackgroundSource {
  menuBackground: string;
}

export type MenuBackgroundLoader = () => Promise<{ default: MenuBackgroundSource }>;

export type SpawnVisualState = "closed" | "transition" | "open";

export interface SpawnState {
  visualState: SpawnVisualState;
  closeTransitionTimer: number;
}

export function registerThemeLoader(themeId: string, loaderFn: () => Promise<MapThemeData>): void {
  MAP_THEME_LOADERS[themeId] = {
    async load(): Promise<MapThemeData> {
      return loaderFn();
    },
  };
}

export function getThemeLoader(id: string): MapThemeLoader | undefined {
  return MAP_THEME_LOADERS[id];
}

const MENU_BACKGROUND_LOADERS: Record<string, MenuBackgroundLoader> = {};

export function registerMenuBackgroundLoader(themeId: string, loaderFn: MenuBackgroundLoader): void {
  MENU_BACKGROUND_LOADERS[themeId] = loaderFn;
}

export function getMenuBackgroundLoader(id: string): MenuBackgroundLoader | undefined {
  return MENU_BACKGROUND_LOADERS[id];
}

/* ======= ADD MAP THEMES HERE ======= */

export const MAP_THEME_MANIFEST: MapThemeManifestEntry[] = [
  { id: DEFAULT_THEME_ID, label: "Polymath", file: "./data/default-map-theme.json" },
  { id: "the-aftermath", label: "Aftermath", file: "./data/the-aftermath.json" },
  { id: "chrithmath", label: "Chrithmath", file: "./data/chrithmath.json" },
];

async function loadRawTheme(loader: () => Promise<{ default: unknown }>): Promise<MapThemeData> {
  const { RawMapThemeSchema } = await import("@/content/schemas/theme.js");
  const mod = await loader();
  // Raw theme JSON uses frames[].image; normalizeThemeImages converts to MapThemeData.
  return RawMapThemeSchema.parse(mod.default) as unknown as MapThemeData;
}

registerThemeLoader(DEFAULT_THEME_ID, () => loadRawTheme(() => import("./data/default-map-theme.json")));
registerThemeLoader("the-aftermath", () => loadRawTheme(() => import("./data/the-aftermath.json")));
registerThemeLoader("chrithmath", () => loadRawTheme(() => import("./data/chrithmath.json")));

// Each menu background loader sits directly below its theme loader, so the per-theme
// registration lists stay paired by eye.
registerMenuBackgroundLoader(DEFAULT_THEME_ID, () => import("./data/default-menu.json"));
registerMenuBackgroundLoader("the-aftermath", () => import("./data/the-aftermath-menu.json"));
registerMenuBackgroundLoader("chrithmath", () => import("./data/chrithmath-menu.json"));
