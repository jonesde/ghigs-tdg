/** @vitest-environment node */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { EnemyMotion } from "@/render/enemyMotion.js";
import type { Enemy } from "@/sim/enemies/Enemy.js";
import type { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import type { EnemySnapshot } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import type { Tower } from "@/sim/towers/Tower.js";
import { freshEngine, pinEnemy } from "../../helpers/simFixtures";

const stepSeconds = 1 / 60;

function quietEngine(mapIndex = 0): GameEngine {
  const engine = freshEngine(mapIndex);
  engine.runState.state = GameState.PLAYING;
  engine.waveManager!.update = () => {};
  engine.baseDefense!.update = () => {};
  return engine;
}

function spawnSturdy(engine: GameEngine, type: string): Enemy {
  const enemy = engine.enemyManager!.spawn(type, 1, 0, 1)!;
  enemy.maxHp = 1e9;
  enemy.hp = 1e9;
  return enemy;
}

function runUntil(engine: GameEngine, seconds: number, done: () => boolean): void {
  for (let elapsed = 0; elapsed < seconds; elapsed += stepSeconds) {
    if (done()) return;
    engine.update(stepSeconds);
  }
  throw new Error(`not reached in ${seconds} seconds`);
}

function angleBetween(first: number, second: number): number {
  return Math.abs(Math.atan2(Math.sin(first - second), Math.cos(first - second)));
}

function shipped(engine: GameEngine, enemy: Enemy): EnemySnapshot {
  return buildSnapshot(engine, 0).enemies.find((snapshot) => snapshot.id === enemy.id)!;
}

function shipsParked(engine: GameEngine, enemy: Enemy): boolean {
  return shipped(engine, enemy).parked;
}

// What neighbors do to a body during the physics step, after the crowd gave it its velocity.
function push(enemy: Enemy, angle: number, speed: number, seconds = stepSeconds): void {
  for (let elapsed = 0; elapsed < seconds; elapsed += stepSeconds) {
    enemy.body!.setLinvel({ x: Math.cos(angle) * speed, y: Math.sin(angle) * speed }, true);
    enemy.postPhysics(stepSeconds);
  }
  expect(angleBetween(enemy.moveAngle, angle)).toBeLessThan(1e-4);
}

function buildWallAhead(engine: GameEngine, distanceToBase: number): Tower {
  const grid = engine.grid!;
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      if (!grid.isPath(tileX, tileY)) continue;
      if (engine.enemyManager!.distanceToBase(tileX, tileY) !== distanceToBase) continue;
      const tower = engine.towerManager!.build("sturdyWall", tileX, tileY, engine.persistState, grid, 0);
      if (!tower) throw new Error(`cannot build at ${tileX},${tileY}`);
      tower.health = 1e9;
      return tower;
    }
  }
  throw new Error(`no lane tile ${distanceToBase} steps from the base`);
}

