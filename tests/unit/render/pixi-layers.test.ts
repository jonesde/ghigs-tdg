import type { Container, Sprite } from "pixi.js";
import { afterEach, describe, expect, it, vi } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { GRID_TILE_SIZE } from "@/content/gridConstants.js";
import {
  enemyBarTop,
  enemyBarWidth,
  enemyDeathSize,
  enemyDrawSize,
  enemyLabelBottom,
  enemyStunRadius,
} from "@/render/enemyDrawSize.js";
import { CombatEffectsLayer } from "@/render/pixi/CombatEffectsLayer.js";
import { EnemySpriteLayer } from "@/render/pixi/EnemySpriteLayer.js";
import { TowerSpriteLayer } from "@/render/pixi/TowerSpriteLayer.js";
import { buildThemeTextures, destroyThemeTextures, type ThemeTextureSet } from "@/render/pixi/themeTextures.js";
import type { EnemySnapshot, ProjectileSnapshot, TowerSnapshot } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { buildTestTower, createTestEngine } from "../../helpers/engine-snapshot.js";
import { mockDefaultTheme } from "../../helpers/mock-stores.js";
import {
  emptyThemeTextures,
  stubEnemyFrames,
  stubGlowTextures,
  stubTextures,
  stubTowerFrames,
} from "../../helpers/pixi-layers.js";

const noEnemyPosition = () => null;
const boltColor = 0xc0a0ff;

function towerSnapshots(): TowerSnapshot[] {
  const engine = createTestEngine();
  buildTestTower(engine);
  return buildSnapshot(engine, 0).towers;
}

function enemySnapshot(type: string, overrides: Partial<EnemySnapshot> = {}): EnemySnapshot {
  const engine = createTestEngine();
  engine.enemyManager!.spawn(type, 1, 0, 1);
  return { ...buildSnapshot(engine, 0).enemies[0]!, ...overrides };
}

function effectsLayer(textures: ThemeTextureSet = emptyThemeTextures()): CombatEffectsLayer {
  return new CombatEffectsLayer(textures, stubGlowTextures(), boltColor);
}

function childSprites(container: Container): Sprite[] {
  return container.children as Sprite[];
}

describe("effects delivered by a long step", () => {
  // One 8x step at a 30 Hz render rate, longer than a flash and most of a bolt.
  const longStep = stepSecondsForTimeScale(8) * 8;

  it("shows a muzzle flash on the frame that delivers the shot, then ages it out", () => {
    const towers = towerSnapshots();
    const layer = new TowerSpriteLayer(emptyThemeTextures(), stubGlowTextures());
    layer.ingest(
      towers.map((tower) => ({ ...tower, fireAnimTime: 5 })),
      [],
      1,
      null,
    );
    layer.draw(1, longStep);
    const flash = layer.flashes.children[0] as Sprite;
    expect(flash.visible).toBe(true);
    expect(flash.alpha).toBeCloseTo(0.7, 5);

    layer.draw(1, 0);
    expect(flash.visible).toBe(false);
  });

  it("draws a bolt and a stun mark on the frame that delivers them, then ages them out", () => {
    const layer = effectsLayer();
    layer.ingest([], [{ x1: 0, y1: 0, x2: 50, y2: 0, simSeconds: 1 }], [{ x: 200, y: 200, simSeconds: 1 }], 1);
    layer.draw(1, longStep * 2, [], noEnemyPosition);
    expect(layer.arcs.context.instructions).toHaveLength(4);

    layer.draw(1, 0, [], noEnemyPosition);
    expect(layer.arcs.context.instructions).toHaveLength(0);
  });

  it("draws a death pop on the frame that delivers the death, then ages it out", () => {
    const layer = new EnemySpriteLayer(emptyThemeTextures(), stubGlowTextures());
    layer.ingest([enemySnapshot("minion")]);
    layer.ingest([]);
    layer.draw(1, 1);
    expect(layer.pops.context.instructions).toHaveLength(1);

    layer.draw(1, 0);
    expect(layer.pops.context.instructions).toHaveLength(0);
  });

  it("shows the first frame of a death clip on the frame that delivers the death, then removes it", () => {
    const textures = emptyThemeTextures();
    textures.effects.death = stubTextures(4, 128);
    textures.effects.deathDuration = 0.4;
    const layer = new EnemySpriteLayer(textures, stubGlowTextures());
    layer.ingest([enemySnapshot("minion")]);
    layer.ingest([]);
    layer.draw(1, longStep * 2);
    expect(childSprites(layer.deaths)[0]!.texture).toBe(textures.effects.death[0]);

    layer.draw(1, longStep * 2);
    expect(layer.deaths.children).toHaveLength(0);
  });

  it("shows the discharge frame first, together with the flash at the turret's muzzle", () => {
    const textures = emptyThemeTextures();
    const frames = stubTowerFrames();
    textures.towers.set("basic", frames);
    const towers = towerSnapshots().map((tower) => ({ ...tower, angle: Math.PI / 2 }));
    const layer = new TowerSpriteLayer(textures, stubGlowTextures());
    layer.ingest(towers, [], 1, null);
    layer.draw(1, 0);
    const turret = childSprites(layer.turrets)[0]!;
    expect(turret.texture).toBe(frames.frames[0]);

    const fired = towers.map((tower) => ({ ...tower, fireAnimTime: 5 }));
    layer.ingest(fired, [], 1, null);
    const shown: number[] = [];
    const flashing: boolean[] = [];
    const flash = childSprites(layer.flashes)[0]!;
    for (let frame = 0; frame < 4; frame++) {
      layer.draw(1, frames.duration / 3 + 0.001);
      shown.push(frames.frames.indexOf(turret.texture));
      flashing.push(flash.visible);
    }
    expect(shown).toEqual([1, 2, 0, 0]);
    expect(flashing).toEqual([true, false, false, false]);
    expect(flash.position.x).toBeCloseTo(towers[0]!.x, 6);
    expect(flash.position.y).toBeCloseTo(towers[0]!.y + (GRID_TILE_SIZE * 0.9) / 2, 6);
  });
});

