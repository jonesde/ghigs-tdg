import type { MapsContent, ThemeMapsOverride } from "@/content/schemas/maps.js";
import { resolveThemeMaps } from "@/content/themeMaps.js";
import {
  type EffectArtMeta,
  type EnemyVisualMeta,
  type MapThemeAnimation,
  type MapThemeData,
  type MapThemeFrame,
  type RegionGroundMeta,
  type RegionMapLayout,
  type RegionVisualMeta,
  type SiteArtMeta,
  type SpawnPointVisualMeta,
  TILE_KINDS,
  type TowerVisualMeta,
} from "./index.js";

function stripSvgWrapper(svgContent: string): string {
  let cleaned = svgContent.trim();
  cleaned = cleaned.replace(/<!--[\s\S]*?-->/g, "");
  cleaned = cleaned.replace(/<\?xml[^?]*\?>/g, "");
  cleaned = cleaned.replace(/^\s+|\s+$/g, "");
  return cleaned;
}

function isExternalImage(image: string): boolean {
  const trimmed = image.trim();
  if (trimmed.startsWith("<svg")) return false;
  if (
    trimmed.startsWith("http://") ||
    trimmed.startsWith("https://") ||
    trimmed.startsWith("./") ||
    trimmed.startsWith("../")
  )
    return true;
  return false;
}