beforeEach(() => {
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

describe("the heading an enemy is drawn at", () => {
  it("follows the walking direction around the corners of a lane", () => {
    const engine = quietEngine();
    const enemy = spawnSturdy(engine, "runner");
    const headings: number[] = [];
    runUntil(engine, 120, () => {
      if (enemy.gameSeconds > 0.5 && !enemy.attackingBase) {
        // It turns with its body through a corner, a moment behind it.
        expect(angleBetween(enemy.facingAngle, enemy.moveAngle)).toBeLessThan(0.6);
        headings.push(enemy.facingAngle);
      }
      return enemy.attackingBase;
    });
    expect(Math.max(...headings.map((heading) => angleBetween(heading, headings[0]!)))).toBeGreaterThan(1);
    engine.dispose();
  });

  it.each(["minion", "flyer"])("holds while a knockback throws a %s backward", (type) => {
    const engine = quietEngine();
    const enemy = spawnSturdy(engine, type);
    runUntil(engine, 5, () => enemy.gameSeconds > 1.5);
    const facingBefore = enemy.facingAngle;
    enemy.applyKnockback(engine.grid!.tileSize);
    expect(enemy.ballisticTimer).toBeGreaterThan(0);
    let thrownTicks = 0;
    runUntil(engine, 2, () => {
      if (enemy.ballisticTimer > 0 && angleBetween(enemy.moveAngle, facingBefore) > 3) thrownTicks++;
      expect(angleBetween(enemy.facingAngle, facingBefore)).toBeLessThan(0.3);
      return enemy.ballisticTimer <= 0;
    });
    expect(thrownTicks).toBeGreaterThan(2);
    engine.dispose();
  });

  it("ships an enemy as thrown until its knockback ends, however many hits throw it", () => {
    const engine = quietEngine();
    const enemy = spawnSturdy(engine, "minion");
    runUntil(engine, 5, () => enemy.gameSeconds > 1.5);
    expect(shipped(engine, enemy).thrown).toBe(false);
    const motion = new EnemyMotion(shipped(engine, enemy));
    const walkFrame = () => motion.walkFrameIndex(shipped(engine, enemy), 1, 60);
    enemy.applyKnockback(engine.grid!.tileSize * 0.6);
    engine.update(stepSeconds);
    motion.observe(shipped(engine, enemy));
    // The body moves backward now, so this one throws the enemy forward.
    const distanceBefore = Math.hypot(enemy.x, enemy.y);
    enemy.applyKnockback(engine.grid!.tileSize * 0.6);
    while (enemy.ballisticTimer > 0) {
      expect(shipped(engine, enemy).thrown).toBe(true);
      expect(walkFrame()).toBe(0);
      engine.update(stepSeconds);
      if (enemy.ballisticTimer > 0) motion.observe(shipped(engine, enemy));
    }
    expect(Math.hypot(enemy.x, enemy.y)).toBeGreaterThan(distanceBefore);
    expect(shipped(engine, enemy).thrown).toBe(false);
    engine.dispose();
  });

  it("holds while stunned", () => {
    const engine = quietEngine();
    const enemy = spawnSturdy(engine, "minion");
    runUntil(engine, 5, () => enemy.gameSeconds > 1);
    const facingBefore = enemy.facingAngle;
    enemy.applyUncappedStun(1);
    push(enemy, facingBefore + Math.PI, 40);
    expect(enemy.facingAngle).toBe(facingBefore);
    engine.dispose();
  });

  // Spawn lanes of catalog maps: 0 leaves to the south, 24 to the west.
  it.each([
    [0, Math.PI / 2],
    [24, Math.PI],
  ])("points along the lane from the first snapshot on map %i", (mapIndex, laneAngle) => {
    const engine = quietEngine(mapIndex);
    const enemies = ["runner", "tank", "flyer"].map((type) => spawnSturdy(engine, type));
    // A death releases an enemy from the queue after the movement of its tick, so the first
    // snapshot can come before the enemy ever moved.
    for (let tick = 0; tick < 20; tick++) {
      const snapshots = buildSnapshot(engine, 0).enemies;
      expect(snapshots).toHaveLength(enemies.length);
      for (const { type, angle } of snapshots) expect(angleBetween(angle, laneAngle), type).toBeLessThan(0.8);
      engine.update(stepSeconds);
    }
    engine.dispose();
  });

  it.each([0, 4, 20])("follows the ground a runner covers behind slow tanks on map %i", (mapIndex) => {
    const engine = quietEngine(mapIndex);
    const order = [...Array<string>(6).fill("tank"), ...Array<string>(8).fill("runner")];
    const tracked: { enemy: Enemy; x: number; y: number; slid: number }[] = [];
    let longestSlide = 0;
    for (let tick = 0; tick < 60 * 14; tick++) {
      if (tick % 24 === 0 && tracked.length < order.length) {
        const enemy = spawnSturdy(engine, order[tracked.length]!);
        tracked.push({ enemy, x: enemy.x, y: enemy.y, slid: 0 });
      }
      engine.update(stepSeconds);
      for (const entry of tracked) {
        const { enemy } = entry;
        const movedAngle = Math.atan2(enemy.y - entry.y, enemy.x - entry.x);
        const moved = Math.hypot(enemy.x - entry.x, enemy.y - entry.y);
        entry.x = enemy.x;
        entry.y = enemy.y;
        const slides = moved > 0.05 && !enemy.attackingBase && angleBetween(movedAngle, enemy.facingAngle) > 0.7;
        entry.slid = slides ? entry.slid + moved : 0;
        longestSlide = Math.max(longestSlide, entry.slid);
      }
    }
    // An eighth of a tile, which is too short to see as walking sideways.
    expect(longestSlide).toBeLessThan(engine.grid!.tileSize / 8);
    engine.dispose();
  });

  it("starts a summoned minion with the heading of its boss", () => {
    const engine = quietEngine();
    const boss = spawnSturdy(engine, "boss");
    boss.facingAngle = -2;
    (engine as unknown as { spawnSummonedMinion(host: Enemy): void }).spawnSummonedMinion(boss);
    expect(engine.enemyManager!.enemies.find((enemy) => enemy.summonedBy === boss.id)!.facingAngle).toBe(-2);
    engine.dispose();
  });

  it("ignores the slow push of a queue, and turns with a body at walking speed", () => {
    const engine = quietEngine();
    const enemy = spawnSturdy(engine, "minion");
    runUntil(engine, 5, () => enemy.gameSeconds > 1);
    const facingBefore = enemy.facingAngle;
    const walkingSpeed = enemy.speed * engine.grid!.tileSize;
    push(enemy, facingBefore + Math.PI / 2, walkingSpeed * 0.1, 1);
    expect(enemy.facingAngle).toBe(facingBefore);
    push(enemy, facingBefore + Math.PI / 2, walkingSpeed * 0.9, 0.5);
    expect(angleBetween(enemy.facingAngle, enemy.moveAngle)).toBeLessThan(0.05);
    engine.dispose();
  });

  it("points at the besieged tower, whatever pushes the parked enemy", () => {
    const engine = quietEngine();
    const wall = buildWallAhead(engine, 8);
    const enemy = spawnSturdy(engine, "runner");
    runUntil(engine, 120, () => enemy.motionLock === "park" && enemy.blockedByTower === wall);
    const towardWall = () => Math.atan2(wall.y - enemy.y, wall.x - enemy.x);
    expect(enemy.facingAngle).toBeCloseTo(towardWall(), 6);
    push(enemy, towardWall() + Math.PI, 40);
    expect(shipsParked(engine, enemy)).toBe(true);
    expect(enemy.facingAngle).toBeCloseTo(towardWall(), 6);
    engine.dispose();
  });

  it("does not turn when pushed on a commander's hold tile", () => {
    const engine = quietEngine();
    const enemy = spawnSturdy(engine, "minion");
    runUntil(engine, 5, () => enemy.gameSeconds > 1);
    expect(shipsParked(engine, enemy)).toBe(false);
    enemy.applyRoute([enemy.currentTile()], "hold");
    runUntil(engine, 5, () => enemy.motionLock === "park");
    const facingBefore = enemy.facingAngle;
    push(enemy, facingBefore + Math.PI, 40);
    expect(enemy.facingAngle).toBe(facingBefore);
    expect(shipsParked(engine, enemy)).toBe(true);
    engine.dispose();
  });

  it("does not spin a flyer parked right above its tower", () => {
    const engine = quietEngine();
    const wall = buildWallAhead(engine, 8);
    const flyer = spawnSturdy(engine, "flyer");
    flyer.applySiege(wall);
    flyer.motionLock = "park";
    flyer.facingAngle = 1;
    for (const offset of [-2, 2]) {
      pinEnemy(flyer, wall.x + offset, wall.y);
      flyer.postPhysics(stepSeconds);
      expect(flyer.facingAngle).toBe(1);
    }
    pinEnemy(flyer, wall.x - 25, wall.y);
    flyer.postPhysics(stepSeconds);
    expect(flyer.facingAngle).toBeCloseTo(0, 6);
    engine.dispose();
  });

  it.each(["runner", "jet"])("points a %s at the base it attacks", (type) => {
    const engine = quietEngine();
    const grid = engine.grid!;
    const enemy = spawnSturdy(engine, type);
    runUntil(engine, 120, () => enemy.attackingBase);
    const facesBase = () => {
      const reach = grid.tileSize;
      const ahead = grid.worldToTile(
        enemy.x + Math.cos(enemy.facingAngle) * reach,
        enemy.y + Math.sin(enemy.facingAngle) * reach,
      );
      return grid.isBase(ahead.x, ahead.y);
    };
    expect(facesBase()).toBe(true);
    expect(shipsParked(engine, enemy)).toBe(true);
    push(enemy, enemy.facingAngle + Math.PI, 40);
    expect(facesBase()).toBe(true);
    enemy.applyKnockback(grid.tileSize * 0.5);
    runUntil(engine, 2, () => enemy.ballisticTimer <= 0);
    expect(facesBase()).toBe(true);
    engine.dispose();
  });
});