describe("stun marks", () => {
  function drawnMarks(layer: CombatEffectsLayer): number {
    layer.draw(1, 0, [], noEnemyPosition);
    // Two strokes per mark.
    return layer.arcs.context.instructions.length / 2;
  }

  it("keeps one mark per enemy and restarts it on a new stun", () => {
    const layer = effectsLayer();
    for (let snapshot = 0; snapshot < 10; snapshot++) {
      layer.ingest([], undefined, [{ x: snapshot, y: 1, simSeconds: 1, targetId: 7 }], 1);
    }
    layer.ingest([], undefined, [{ x: 1, y: 1, simSeconds: 1, targetId: 8 }], 1);
    expect(drawnMarks(layer)).toBe(2);

    layer.draw(1, 0.2, [], noEnemyPosition);
    layer.ingest([], undefined, [{ x: 1, y: 1, simSeconds: 1.2, targetId: 7 }], 1.2);
    layer.draw(1, 0.2, [], noEnemyPosition);
    expect(drawnMarks(layer)).toBe(1);
  });

  function ringRadius(layer: CombatEffectsLayer, size: number): number {
    const poly = vi.spyOn(layer.arcs, "poly");
    layer.draw(1, 0, [], () => ({ x: 300, y: 400, size }));
    const points = poly.mock.calls[0]![0] as number[];
    let total = 0;
    for (let index = 0; index < points.length; index += 2) {
      total += Math.hypot(points[index]! - 300, points[index + 1]! - 400);
    }
    return total / (points.length / 2);
  }

  it("fits the ring to the drawn size of the enemy it follows", () => {
    for (const type of ["minion", "boss"]) {
      const layer = effectsLayer();
      layer.ingest([], undefined, [{ x: 1, y: 1, simSeconds: 1, targetId: 7 }], 1);
      const size = enemyDrawSize(type);
      // The ring wiggles by up to 2 units.
      expect(Math.abs(ringRadius(layer, size) - enemyStunRadius(size))).toBeLessThan(2);
    }
  });

  it("keep one color while bolts take their tower's", () => {
    const layer = effectsLayer();
    const colors = () =>
      layer.arcs.context.instructions.map((instruction) =>
        instruction.action === "stroke" ? instruction.data.style.color : null,
      );
    layer.ingest([], [{ x1: 0, y1: 0, x2: 50, y2: 0, simSeconds: 1 }], [{ x: 9, y: 9, simSeconds: 1 }], 1);
    layer.draw(1, 0, [], noEnemyPosition);
    expect(colors()[0]).toBe(boltColor);
    expect(colors()).toContain(0x40a0ff);
  });

  it("keeps separate marks for stuns that name no enemy", () => {
    const layer = effectsLayer();
    layer.ingest(
      [],
      undefined,
      [
        { x: 1, y: 1, simSeconds: 1 },
        { x: 90, y: 1, simSeconds: 1 },
      ],
      1,
    );
    expect(drawnMarks(layer)).toBe(2);
  });
});

