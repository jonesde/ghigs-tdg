import { Texture } from "pixi.js";

// Procedural textures drawn once on a canvas: a soft radial falloff for glows and
// particles, and a hard disc for shadows. White, so sprites tint them freely.

function radialTexture(size: number, stops: [number, number][]): Texture {
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext("2d");
  if (!context) return Texture.WHITE;
  const half = size / 2;
  const gradient = context.createRadialGradient(half, half, 0, half, half, half);
  for (const [offset, alpha] of stops) gradient.addColorStop(offset, `rgba(255,255,255,${alpha})`);
  context.fillStyle = gradient;
  context.fillRect(0, 0, size, size);
  return Texture.from(canvas);
}

export interface GlowTextures {
  // Bright core with a long soft falloff: projectiles and muzzle light.
  glow: Texture;
  // Even soft dot: particles.
  softDot: Texture;
  // Dark blurred disc under a flyer.
  shadow: Texture;
}

export function createGlowTextures(): GlowTextures {
  return {
    glow: radialTexture(64, [
      [0, 1],
      [0.18, 0.9],
      [0.45, 0.28],
      [1, 0],
    ]),
    softDot: radialTexture(32, [
      [0, 1],
      [0.6, 0.6],
      [1, 0],
    ]),
    shadow: radialTexture(32, [
      [0, 0.55],
      [0.7, 0.3],
      [1, 0],
    ]),
  };
}

export function destroyGlowTextures(textures: GlowTextures): void {
  for (const texture of [textures.glow, textures.softDot, textures.shadow]) {
    if (texture !== Texture.WHITE) texture.destroy(true);
  }
}

export function colorToNumber(color: string, fallback = 0xffffff): number {
  if (color.startsWith("#")) {
    const hex = color.length === 4 ? color.replace(/^#(.)(.)(.)$/, "#$1$1$2$2$3$3") : color;
    const parsed = Number.parseInt(hex.slice(1, 7), 16);
    return Number.isNaN(parsed) ? fallback : parsed;
  }
  const rgb = color.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
  if (rgb) return (Number(rgb[1]) << 16) | (Number(rgb[2]) << 8) | Number(rgb[3]);
  return fallback;
}

export function mixColor(from: number, to: number, amount: number): number {
  const clamped = Math.min(1, Math.max(0, amount));
  const channel = (shift: number): number => {
    const start = (from >> shift) & 0xff;
    const end = (to >> shift) & 0xff;
    return Math.round(start + (end - start) * clamped) << shift;
  };
  return channel(16) | channel(8) | channel(0);
}
