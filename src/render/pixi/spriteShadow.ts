import { type Container, Sprite, type Texture } from "pixi.js";

// The light stands in the north-west for the whole world, so every shadow falls this way
// whatever heading its caster has.
const shadowDirectionX = 0.6;
const shadowDirectionY = 0.8;

export const shadowAlpha = 0.35;

export function createShadow(parent: Container, alpha = shadowAlpha): Sprite {
  const shadow = new Sprite();
  shadow.anchor.set(0.5);
  shadow.tint = 0x000000;
  shadow.alpha = alpha;
  parent.addChild(shadow);
  return shadow;
}

// The texture comes separately because a firing tower casts the shadow of its rest frame:
// the discharge frame holds flames, which would show as a black patch.
export function placeShadow(shadow: Sprite, caster: Sprite, texture: Texture, distance: number, spread = 1): void {
  if (shadow.texture !== texture) shadow.texture = texture;
  shadow.position.set(caster.position.x + shadowDirectionX * distance, caster.position.y + shadowDirectionY * distance);
  shadow.rotation = caster.rotation;
  shadow.scale.set(caster.scale.x * spread, caster.scale.y * spread);
}
