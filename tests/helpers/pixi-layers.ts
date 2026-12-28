import { Texture } from "pixi.js";
import type { GlowTextures } from "@/render/pixi/glowTextures.js";
import type { EnemyFrameSet, ThemeTextureSet, TowerFrameSet } from "@/render/pixi/themeTextures.js";

// Pixi containers, sprites, and Graphics work without a WebGL context, so the world
// layers run in jsdom once their textures are stubs. Each stub is its own instance,
// so a test can tell which texture a sprite ended up with.
export function stubTexture(size: number): Texture {
  const texture = new Texture({ source: Texture.WHITE.source, dynamic: true });
  texture.orig.width = size;
  texture.orig.height = size;
  return texture;
}

export function stubGlowTextures(): GlowTextures {
  return { glow: stubTexture(64), softDot: stubTexture(32) };
}

export function emptyThemeTextures(): ThemeTextureSet {
  return { enemies: new Map(), towers: new Map(), effects: { chips: [], death: [], deathDuration: 0 } };
}

export function stubTextures(count: number, size: number): Texture[] {
  return Array.from({ length: count }, () => stubTexture(size));
}

// A tower with a mount, a turret of rest, discharge and settle, and a shot.
export function stubTowerFrames(overrides: Partial<TowerFrameSet> = {}): TowerFrameSet {
  return { mount: stubTexture(256), frames: stubTextures(3, 256), duration: 0.3, shot: stubTexture(128), ...overrides };
}

export function stubEnemyFrames(overrides: Partial<EnemyFrameSet> = {}): EnemyFrameSet {
  return {
    walking: stubTextures(8, 256),
    walkingDuration: 0.8,
    attack: stubTextures(3, 256),
    attackDuration: 0.2,
    ...overrides,
  };
}