describe("flyers", () => {
  it("draws, marks and dies at its true position", () => {
    const enemy = enemySnapshot("jet");
    const layer = new EnemySpriteLayer(emptyThemeTextures(), stubGlowTextures());
    layer.ingest([enemy]);
    layer.draw(1, 0);
    const sprite = childSprites(layer.air)[0]!;
    expect([sprite.position.x, sprite.position.y]).toEqual([enemy.x, enemy.y]);
    expect(layer.positionOf(enemy.id, 1)).toEqual({ x: enemy.x, y: enemy.y, size: enemyDrawSize("jet") });

    const circle = vi.spyOn(layer.pops, "circle");
    layer.ingest([]);
    layer.draw(1, 0);
    expect(circle.mock.calls[0]!.slice(0, 2)).toEqual([enemy.x, enemy.y]);
  });

  it("casts its shadow to the south-east, further away and fainter the higher it flies", () => {
    const shadowOf = (type: string) => {
      const enemy = enemySnapshot(type, { angle: 2 });
      const layer = new EnemySpriteLayer(emptyThemeTextures(), stubGlowTextures());
      layer.ingest([enemy]);
      layer.draw(1, 0);
      const shadow = childSprites(layer.airShadows)[0]!;
      const offsetX = shadow.position.x - enemy.x;
      const offsetY = shadow.position.y - enemy.y;
      return { height: enemy.flyingHeight!, shadow, offsetX, offsetY };
    };
    const low = shadowOf("broodwing");
    const high = shadowOf("jet");
    for (const { height, offsetX, offsetY, shadow } of [low, high]) {
      expect(offsetX).toBeCloseTo(0.6 * (4 + 2.2 * height), 6);
      expect(offsetY).toBeCloseTo(0.8 * (4 + 2.2 * height), 6);
      expect(shadow.tint).toBe(0x000000);
      expect(shadow.rotation).toBe(2);
    }
    expect(high.height).toBeGreaterThan(low.height);
    expect(high.shadow.alpha).toBeLessThan(low.shadow.alpha);
  });

  it("beat their wings on the clock, also while they hover", () => {
    const textures = emptyThemeTextures();
    const frames = stubEnemyFrames();
    textures.enemies.set("jet", frames);
    const layer = new EnemySpriteLayer(textures, stubGlowTextures());
    const enemy = enemySnapshot("jet", { gameSeconds: 0 });
    layer.ingest([enemy]);
    layer.ingest([{ ...enemy, gameSeconds: frames.walkingDuration / 2 }]);
    layer.draw(1, 0);
    expect(childSprites(layer.air)[0]!.texture).toBe(frames.walking[4]);
  });
});

