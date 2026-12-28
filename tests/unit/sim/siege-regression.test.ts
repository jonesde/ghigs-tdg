/** @vitest-environment node */
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Enemy } from "@/sim/enemies/Enemy.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { mulberry32 } from "@/sim/grid/Map.js";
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

describe("a flyer that towers have shut in", () => {
  function shutInFlyer() {
    const engine = quietEngine(0);
    const wallTile = laneTile(engine, 8);
    const orderedTile = laneTile(engine, 14);
    const wall = buildWall(engine, wallTile.x, wallTile.y);
    engine.update(stepSeconds);
    const flyer = spawnSturdy(engine, "broodwing");
    engine.update(stepSeconds);
    expect(flyer.siegeTower).toBe(wall);
    return { engine, wall, flyer, orderedTile };
  }

  it.each(["hold", "route"] as const)("obeys a commander's %s order", (mode) => {
    const { engine, wall, flyer, orderedTile } = shutInFlyer();
    flyer.applyRoute([orderedTile], mode);
    engine.update(stepSeconds);
    expect(flyer.routingMode).toBe(mode);
    expect(flyer.siegeTower).toBeNull();
    expect(wall.health).toBe(wall.maxHealth);
    engine.dispose();
  });

  it.each([
    "base",
    "nearest",
    "strongest",
    "weakest",
    "strongestAhead",
  ])("fells the wall under the %s policy", (mode) => {
    const { engine, wall, flyer } = shutInFlyer();
    flyer.targetingMode = mode;
    expect(runUntil(engine, 200, () => wall.isGhost)).toBe(true);
    expect(runUntil(engine, 200, () => flyer.attackingBase)).toBe(true);
    engine.dispose();
  });
});

describe("an enemy knocked back between walls with no mesh in reach", () => {
  it("stays where it is, and then breaks out to the base", () => {
    const engine = quietEngine(0);
    const tiles = [13, 14, 15].map((distance) => laneTile(engine, distance));
    const center = engine.grid!.tileToWorld(tiles[1]!.x, tiles[1]!.y);
    const enemy = spawnSturdy(engine, "minion");
    expect(runUntil(engine, 100, () => Math.hypot(enemy.x - center.x, enemy.y - center.y) < 14)).toBe(true);
    for (const tile of tiles) buildWall(engine, tile.x, tile.y);
    engine.update(stepSeconds / 2);
    enemy.applyKnockback(20);
    engine.update(stepSeconds / 2);
    expect(engine.navMeshBuilder!.nearestWalkableWorld(center)).toBeNull();
    expect(Math.hypot(enemy.x - center.x, enemy.y - center.y)).toBeLessThan(3 * engine.grid!.tileSize);
    expect(runUntil(engine, 300, () => enemy.attackingBase)).toBe(true);
    engine.dispose();
  });
});

describe("many tower changes in one tick", () => {
  // Fewer would settle without a flush in between, and the tests would not notice it missing.
  const manyWalls = 90;

  // Every other path tile, which leaves the lanes open or shut but always touches many mesh tiles.
  function buildManyWalls(engine: GameEngine, count: number): Tower[] {
    const grid = engine.grid!;
    const towers: Tower[] = [];
    for (let tileY = 0; tileY < grid.height && towers.length < count; tileY++) {
      for (let tileX = 0; tileX < grid.width && towers.length < count; tileX++) {
        const wanted = grid.isPath(tileX, tileY)
          ? (tileX + tileY) % 2 === 0
          : grid.isTerrain(tileX, tileY) && tileX % 3 === 0;
        if (!wanted || !grid.canBuild(tileX, tileY)) continue;
        const tower = buildWall(engine, tileX, tileY);
        if (grid.isPath(tileX, tileY)) towers.push(tower);
      }
    }
    expect(towers).toHaveLength(count);
    return towers;
  }

  function walkableTowerCount(engine: GameEngine): number {
    return engine.towerManager!.towers.filter((tower) => {
      if (tower.isGhost || !engine.grid!.isPath(tower.tileX, tower.tileY)) return false;
      const nearest = engine.navMeshBuilder!.nearestWalkableWorld(tower);
      return nearest !== null && Math.hypot(nearest.x - tower.x, nearest.y - tower.y) < 2;
    }).length;
  }

  it("leaves no tower center walkable after many path towers are built", () => {
    const engine = quietEngine(23);
    buildManyWalls(engine, manyWalls);
    engine.update(stepSeconds);
    expect(walkableTowerCount(engine)).toBe(0);
    engine.dispose();
  });

  it("leaves no tower center walkable after a checkpoint restore", () => {
    const engine = quietEngine(23);
    buildManyWalls(engine, manyWalls);
    const checkpoint = structuredClone(engine.captureCheckpoint()!);
    engine.dispose();
    const resumed = quietEngine(23);
    expect(resumed.restoreCheckpoint(checkpoint)).toBe(true);
    expect(resumed.towerManager!.towers.length).toBeGreaterThan(manyWalls);
    resumed.update(stepSeconds);
    expect(walkableTowerCount(resumed)).toBe(0);
    resumed.dispose();
  });

  it("leaves no tower center walkable after a wave start raises every ghost", () => {
    const engine = quietEngine(31);
    const towers = buildManyWalls(engine, manyWalls);
    engine.update(stepSeconds);
    for (const tower of towers) tower.takeDamage(1e9);
    engine.update(stepSeconds);
    engine.update(stepSeconds);
    expect(towers.every((tower) => tower.isGhost)).toBe(true);
    expect(engine.navMeshBuilder!.nearestWalkableWorld(towers[0]!)).toMatchObject({ x: towers[0]!.x, y: towers[0]!.y });
    engine.onWaveStart(5);
    expect(towers.every((tower) => !tower.isGhost)).toBe(true);
    engine.update(stepSeconds);
    expect(walkableTowerCount(engine)).toBe(0);
    engine.dispose();
  });

  it("syncs again on the next tick when the mesh did not take the change", () => {
    const engine = quietEngine(0);
    const syncTowers = vi.spyOn(engine.navMeshBuilder!, "syncTowers").mockReturnValueOnce(false);
    const wallTile = laneTile(engine, 14);
    buildWall(engine, wallTile.x, wallTile.y);
    engine.update(stepSeconds);
    expect(walkableTowerCount(engine)).toBe(1);
    engine.update(stepSeconds);
    expect(syncTowers).toHaveBeenCalledTimes(2);
    expect(walkableTowerCount(engine)).toBe(0);
    engine.update(stepSeconds);
    expect(syncTowers).toHaveBeenCalledTimes(2);
    engine.dispose();
  });
});

