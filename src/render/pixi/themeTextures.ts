import { Texture } from "pixi.js";
import type { EnemyVisualMeta, MapThemeAnimation, MapThemeData, TowerVisualMeta } from "@/render/themes/index.js";

// Pixel size each sprite frame is rasterized at. Sprites draw at about 27 world
// units, and the camera tops out near 4x zoom on a 2x display, so 128 keeps them
// sharp at every zoom without a re-raster.
const spriteRasterSize = 128;

// The theme art is authored as SVG fragments in two coordinate boxes: enemies in a
// unit box around the origin, towers in a 32-unit box around it.
const enemyViewBox = "-1 -1 2 2";
const towerViewBox = "-16 -16 32 32";

export interface EnemyFrameSet {
  walking: Texture[];
  walkingDuration: number;
  hit: Texture[];
  hitDuration: number;
  attack: Texture[];
  attackDuration: number;
}

export interface TowerFrameSet {
  frames: Texture[];
  duration: number;
}

export interface ThemeTextureSet {
  enemies: Map<string, EnemyFrameSet>;
  towers: Map<string, TowerFrameSet>;
}

function stripSvgWrapper(svgText: string): string {
  const openTagMatch = svgText.match(/^<svg[^>]*>/);
  const closeTagMatch = svgText.match(/<\/svg>\s*$/);
  if (openTagMatch && closeTagMatch) {
    return svgText.slice(openTagMatch[0].length, svgText.length - closeTagMatch[0].length);
  }
  return svgText;
}

// An <img>-decoded SVG sees neither the page's CSS variables nor an inherited
// color, so both are resolved to literal values before rasterizing.
function resolvePaint(content: string, currentColor: string): string {
  const rootStyle = getComputedStyle(document.documentElement);
  return content
    .replace(/currentColor/g, currentColor)
    .replace(/var\((--[\w-]+)\)/g, (_match, name: string) => rootStyle.getPropertyValue(name).trim() || "#888888");
}

async function rasterize(content: string, viewBox: string, currentColor: string): Promise<Texture | null> {
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}" width="${spriteRasterSize}" ` +
    `height="${spriteRasterSize}">${resolvePaint(stripSvgWrapper(content), currentColor)}</svg>`;
  const image = new Image(spriteRasterSize, spriteRasterSize);
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  try {
    await image.decode();
  } catch {
    return null;
  }
  return Texture.from(image);
}

async function rasterizeAnimation(
  animation: MapThemeAnimation | null | undefined,
  viewBox: string,
  currentColor: string,
): Promise<Texture[]> {
  if (!animation) return [];
  const frames = await Promise.all(
    animation.referenceImages.map((frame) => rasterize(frame.svg, viewBox, currentColor)),
  );
  // A frame that fails to decode is left out. A type left with none draws the dot its
  // layer uses for missing art.
  return frames.filter((texture) => texture !== null);
}

async function enemyFrames(visual: EnemyVisualMeta): Promise<EnemyFrameSet> {
  const color = visual.color || "#e85a6a";
  const [walking, hit, attack] = await Promise.all([
    rasterizeAnimation(visual.walking, enemyViewBox, color),
    rasterizeAnimation(visual.hitReaction, enemyViewBox, color),
    rasterizeAnimation(visual.attack, enemyViewBox, color),
  ]);
  return {
    walking,
    walkingDuration: visual.walking?.duration ?? 0,
    hit,
    hitDuration: visual.hitReaction?.duration ?? 0,
    attack,
    attackDuration: visual.attack?.duration ?? 0,
  };
}

async function towerFrames(visual: TowerVisualMeta): Promise<TowerFrameSet> {
  const frames = await rasterizeAnimation(visual.animation, towerViewBox, visual.color || "#8fbc8f");
  return { frames, duration: visual.animation?.duration ?? 0 };
}

// Rasterizes every enemy and tower frame of the run theme, falling back to the
// default theme's visual per type the same way the worker resolves visuals at spawn.
export async function buildThemeTextures(
  theme: MapThemeData | null,
  defaultEnemyVisuals: Record<string, EnemyVisualMeta>,
  defaultTowerVisuals: Record<string, TowerVisualMeta>,
): Promise<ThemeTextureSet> {
  const enemyVisuals: Record<string, EnemyVisualMeta> = { ...defaultEnemyVisuals, ...(theme?.enemies ?? {}) };
  const towerVisuals: Record<string, TowerVisualMeta> = { ...defaultTowerVisuals, ...(theme?.towers ?? {}) };
  const enemies = new Map<string, EnemyFrameSet>();
  const towers = new Map<string, TowerFrameSet>();
  await Promise.all([
    ...Object.entries(enemyVisuals).map(async ([type, visual]) => enemies.set(type, await enemyFrames(visual))),
    ...Object.entries(towerVisuals).map(async ([type, visual]) => towers.set(type, await towerFrames(visual))),
  ]);
  return { enemies, towers };
}

export function destroyThemeTextures(textures: ThemeTextureSet): void {
  const destroyed = new Set<Texture>();
  const destroy = (texture: Texture): void => {
    if (destroyed.has(texture)) return;
    destroyed.add(texture);
    texture.destroy(true);
  };
  for (const set of textures.enemies.values()) {
    for (const texture of [...set.walking, ...set.hit, ...set.attack]) destroy(texture);
  }
  for (const set of textures.towers.values()) for (const texture of set.frames) destroy(texture);
}