describe("walkers", () => {
  const frames = stubEnemyFrames();
  const frameSeconds = frames.walkingDuration / frames.walking.length;
  const start = { x: 100, y: 100, angle: Math.PI, gameSeconds: 10, slowFactor: 1 };

  function walkerLayer(type = "minion") {
    const textures = emptyThemeTextures();
    textures.enemies.set(type, frames);
    const layer = new EnemySpriteLayer(textures, stubGlowTextures());
    let enemy = enemySnapshot(type, start);
    layer.ingest([enemy]);
    const advance = (changes: Partial<EnemySnapshot>) => {
      enemy = { ...enemy, ...changes };
      layer.ingest([enemy]);
      layer.draw(1, 0);
    };
    const sprite = childSprites(layer.ground)[0]!;
    const walkFrame = () => frames.walking.indexOf(sprite.texture);
    const unitsPerSecond = getGameContent().enemies.types[type]!.speed * GRID_TILE_SIZE;
    return { layer, sprite, advance, walkFrame, unitsPerSecond };
  }

  it("face where they walk, without a mirrored image", () => {
    const { sprite, advance } = walkerLayer();
    advance({ angle: 3 });
    expect(sprite.rotation).toBeCloseTo(3, 10);
    expect(sprite.scale.x).toBeGreaterThan(0);
    expect(sprite.scale.y).toBe(sprite.scale.x);
  });

  it("step by the distance walked, one clip per authored duration at base speed", () => {
    for (const type of ["minion", "tank"]) {
      const { advance, walkFrame, unitsPerSecond } = walkerLayer(type);
      const seconds = 3.5 * frameSeconds;
      advance({ x: start.x - unitsPerSecond * seconds });
      expect(walkFrame()).toBe(3);
      // Time alone moves no foot.
      advance({ gameSeconds: 99 });
      expect(walkFrame()).toBe(3);
    }
  });

  it("do not step when thrown, stunned or parked", () => {
    const { advance, walkFrame, unitsPerSecond } = walkerLayer();
    let x = start.x + unitsPerSecond * 0.35;
    advance({ x, thrown: true });
    expect(walkFrame()).toBe(0);
    // A second hit goes against the body's movement, which throws the enemy forward.
    x -= unitsPerSecond * 0.35;
    advance({ x });
    expect(walkFrame()).toBe(0);
    for (let push = 0; push < 400; push++) {
      x -= 0.04;
      advance({ x, parked: true, thrown: false });
    }
    expect(walkFrame()).toBe(0);
    x -= unitsPerSecond * 0.35;
    advance({ x });
    expect(walkFrame()).toBe(0);
    x -= unitsPerSecond * 0.35;
    advance({ x, parked: false, statusEffects: [{ kind: "stun", remaining: 1, magnitude: 1 }] });
    expect(walkFrame()).toBe(0);
    x -= unitsPerSecond * 1.5 * frameSeconds;
    advance({ x, statusEffects: [] });
    expect(walkFrame()).toBe(1);
  });

  it("do not step on the spot when a queue shakes them, and step again after a long way back", () => {
    const { advance, walkFrame, unitsPerSecond } = walkerLayer();
    for (let shake = 0; shake < 200; shake++) advance({ x: start.x + (shake % 2) });
    expect(walkFrame()).toBe(0);
    const pushedBack = start.x + unitsPerSecond;
    advance({ x: pushedBack });
    // At most a quarter of a tile of the way back is slid over before the feet move.
    advance({ x: pushedBack - GRID_TILE_SIZE / 4 - unitsPerSecond * 1.5 * frameSeconds });
    expect(walkFrame()).toBe(1);
  });

  it("still step when a heavy slow makes each snapshot's movement tiny", () => {
    const { advance, walkFrame, unitsPerSecond } = walkerLayer();
    const crawl = 0.02;
    for (let distance = 0; distance < unitsPerSecond * 1.5 * frameSeconds; distance += crawl) {
      advance({ x: start.x - distance, slowFactor: 0.1 });
    }
    expect(walkFrame()).toBe(1);
  });

  it("dip briefly on a hit over the running frame, at most four times a second", () => {
    const { sprite, advance } = walkerLayer();
    const fullScale = enemyDrawSize("minion") / frames.walking[0]!.width;
    advance({ gameSeconds: 10, hitAnimTime: 10 });
    expect(sprite.scale.x / fullScale).toBeCloseTo(0.92, 6);
    expect(sprite.texture).toBe(frames.walking[0]);
    expect(sprite.tint).toBe(0xffffff);
    advance({ gameSeconds: 10.13 });
    expect(sprite.scale.x / fullScale).toBe(1);
    // A second hit inside a quarter second does not dip again.
    advance({ gameSeconds: 10.2, hitAnimTime: 10.2 });
    expect(sprite.scale.x / fullScale).toBe(1);
    advance({ gameSeconds: 10.26, hitAnimTime: 10.26 });
    expect(sprite.scale.x / fullScale).toBeCloseTo(0.92, 6);
  });

  it("cast a shadow of the current frame with the same rotation and scale", () => {
    const { layer, sprite, advance, unitsPerSecond } = walkerLayer();
    advance({ x: start.x - unitsPerSecond * 2.5 * frameSeconds, hitAnimTime: 10 });
    const shadow = childSprites(layer.groundShadows)[0]!;
    expect(shadow.texture).toBe(sprite.texture);
    expect(shadow.rotation).toBe(sprite.rotation);
    expect(shadow.scale.x).toBe(sprite.scale.x);
    expect(shadow.position.x).toBeGreaterThan(sprite.position.x);
    expect(shadow.position.y).toBeGreaterThan(sprite.position.y);
  });

  it("carry marks that fit their drawn size", () => {
    for (const type of ["runner", "boss"]) {
      const enemy = enemySnapshot(type, { hp: 1, maxHp: 10 });
      const size = enemyDrawSize(type);
      const layer = new EnemySpriteLayer(emptyThemeTextures(), stubGlowTextures());
      layer.ingest([enemy]);
      const rect = vi.spyOn(layer.bars, "rect");
      layer.draw(1, 0);
      expect(childSprites(layer.ground)[0]!.width).toBeCloseTo(size, 6);
      const [left, top, width] = rect.mock.calls[0]!;
      expect(left).toBeCloseTo(enemy.x - enemyBarWidth(size) / 2 - 0.5, 6);
      expect(top).toBeCloseTo(enemy.y + enemyBarTop(size) - 0.5, 6);
      expect(width).toBeCloseTo(enemyBarWidth(size) + 1, 6);
      if (type === "boss") expect(layer.labels.children[0]!.position.y).toBe(enemy.y + enemyLabelBottom(size));
      const circle = vi.spyOn(layer.pops, "circle");
      layer.ingest([]);
      layer.draw(1, 1);
      expect(circle.mock.calls[0]![2]).toBeLessThanOrEqual(enemyDeathSize(size) / 2);
    }
  });
});