describe("a flyer that towers have shut in", () => {
  it.each([
    [0, 5, 4],
    [23, 26, 10],
  ])("breaks through the wall on map %i at %i,%i and flies on to the base", (mapIndex, tileX, tileY) => {
    const engine = quietEngine(mapIndex);
    const wall = buildWall(engine, tileX, tileY);
    engine.update(stepSeconds);
    const flyer = spawnSturdy(engine, "broodwing");
    expect(runUntil(engine, 300, () => flyer.siegeTower === wall)).toBe(true);
    expect(runUntil(engine, 300, () => wall.isGhost)).toBe(true);
    expect(runUntil(engine, 300, () => flyer.attackingBase)).toBe(true);
    engine.dispose();
  });

  it("turns to a wall built between it and the one it was flying to", () => {
    const engine = quietEngine(0);
    const farTile = laneTile(engine, 6);
    const nearTile = laneTile(engine, 14);
    const farWall = buildWall(engine, farTile.x, farTile.y);
    engine.update(stepSeconds);
    const flyer = spawnSturdy(engine, "broodwing");
    engine.update(stepSeconds);
    expect(flyer.siegeTower).toBe(farWall);
    const nearWall = buildWall(engine, nearTile.x, nearTile.y);
    engine.update(stepSeconds);
    expect(flyer.siegeTower).toBe(nearWall);
    expect(runUntil(engine, 300, () => flyer.attackingBase)).toBe(true);
    expect(nearWall.isGhost && farWall.isGhost).toBe(true);
    engine.dispose();
  });
});

describe("stacked knockback at the coarse step", () => {
  it("throws no enemy through a wall and hands CCD back afterwards", () => {
    const engine = quietEngine(8);
    engine.enemyManager!.baseTarget = { takeDamage() {}, isGhost: false };
    engine.physicsWorld!.setStepSeconds(stepSeconds);
    const { tileSize } = engine.grid!;
    const random = mulberry32(11);
    const enemies = Array.from({ length: 12 }, () => spawnSturdy(engine, "minion"));
    expect(enemies[0]!.body!.isCcdEnabled()).toBe(false);
    for (let elapsed = 0; elapsed < 60; elapsed += stepSeconds) {
      for (const enemy of enemies) {
        if (enemy.attackingBase || enemy.ballisticTimer > 0 || random() >= stepSeconds * 0.7) continue;
        for (let hit = 0; hit < 3; hit++) enemy.applyKnockback(1.3 * tileSize);
      }
      engine.update(stepSeconds);
    }
    runUntil(engine, 2, () => false);
    for (const enemy of enemies) {
      const tile = enemy.currentTile();
      expect(engine.enemyManager!.throughDistanceToBase(tile.x, tile.y)).toBeGreaterThanOrEqual(0);
    }
    expect(enemies.some((enemy) => enemy.body!.isCcdEnabled())).toBe(false);
    engine.dispose();
  });
});

describe("a wave arriving behind enemies that already attack the base", () => {
  it.each([0, 23])("reaches the base to the last enemy, boss included, on map %i", (mapIndex) => {
    const engine = quietEngine(mapIndex);
    engine.enemyManager!.baseTarget = { takeDamage() {}, isGhost: false };
    const waiting = [...Array(20).fill("minion"), "runner", "boss"];
    const enemies: Enemy[] = [];
    const everyoneAttacks = () => waiting.length === 0 && enemies.every((enemy) => enemy.attackingBase);
    const arrived = runUntil(engine, 260, () => {
      if (waiting.length > 0 && engine.simSeconds >= enemies.length)
        enemies.push(spawnSturdy(engine, waiting.shift()!));
      return everyoneAttacks();
    });
    expect(arrived).toBe(true);
    engine.dispose();
  });

  it("holds a knocked-back base attacker still once the knockback ends", () => {
    const engine = quietEngine(0);
    engine.enemyManager!.baseTarget = { takeDamage() {}, isGhost: false };
    const enemy = spawnSturdy(engine, "runner");
    expect(runUntil(engine, 200, () => enemy.attackingBase)).toBe(true);
    expect(enemy.agent).toBeNull();
    enemy.applyKnockback(engine.grid!.tileSize);
    engine.update(stepSeconds);
    expect(enemy.ballisticTimer).toBeGreaterThan(0);
    runUntil(engine, 2, () => false);
    expect(enemy.ballisticTimer).toBe(0);
    expect(enemy.body!.linvel()).toMatchObject({ x: 0, y: 0 });
    engine.dispose();
  });
});
