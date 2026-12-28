/** @vitest-environment node */
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Enemy } from "@/sim/enemies/Enemy.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import type { Tower } from "@/sim/towers/Tower.js";
import { createTestPersistState, createTestThemeBundle, MockHostBindings } from "../../helpers/mock-stores.js";

const stepSeconds = 2 / 60;

function quietEngine(mapIndex: number): GameEngine {
  const engine = new GameEngine(createTestPersistState(), createTestThemeBundle(), new MockHostBindings(), mapIndex);
  engine.loadMap(mapIndex);
  engine.runState.state = GameState.PLAYING;
  engine.waveManager!.update = () => {};
  engine.baseDefense!.update = () => {};
  return engine;
}

function buildWall(engine: GameEngine, tileX: number, tileY: number): Tower {
  const tower = engine.towerManager!.build("basic", tileX, tileY, engine.persistState, engine.grid!, 0);
  if (!tower) throw new Error(`cannot build at ${tileX},${tileY}`);
  return tower;
}

function spawnSturdy(engine: GameEngine, type: string, spawnIndex = 0): Enemy {
  const enemy = engine.enemyManager!.spawn(type, 1, spawnIndex, 1)!;
  enemy.maxHp = 1e9;
  enemy.hp = 1e9;
  return enemy;
}

function runUntil(engine: GameEngine, seconds: number, done: () => boolean): boolean {
  for (let elapsed = 0; elapsed < seconds; elapsed += stepSeconds) {
    if (done()) return true;
    engine.update(stepSeconds);
  }
  return done();
}

// Map 0 is one tile wide, so a wall on any path tile seals it.
function laneTile(engine: GameEngine, distanceToBase: number): { x: number; y: number } {
  const grid = engine.grid!;
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      if (!grid.isPath(tileX, tileY)) continue;
      if (engine.enemyManager!.distanceToBase(tileX, tileY) === distanceToBase) return { x: tileX, y: tileY };
    }
  }
  throw new Error(`no lane tile ${distanceToBase} steps from the base`);
}

beforeEach(() => {
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

describe("a single wall across the lane", () => {
  it.each([
    [7, 5, 7],
    [13, 16, 6],
    [23, 5, 15],
    [23, 21, 15],
    [25, 15, 6],
    [35, 6, 15],
    [35, 16, 15],
  ])("falls to the enemies it holds up on map %i at %i,%i", (mapIndex, tileX, tileY) => {
    const engine = quietEngine(mapIndex);
    const wall = buildWall(engine, tileX, tileY);
    engine.update(stepSeconds);
    const sealedSpawns = engine
      .grid!.spawns.map((spawn, spawnIndex) => ({ spawn, spawnIndex }))
      .filter(({ spawn }) => engine.enemyManager!.distanceToBase(spawn.x, spawn.y) < 0);
    expect(sealedSpawns.length).toBeGreaterThan(0);
    for (const { spawnIndex } of sealedSpawns) spawnSturdy(engine, "minion", spawnIndex);
    expect(runUntil(engine, 300, () => wall.isGhost)).toBe(true);
    engine.dispose();
  });

  it("is reached again by a body that trails its crowd agent", () => {
    const engine = quietEngine(0);
    const wallTile = laneTile(engine, 8);
    const wall = buildWall(engine, wallTile.x, wallTile.y);
    const enemy = spawnSturdy(engine, "runner");
    wall.health = 1e9;
    expect(runUntil(engine, 200, () => enemy.blockedByTower === wall)).toBe(true);
    const awayX = Math.sign(Math.round((enemy.x - wall.x) / engine.grid!.tileSize));
    const awayY = Math.sign(Math.round((enemy.y - wall.y) / engine.grid!.tileSize));
    enemy.body!.setTranslation({ x: enemy.x + awayX * 5, y: enemy.y + awayY * 5 }, true);
    engine.update(stepSeconds);
    expect(enemy.blockedByTower).toBeNull();
    expect(runUntil(engine, 5, () => enemy.blockedByTower === wall)).toBe(true);
    engine.dispose();
  });
});

describe("a second wall built in front of besiegers", () => {
  function besiegedLane() {
    const engine = quietEngine(0);
    const firstTile = laneTile(engine, 8);
    const secondTile = laneTile(engine, 15);
    const firstWall = buildWall(engine, firstTile.x, firstTile.y);
    const enemies = ["minion", "minion", "minion"].map((type) => spawnSturdy(engine, type));
    runUntil(engine, 3, () => false);
    return { engine, firstWall, secondTile, enemies };
  }

  it("is attacked, and then so is the first", () => {
    const { engine, firstWall, secondTile, enemies } = besiegedLane();
    expect(enemies.every((enemy) => enemy.siegeTower === firstWall)).toBe(true);
    const secondWall = buildWall(engine, secondTile.x, secondTile.y);
    expect(runUntil(engine, 200, () => secondWall.isGhost)).toBe(true);
    expect(firstWall.isGhost).toBe(false);
    expect(runUntil(engine, 200, () => firstWall.isGhost)).toBe(true);
    engine.dispose();
  });

  it("does not retarget a siege the commander ordered", () => {
    const { engine, firstWall, secondTile, enemies } = besiegedLane();
    const ordered = enemies[0]!;
    ordered.applySiege(firstWall);
    const secondWall = buildWall(engine, secondTile.x, secondTile.y);
    runUntil(engine, 5, () => false);
    expect(ordered.siegeTower).toBe(firstWall);
    expect(enemies[1]!.siegeTower).toBe(secondWall);
    engine.dispose();
  });
});

describe("a besieged tower the player removes", () => {
  it.each(["sell", "cancel"])("lets its ground besiegers walk on after a %s", (removal) => {
    const engine = quietEngine(0);
    const wallTile = laneTile(engine, 14);
    const wall = buildWall(engine, wallTile.x, wallTile.y);
    const enemy = spawnSturdy(engine, "tank");
    wall.health = 1e9;
    expect(runUntil(engine, 200, () => enemy.motionLock === "park" && enemy.blockedByTower === wall)).toBe(true);
    if (removal === "sell") engine.towerManager!.sell(wall, engine.persistState);
    else engine.executeCancel(wall);
    expect(enemy.siegeTower).toBeNull();
    expect(runUntil(engine, 200, () => enemy.attackingBase)).toBe(true);
    engine.dispose();
  });

  it("lets a flyer that was ordered to siege it fly on", () => {
    const engine = quietEngine(0);
    const wallTile = laneTile(engine, 14);
    const wall = buildWall(engine, wallTile.x, wallTile.y);
    const flyer = spawnSturdy(engine, "flyer");
    wall.health = 1e9;
    flyer.applySiege(wall);
    expect(runUntil(engine, 200, () => flyer.motionLock === "park")).toBe(true);
    engine.towerManager!.sell(wall, engine.persistState);
    expect(runUntil(engine, 200, () => flyer.attackingBase)).toBe(true);
    engine.dispose();
  });
});