describe("a death clip", () => {
  it("replaces the ring at the size of the enemy, and leaves the Last Stand ring", () => {
    const textures = emptyThemeTextures();
    textures.effects.death = stubTextures(4, 128);
    textures.effects.deathDuration = 0.4;
    const layer = new EnemySpriteLayer(textures, stubGlowTextures());
    const enemy = enemySnapshot("boss");
    layer.ingest([enemy]);
    layer.ingest([]);
    layer.addShockwave(5, 6, 90);
    layer.draw(1, 0);
    const [clip] = childSprites(layer.deaths);
    expect([clip!.position.x, clip!.position.y]).toEqual([enemy.x, enemy.y]);
    expect(clip!.width).toBeCloseTo(enemyDeathSize(enemyDrawSize("boss")), 6);
    expect(layer.pops.context.instructions).toHaveLength(1);
  });
});

describe("shots", () => {
  const projectile: ProjectileSnapshot = {
    id: 3,
    x: 10,
    y: 20,
    radius: 5,
    color: "#ff8000",
    icon: "",
    angle: 1.2,
    shotType: "cannon",
  };

  it("draws the tower's art untinted in its flight direction over a smaller tinted glow", () => {
    const textures = emptyThemeTextures();
    const frames = stubTowerFrames();
    textures.towers.set("cannon", frames);
    const layer = effectsLayer(textures);
    layer.ingest([projectile], undefined, undefined, 1);
    layer.draw(1, 0, [], noEnemyPosition);
    const shot = childSprites(layer.shots)[0]!;
    const glow = childSprites(layer.projectileGlows)[0]!;
    expect(shot.texture).toBe(frames.shot);
    expect(shot.width).toBeCloseTo(20, 6);
    expect(shot.rotation).toBeCloseTo(1.2, 10);
    expect(shot.tint).toBe(0xffffff);
    expect(glow.tint).toBe(0xff8000);
    expect(glow.width).toBeLessThan(shot.width);
    // An additive shot would lose its dark outline.
    expect(layer.shots.blendMode).not.toBe("add");
    expect(layer.projectileGlows.blendMode).toBe("add");

    layer.ingest([{ ...projectile, angle: 1.6 }], undefined, undefined, 1);
    layer.draw(0.5, 0, [], noEnemyPosition);
    expect(shot.rotation).toBeCloseTo(1.4, 10);

    layer.ingest([], undefined, undefined, 1);
    expect(layer.shots.children).toHaveLength(0);
    expect(layer.projectileGlows.children).toHaveLength(0);
  });

  it("stays a glow of the old size in a theme without shot art", () => {
    const layer = effectsLayer();
    layer.ingest([projectile], undefined, undefined, 1);
    layer.draw(1, 0, [], noEnemyPosition);
    expect(layer.shots.children).toHaveLength(0);
    expect(childSprites(layer.projectileGlows)[0]!.width).toBeCloseTo(16, 6);
  });
});