async function fetchSvgText(url: string): Promise<string> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to fetch SVG from ${url}: ${response.status} ${response.statusText}`);
  }
  return response.text();
}

async function resolveImage(image: string): Promise<string> {
  if (isExternalImage(image)) {
    return await fetchSvgText(image);
  }
  return image;
}

async function normalizeGroundImage(image: string): Promise<string> {
  return stripSvgWrapper(await resolveImage(image));
}

async function normalizeRegionGround(raw: RegionGroundMeta): Promise<RegionGroundMeta> {
  const surfaces = {} as RegionGroundMeta["surfaces"];
  for (const kind of TILE_KINDS) {
    const { fill, detail, decorations } = raw.surfaces[kind];
    surfaces[kind] = {
      fill,
      detail: await normalizeGroundImage(detail),
      decorations: await Promise.all(decorations.map(normalizeGroundImage)),
    };
  }
  return { ...raw, surfaces, tone: await normalizeGroundImage(raw.tone) };
}

async function normalizeAnimation(raw: { duration: number; frames: { image: string }[] }): Promise<MapThemeAnimation> {
  const referenceImages: MapThemeFrame[] = [];
  for (const frame of raw.frames) {
    const svg = stripSvgWrapper(await resolveImage(frame.image));
    referenceImages.push({ svg });
  }
  return { duration: raw.duration, referenceImages };
}

interface RawAnimation {
  duration: number;
  frames: { image: string }[];
}

// Shared gradients are authored once per unit. Each frame is decoded as its own document,
// so every frame needs its own copy, placed inside the frame's <svg> wrapper when it has one.
function withDefs(svgContent: string, defs: string | undefined): string {
  if (!defs) return svgContent;
  const openTag = svgContent.match(/^<svg[^>]*>/)?.[0] ?? "";
  return `${openTag}<defs>${defs}</defs>${svgContent.slice(openTag.length)}`;
}

async function normalizeUnitAnimation(raw: RawAnimation, defs: string | undefined): Promise<MapThemeAnimation> {
  const animation = await normalizeAnimation(raw);
  return {
    duration: animation.duration,
    referenceImages: animation.referenceImages.map((frame) => ({ svg: withDefs(frame.svg, defs) })),
  };
}

async function normalizeUnitImage(image: string, defs: string | undefined): Promise<string> {
  return withDefs(stripSvgWrapper(await resolveImage(image)), defs);
}

async function normalizeTowerVisual(raw: {
  name: string;
  color: string;
  icon: string;
  defs?: string;
  mount?: string;
  animation: RawAnimation | null;
  shot?: string;
}): Promise<TowerVisualMeta> {
  const animation = raw.animation ? await normalizeUnitAnimation(raw.animation, raw.defs) : null;
  const visual: TowerVisualMeta = { name: raw.name, color: raw.color, icon: raw.icon, animation };
  if (raw.mount) visual.mount = await normalizeUnitImage(raw.mount, raw.defs);
  if (raw.shot) visual.shot = await normalizeUnitImage(raw.shot, raw.defs);
  return visual;
}

async function normalizeEnemyVisual(raw: {
  name: string;
  color: string;
  shape: string;
  defs?: string;
  walking: RawAnimation;
  attack?: RawAnimation;
}): Promise<EnemyVisualMeta> {
  const walking = await normalizeUnitAnimation(raw.walking, raw.defs);
  const attack = raw.attack ? await normalizeUnitAnimation(raw.attack, raw.defs) : null;
  return { name: raw.name, color: raw.color, shape: raw.shape, walking, attack };
}

async function normalizeEffectArt(raw: {
  defs?: string;
  chips: string[];
  death: RawAnimation;
}): Promise<EffectArtMeta> {
  const chips = await Promise.all(raw.chips.map((chip) => normalizeUnitImage(chip, raw.defs)));
  return { chips, death: await normalizeUnitAnimation(raw.death, raw.defs) };
}

async function normalizeRegionVisual(raw: {
  id: number;
  name: string;
  ground: RegionGroundMeta;
  base: string;
  mapImage: string;
  mapLayout: RegionMapLayout;
}): Promise<RegionVisualMeta> {
  const ground = await normalizeRegionGround(raw.ground);
  const base = stripSvgWrapper(await resolveImage(raw.base));
  const mapImage = stripSvgWrapper(await resolveImage(raw.mapImage));
  return { id: raw.id, name: raw.name, ground, base, mapImage, mapLayout: raw.mapLayout };
}

async function normalizeSiteArt(raw: {
  buildings: Record<"armory" | "magazine" | "beacon" | "foundry" | "clocktower" | "aviary", string>;
  caches: Record<"sealed" | "unlocked" | "broken", string>;
  supplyDrop?: string;
}): Promise<SiteArtMeta> {
  const buildings = {} as SiteArtMeta["buildings"];
  for (const kind of Object.keys(raw.buildings) as (keyof SiteArtMeta["buildings"])[]) {
    buildings[kind] = stripSvgWrapper(await resolveImage(raw.buildings[kind]));
  }
  const caches = {} as SiteArtMeta["caches"];
  for (const state of Object.keys(raw.caches) as (keyof SiteArtMeta["caches"])[]) {
    caches[state] = stripSvgWrapper(await resolveImage(raw.caches[state]));
  }
  const siteArt: SiteArtMeta = { buildings, caches };
  if (raw.supplyDrop) siteArt.supplyDrop = stripSvgWrapper(await resolveImage(raw.supplyDrop));
  return siteArt;
}

async function normalizeSpawnVisuals(raw: {
  closed: string;
  open: string;
  transition: string;
}): Promise<SpawnPointVisualMeta> {
  const closed = stripSvgWrapper(await resolveImage(raw.closed));
  const open = stripSvgWrapper(await resolveImage(raw.open));
  const transition = stripSvgWrapper(await resolveImage(raw.transition));
  return { closed, open, transition };
}

// The menu card preview loads from a theme's sidecar rather than the theme itself,
// so it resolves and strips through the same path normalizeThemeImages uses — the
// card then paints markup identical to the full-bleed background.
export async function normalizeMenuBackground(rawMenuBackground: string): Promise<string> {
  return stripSvgWrapper(await resolveImage(rawMenuBackground));
}

export async function normalizeThemeImages(raw: {
  id: string;
  label: string;
  menuBackground?: string;
  towers: Record<
    string,
    {
      name: string;
      color: string;
      icon: string;
      defs?: string;
      mount?: string;
      animation: RawAnimation | null;
      shot?: string;
    }
  >;
  enemies: Record<
    string,
    { name: string; color: string; shape: string; defs?: string; walking: RawAnimation; attack?: RawAnimation }
  >;
  regions: Array<{
    id: number;
    name: string;
    ground: RegionGroundMeta;
    base: string;
    mapImage: string;
    mapLayout: RegionMapLayout;
  }>;
  spawns?: { closed: string; open: string; transition: string };
  sites?: {
    buildings: Record<"armory" | "magazine" | "beacon" | "foundry" | "clocktower" | "aviary", string>;
    caches: Record<"sealed" | "unlocked" | "broken", string>;
    supplyDrop?: string;
  };
  effects?: { defs?: string; chips: string[]; death: RawAnimation };
  maps?: ThemeMapsOverride;
}): Promise<MapThemeData> {
  const normalizedTowers: Record<string, TowerVisualMeta> = {};
  for (const [key, tower] of Object.entries(raw.towers)) {
    normalizedTowers[key] = await normalizeTowerVisual(tower);
  }

  const normalizedEnemies: Record<string, EnemyVisualMeta> = {};
  for (const [key, enemy] of Object.entries(raw.enemies)) {
    normalizedEnemies[key] = await normalizeEnemyVisual(enemy);
  }

  const normalizedRegions: RegionVisualMeta[] = await Promise.all(raw.regions.map(normalizeRegionVisual));

  const normalizedSpawns = raw.spawns ? await normalizeSpawnVisuals(raw.spawns) : undefined;

  const normalizedSites = raw.sites ? await normalizeSiteArt(raw.sites) : undefined;

  const normalizedEffects = raw.effects ? await normalizeEffectArt(raw.effects) : undefined;

  const menuBackground = raw.menuBackground ? await normalizeMenuBackground(raw.menuBackground) : undefined;

  const result: {
    id: string;
    label: string;
    menuBackground?: string;
    towers: Record<string, TowerVisualMeta>;
    enemies: Record<string, EnemyVisualMeta>;
    regions: RegionVisualMeta[];
    spawns?: SpawnPointVisualMeta;
    sites?: SiteArtMeta;
    effects?: EffectArtMeta;
    maps?: MapsContent;
  } = {
    id: raw.id,
    label: raw.label,
    towers: normalizedTowers,
    enemies: normalizedEnemies,
    regions: normalizedRegions,
  };
  if (normalizedSpawns) {
    result.spawns = normalizedSpawns;
  }
  if (normalizedSites) {
    result.sites = normalizedSites;
  }
  if (normalizedEffects) {
    result.effects = normalizedEffects;
  }
  if (menuBackground) {
    result.menuBackground = menuBackground;
  }
  if (raw.maps) {
    result.maps = resolveThemeMaps(raw.maps);
  }
  return result;
}
