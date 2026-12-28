import { Texture } from "pixi.js";
import type { GlowTextures } from "@/render/pixi/glowTextures.js";
import type { ThemeTextureSet } from "@/render/pixi/themeTextures.js";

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
  return { glow: stubTexture(64), softDot: stubTexture(32), shadow: stubTexture(32) };
}

export function emptyThemeTextures(): ThemeTextureSet {
  return { enemies: new Map(), towers: new Map() };
}