describe("projectile trails", () => {
  it("follow the speed at 1x and keep their length when one step crosses several tiles", () => {
    const projectile: ProjectileSnapshot = {
      id: 1,
      x: 100,
      y: 100,
      radius: 3,
      color: "#ff8a4d",
      icon: "",
      angle: 0,
      shotType: "basic",
    };
    const tailBehind = (stepLength: number): number => {
      const layer = effectsLayer();
      layer.ingest([projectile], undefined, undefined, 1);
      layer.ingest([{ ...projectile, x: projectile.x + stepLength }], undefined, undefined, 1);
      const moveTo = vi.spyOn(layer.trails, "moveTo");
      layer.draw(1, 0, [], noEnemyPosition);
      const [tailX, tailY] = moveTo.mock.calls[0]!;
      expect(tailY).toBe(projectile.y);
      return projectile.x + stepLength - tailX;
    };
    expect(tailBehind(5)).toBeCloseTo(8, 6);
    expect(tailBehind(60)).toBeLessThan(GRID_TILE_SIZE);
    expect(tailBehind(120)).toBeCloseTo(tailBehind(60), 6);
  });
});

describe("particles", () => {
  const particle = { x: 1, y: 2, color: "#00ff00", size: 3, opacity: 1 };

  it("keeps a particle's chip, rotation and size when its pool slot changes", () => {
    const textures = emptyThemeTextures();
    textures.effects.chips = stubTextures(3, 128);
    const layer = effectsLayer(textures);
    layer.draw(
      1,
      0,
      [11, 12, 13].map((id) => ({ ...particle, id })),
      noEnemyPosition,
    );
    const sprites = childSprites(layer.particles);
    expect(new Set(sprites.map((sprite) => sprite.texture)).size).toBe(3);
    expect(new Set(sprites.map((sprite) => sprite.rotation)).size).toBe(3);
    const before = { texture: sprites[1]!.texture, rotation: sprites[1]!.rotation };
    expect(sprites[1]!.tint).toBe(0x00ff00);
    expect(sprites[1]!.width).toBeLessThan(particle.size * 2.4 * Math.SQRT2);

    layer.draw(1, 0, [{ ...particle, id: 12 }], noEnemyPosition);
    expect({ texture: sprites[0]!.texture, rotation: sprites[0]!.rotation }).toEqual(before);
  });

  it("stays the soft dot in a theme without chips", () => {
    const glow = stubGlowTextures();
    const layer = new CombatEffectsLayer(emptyThemeTextures(), glow, boltColor);
    layer.draw(1, 0, [{ ...particle, id: 1 }], noEnemyPosition);
    const sprite = childSprites(layer.particles)[0]!;
    expect(sprite.texture).toBe(glow.softDot);
    expect(sprite.width).toBeCloseTo(particle.size * 2.4, 6);
  });
});

