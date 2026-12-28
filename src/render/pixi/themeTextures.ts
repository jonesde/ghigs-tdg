import { Texture } from "pixi.js";
import type {
  EffectArtMeta,
  EnemyVisualMeta,
  MapThemeAnimation,
  MapThemeData,
  TowerVisualMeta,
} from "@/render/themes/index.js";

// Pixel sizes the art is rasterized at. The camera shows at least 4 tiles, 144 world units,
// of height, so a play area 950 px high draws up to 6.6 px per unit, twice that at a pixel
// ratio of 2. A 36-unit mount then covers 240 to 480 px. Mipmaps keep the same textures
// clean when the whole map is in view.
const standardRasterSize = 256;
const denseRasterSize = 512;
const smallRasterSize = 128;

// Enemies and effects are authored in a unit box around the origin, turrets and shots in a
// 32-unit box around it, and mounts in tile space.
const enemyViewBox = "-1 -1 2 2";
const turretViewBox = "-16 -16 32 32";
const mountViewBox = "0 0 36 36";

export interface EnemyFrameSet {
  walking: Texture[];
  walkingDuration: number;
  attack: Texture[];
  attackDuration: number;
}

export interface TowerFrameSet {
  mount: Texture | null;
  // The turret: rest, discharge, settle. Empty for a tower that never aims.
  frames: Texture[];
  duration: number;
  shot: Texture | null;
}

export interface EffectTextureSet {
  chips: Texture[];
  death: Texture[];
  deathDuration: number;
}

export interface ThemeTextureSet {
  enemies: Map<string, EnemyFrameSet>;
  towers: Map<string, TowerFrameSet>;
  effects: EffectTextureSet;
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

async function decodeTexture(svg: string, rasterSize: number): Promise<Texture | null> {
  const image = new Image(rasterSize, rasterSize);
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  try {
    await image.decode();
  } catch {
    return null;
  }
  return Texture.from({ resource: image, autoGenerateMipmaps: true });
}

interface RasterOptions {
  viewBox: string;
  rasterSize: number;
  currentColor: string;
}

// Frames of one unit often repeat, as a loop that returns through the same pose does. The
// document text names the art, box and size, so equal texts share one texture.
class SvgRasterizer {
  private textures = new Map<string, Promise<Texture | null>>();

  image(content: string | undefined, options: RasterOptions): Promise<Texture | null> {
    if (!content) return Promise.resolve(null);
    const { viewBox, rasterSize, currentColor } = options;
    const svg =
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}" width="${rasterSize}" ` +
      `height="${rasterSize}">${resolvePaint(stripSvgWrapper(content), currentColor)}</svg>`;
    let texture = this.textures.get(svg);
    if (!texture) {
      texture = decodeTexture(svg, rasterSize);
      this.textures.set(svg, texture);
    }
    return texture;
  }

  // An image that fails to decode is left out. A type left with none draws the mark its
  // layer uses for missing art.
  async images(contents: string[], options: RasterOptions): Promise<Texture[]> {
    const textures = await Promise.all(contents.map((content) => this.image(content, options)));
    return textures.filter((texture) => texture !== null);
  }

  animation(animation: MapThemeAnimation | null | undefined, options: RasterOptions): Promise<Texture[]> {
    return this.images(animation?.referenceImages.map((frame) => frame.svg) ?? [], options);
  }
}

async function enemyFrames(
  rasterizer: SvgRasterizer,
  visual: EnemyVisualMeta,
  rasterSize: number,
): Promise<EnemyFrameSet> {
  const options = { viewBox: enemyViewBox, rasterSize, currentColor: visual.color || "#e85a6a" };
  const [walking, attack] = await Promise.all([
    rasterizer.animation(visual.walking, options),
    rasterizer.animation(visual.attack, options),
  ]);
  return {
    walking,
    walkingDuration: visual.walking?.duration ?? 0,
    attack,
    attackDuration: visual.attack?.duration ?? 0,
  };
}

async function towerFrames(
  rasterizer: SvgRasterizer,
  visual: TowerVisualMeta,
  rasterSize: number,
): Promise<TowerFrameSet> {
  const currentColor = visual.color || "#8fbc8f";
  const [mount, frames, shot] = await Promise.all([
    rasterizer.image(visual.mount, { viewBox: mountViewBox, rasterSize, currentColor }),
    rasterizer.animation(visual.animation, { viewBox: turretViewBox, rasterSize, currentColor }),
    rasterizer.image(visual.shot, { viewBox: turretViewBox, rasterSize: smallRasterSize, currentColor }),
  ]);
  return { mount, frames, duration: visual.animation?.duration ?? 0, shot };
}

// One death clip serves every enemy, so its frames are as sharp as the boss needs them.
async function effectTextures(
  rasterizer: SvgRasterizer,
  effects: EffectArtMeta | undefined,
  deathRasterSize: number,
): Promise<EffectTextureSet> {
  const options = { viewBox: enemyViewBox, currentColor: "#ffffff" };
  const [chips, death] = await Promise.all([
    rasterizer.images(effects?.chips ?? [], { ...options, rasterSize: smallRasterSize }),
    rasterizer.animation(effects?.death, { ...options, rasterSize: deathRasterSize }),
  ]);
  return { chips, death, deathDuration: effects?.death.duration ?? 0 };
}

// Rasterizes all unit and effect art of the run theme, falling back to the default theme's
// visual per type the same way the worker resolves visuals at spawn.
export async function buildThemeTextures(
  theme: MapThemeData | null,
  defaultEnemyVisuals: Record<string, EnemyVisualMeta>,
  defaultTowerVisuals: Record<string, TowerVisualMeta>,
  displayPixelRatio = 1,
): Promise<ThemeTextureSet> {
  const rasterizer = new SvgRasterizer();
  const largeSpriteRasterSize = displayPixelRatio > 1 ? denseRasterSize : standardRasterSize;
  const enemyVisuals: Record<string, EnemyVisualMeta> = { ...defaultEnemyVisuals, ...(theme?.enemies ?? {}) };
  const towerVisuals: Record<string, TowerVisualMeta> = { ...defaultTowerVisuals, ...(theme?.towers ?? {}) };
  const enemies = new Map<string, EnemyFrameSet>();
  const towers = new Map<string, TowerFrameSet>();
  const [effects] = await Promise.all([
    effectTextures(rasterizer, theme?.effects, largeSpriteRasterSize),
    ...Object.entries(enemyVisuals).map(async ([type, visual]) => {
      const rasterSize = type === "boss" ? largeSpriteRasterSize : standardRasterSize;
      enemies.set(type, await enemyFrames(rasterizer, visual, rasterSize));
    }),
    ...Object.entries(towerVisuals).map(async ([type, visual]) => {
      towers.set(type, await towerFrames(rasterizer, visual, largeSpriteRasterSize));
    }),
  ]);
  return { enemies, towers, effects };
}

export function destroyThemeTextures(textures: ThemeTextureSet): void {
  // Sets because types and frames share textures, and a texture must be destroyed once.
  const unique = new Set<Texture | null>([...textures.effects.chips, ...textures.effects.death]);
  for (const set of textures.enemies.values()) {
    for (const texture of [...set.walking, ...set.attack]) unique.add(texture);
  }
  for (const set of textures.towers.values()) {
    for (const texture of [set.mount, set.shot, ...set.frames]) unique.add(texture);
  }
  for (const texture of unique) texture?.destroy(true);
}