describe("towers", () => {
  function towerLayer(frames = stubTowerFrames(), overrides: Partial<TowerSnapshot> = {}) {
    const textures = emptyThemeTextures();
    textures.towers.set("basic", frames);
    const glow = stubGlowTextures();
    const layer = new TowerSpriteLayer(textures, glow);
    const towers = towerSnapshots().map((tower) => ({ ...tower, angle: 0.7, ...overrides }));
    layer.ingest(towers, [], 1, null);
    layer.draw(1, 0);
    return { layer, glow, frames, tower: towers[0]!, towers };
  }

  it("turns the turret on a mount that stays put, each at its own size", () => {
    const { layer, frames, tower } = towerLayer();
    const mount = childSprites(layer.mounts)[0]!;
    const turret = childSprites(layer.turrets)[0]!;
    expect(mount.texture).toBe(frames.mount);
    expect(mount.rotation).toBe(0);
    expect(mount.scale.x * 256).toBeCloseTo(GRID_TILE_SIZE, 6);
    expect([mount.position.x, mount.position.y]).toEqual([tower.x, tower.y]);
    expect(turret.rotation).toBeCloseTo(0.7, 10);
    expect(turret.scale.x * 256).toBeCloseTo(32.4, 6);
  });

  it("eases to a new heading, but already points there when it fires", () => {
    const { layer, towers } = towerLayer();
    const turret = childSprites(layer.turrets)[0]!;
    const ingest = (changes: Partial<TowerSnapshot>) =>
      layer.ingest(
        towers.map((tower) => ({ ...tower, ...changes })),
        [],
        1,
        null,
      );
    ingest({ angle: 1.7 });
    layer.draw(0.5, 0);
    expect(turret.rotation).toBeCloseTo(1.2, 10);
    ingest({ angle: 2.7, fireAnimTime: 5 });
    layer.draw(0, 0);
    expect(turret.rotation).toBeCloseTo(2.7, 10);
  });

  it("casts a shadow without the flash and without the fired shot", () => {
    const { layer, frames, towers } = towerLayer();
    layer.ingest(
      towers.map((tower) => ({ ...tower, fireAnimTime: 5 })),
      [],
      1,
      null,
    );
    layer.draw(1, 0);
    expect(childSprites(layer.turrets)[0]!.texture).toBe(frames.frames[1]);
    const shadow = childSprites(layer.turretShadows)[0]!;
    expect(shadow.texture).toBe(frames.frames[2]);
    expect(shadow.rotation).toBeCloseTo(0.7, 10);
    expect(childSprites(layer.mountShadows)[0]!.texture).toBe(frames.mount);
  });

  it("fades mount and turret of a ghost and drops both shadows", () => {
    const ghostOpacity = getGameContent().towers.tuning.ghostOpacity;
    const { layer, towers } = towerLayer(stubTowerFrames(), { isGhost: true });
    expect(childSprites(layer.mounts)[0]!.alpha).toBe(ghostOpacity);
    expect(childSprites(layer.turrets)[0]!.alpha).toBe(ghostOpacity);
    expect(childSprites(layer.mountShadows)[0]!.visible).toBe(false);
    expect(childSprites(layer.turretShadows)[0]!.visible).toBe(false);

    layer.ingest(
      towers.map((tower) => ({ ...tower, isGhost: false })),
      [],
      1,
      null,
    );
    layer.draw(1, 0);
    expect(childSprites(layer.mounts)[0]!.alpha).toBe(1);
    expect(childSprites(layer.mountShadows)[0]!.visible).toBe(true);
    expect(childSprites(layer.turretShadows)[0]!.visible).toBe(true);
  });

  it("draws a mount without a turret alone, and a turret without a mount alone", () => {
    const wall = towerLayer(stubTowerFrames({ frames: [], duration: 0, shot: null })).layer;
    expect(wall.mounts.children).toHaveLength(1);
    expect(childSprites(wall.turrets)[0]!.visible).toBe(false);
    expect(childSprites(wall.turretShadows)[0]!.visible).toBe(false);

    const { layer, frames } = towerLayer(stubTowerFrames({ mount: null }));
    expect(layer.mounts.children).toHaveLength(0);
    expect(childSprites(layer.turrets)[0]!.texture).toBe(frames.frames[0]);
    expect(childSprites(layer.turrets)[0]!.tint).toBe(0xffffff);
  });

  it("draws the tinted dot at turret size only for a type with neither mount nor turret", () => {
    const { layer, glow } = towerLayer(stubTowerFrames({ mount: null, frames: [] }));
    const sprite = childSprites(layer.turrets)[0]!;
    expect(sprite.visible).toBe(true);
    expect(sprite.texture).toBe(glow.softDot);
    expect(sprite.scale.x).toBeCloseTo((GRID_TILE_SIZE * 0.9) / glow.softDot.width, 10);
    expect(sprite.tint).not.toBe(0xffffff);
  });

  it("draws sentries smaller, without a mount, with a shadow", () => {
    const textures = emptyThemeTextures();
    textures.towers.set("sniper", stubTowerFrames());
    const layer = new TowerSpriteLayer(textures, stubGlowTextures());
    const sentry = { x: 50, y: 60, tileX: 1, tileY: 1, angle: 0, fireAnimTime: 0, sprite: "sniper" as const };
    layer.ingest([], [sentry], 1, null);
    layer.draw(1, 0);
    expect(layer.mounts.children).toHaveLength(0);
    expect(childSprites(layer.turrets)[0]!.width).toBeCloseTo(GRID_TILE_SIZE * 0.5, 6);
    expect(childSprites(layer.turretShadows)[0]!.visible).toBe(true);
  });

  it("keeps the damage bar clear of the pips of the tower one tile north", () => {
    const { layer, towers } = towerLayer();
    const circle = vi.spyOn(layer.marks, "circle");
    const rect = vi.spyOn(layer.marks, "rect");
    layer.ingest(
      towers.map((tower) => ({ ...tower, level: 2, health: 5, maxHealth: 10 })),
      [],
      1,
      null,
    );
    layer.draw(1, 0);
    const pipY = circle.mock.calls[0]![1];
    const barTop = rect.mock.calls[0]![1];
    expect(pipY).toBe(towers[0]!.y + 12);
    expect(barTop).toBe(towers[0]!.y - 20);
    const pipRadiusWithOutline = 2.375;
    expect(barTop).toBeGreaterThan(pipY - GRID_TILE_SIZE + pipRadiusWithOutline);
  });

  it("removes every sprite of a sold tower", () => {
    const { layer } = towerLayer();
    layer.ingest([], [], 1, null);
    for (const container of [layer.mounts, layer.mountShadows, layer.turrets, layer.turretShadows, layer.flashes]) {
      expect(container.children).toHaveLength(0);
    }
  });
});

describe("theme textures", () => {
  const frame = (content: string) => ({ svg: `<svg viewBox="0 0 1 1">${content}</svg>` });
  const theme = {
    ...mockDefaultTheme,
    towers: {
      basic: {
        name: "Basic",
        color: "#8fbc8f",
        icon: "",
        mount: "<rect width='36' height='36'/>",
        animation: { duration: 0.3, referenceImages: [frame("<path/>"), frame("<circle/>"), frame("<path/>")] },
        shot: "<circle r='4'/>",
      },
    },
    enemies: {
      minion: {
        name: "Minion",
        color: "#e85a6a",
        shape: "circle",
        walking: { duration: 1, referenceImages: [frame("<path/>")] },
      },
      boss: {
        name: "Boss",
        color: "#e85a6a",
        shape: "circle",
        walking: { duration: 1, referenceImages: [frame("<path/>")] },
      },
    },
    effects: { chips: ["<rect/>"], death: { duration: 0.4, referenceImages: [frame("<circle/>"), frame("<rect/>")] } },
  };

  afterEach(() => {
    Reflect.deleteProperty(HTMLImageElement.prototype, "decode");
  });

  function stubImageDecode() {
    const decode = vi.fn(() => Promise.resolve());
    HTMLImageElement.prototype.decode = decode;
    return decode;
  }

  it("gets no frames from art the browser cannot decode", async () => {
    // jsdom has no Image.decode, so every frame takes the failure path.
    const { towers, enemies, effects } = await buildThemeTextures(theme, {}, {});
    expect(towers.get("basic")).toMatchObject({ mount: null, frames: [], shot: null });
    expect(enemies.get("minion")!.walking).toEqual([]);
    expect(effects).toMatchObject({ chips: [], death: [] });
  });

  it("draws large sprites and deaths denser on a dense display, and small ones small, all with mipmaps", async () => {
    stubImageDecode();
    for (const [pixelRatio, largeSize] of [
      [1, 256],
      [2, 512],
    ] as const) {
      const textures = await buildThemeTextures(theme, {}, {}, pixelRatio);
      const basic = textures.towers.get("basic")!;
      const boss = textures.enemies.get("boss")!.walking[0]!;
      const minion = textures.enemies.get("minion")!.walking[0]!;
      const small = [basic.shot!, textures.effects.chips[0]!];
      const large = [basic.mount!, basic.frames[0]!, boss, ...textures.effects.death];
      expect(large.map((texture) => texture.width)).toEqual(Array(5).fill(largeSize));
      expect(minion.width).toBe(256);
      expect(small.map((texture) => texture.width)).toEqual([128, 128]);
      for (const texture of [basic.mount!, minion, ...small]) expect(texture.source.autoGenerateMipmaps).toBe(true);
      destroyThemeTextures(textures);
    }
  });

  it("shares one texture between identical frames and destroys it once", async () => {
    const decode = stubImageDecode();
    const textures = await buildThemeTextures(theme, {}, {});
    const [rest, discharge, settle] = textures.towers.get("basic")!.frames;
    expect(settle).toBe(rest);
    expect(discharge).not.toBe(rest);
    // The minion and the boss share their art, color and, at pixel ratio 1, their size.
    expect(textures.enemies.get("boss")!.walking[0]).toBe(textures.enemies.get("minion")!.walking[0]);
    // Mount, two turret frames, shot, the walk frame, the chip, and two death frames.
    expect(decode).toHaveBeenCalledTimes(8);
    const destroy = vi.spyOn(rest!, "destroy");
    destroyThemeTextures(textures);
    expect(destroy).toHaveBeenCalledTimes(1);
  });
});
