/** @vitest-environment node */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { buildObservation } from "@/commanders/observation.js";
import { createStubbsBrain } from "@/commanders/stubbs/brain.js";
import type { Command } from "@/sim/Command.js";
import { createCommandQueueReceipt, drainCommandQueue } from "@/sim/commandDrain.js";
import type { Enemy } from "@/sim/enemies/Enemy.js";
import type { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import type { Tower } from "@/sim/towers/Tower.js";
import { freshCommanderMemory } from "../../helpers/commander-memory.js";
import { createTestEngine } from "../../helpers/engine-snapshot.js";

const stepSeconds = 2 / 60;
const decisionSeconds = 1;

type Commander = (engine: GameEngine) => void;

function quietEngine(mapIndex: number): GameEngine {
  const engine = createTestEngine(mapIndex);
  engine.runState.state = GameState.PLAYING;
  engine.waveManager!.update = () => {};
  engine.baseDefense!.update = () => {};
  // Keeps the towers standing where they are without killing the enemies under test.
  engine.projectileManager!.update = () => {};
  return engine;
}

function build(engine: GameEngine, tile: { x: number; y: number }): Tower {
  const tower = engine.towerManager!.build("basic", tile.x, tile.y, engine.persistState, engine.grid!, 0);
  if (!tower) throw new Error(`cannot build at ${tile.x},${tile.y}`);
  return tower;
}

function spawnSturdy(engine: GameEngine): Enemy {
  const enemy = engine.enemyManager!.spawn("tank", 1, 0, 1)!;
  enemy.maxHp = 1e9;
  enemy.hp = 1e9;
  return enemy;
}

function submit(engine: GameEngine, commands: Command[]): string[] {
  const errors: string[] = [];
  drainCommandQueue(engine, commands, createCommandQueueReceipt(), (message) => errors.push(message));
  return errors;
}

// Commander Stubbs on the snapshots of the running engine, at the pace the commander worker gives it.
function stubbs(): Commander {
  const brain = createStubbsBrain();
  const memory = freshCommanderMemory();
  return (engine) => {
    const snapshot = buildSnapshot(engine, 0);
    const observation = buildObservation({
      observationId: 1,
      gridLayout: snapshot.gridLayout,
      heights: snapshot.heights,
      enemies: snapshot.enemies,
      towers: snapshot.towers,
      spawnStates: snapshot.spawnStates,
      meta: snapshot.meta,
      nav: engine.navDistanceField!.getSnapshot(),
    });
    expect(submit(engine, brain.decide(observation, memory) as Command[])).toEqual([]);
  };
}

function runUntil(engine: GameEngine, seconds: number, done: () => boolean, decide: Commander = () => {}): boolean {
  let nextDecision = 0;
  for (let elapsed = 0; elapsed < seconds; elapsed += stepSeconds) {
    if (done()) return true;
    engine.update(stepSeconds);
    if (elapsed >= nextDecision) {
      decide(engine);
      nextDecision += decisionSeconds;
    }
  }
  return done();
}

function tilesWhere(engine: GameEngine, matches: (tileX: number, tileY: number) => boolean) {
  const grid = engine.grid!;
  const tiles: { x: number; y: number }[] = [];
  for (let tileY = 0; tileY < grid.height; tileY++) {
    for (let tileX = 0; tileX < grid.width; tileX++) {
      if (matches(tileX, tileY)) tiles.push({ x: tileX, y: tileY });
    }
  }
  return tiles;
}

function laneTile(engine: GameEngine, distance: number): { x: number; y: number } {
  const grid = engine.grid!;
  return tilesWhere(
    engine,
    (tileX, tileY) => grid.isPath(tileX, tileY) && engine.enemyManager!.distanceToBase(tileX, tileY) === distance,
  )[0]!;
}

// A path tile that an enemy from spawn 0 can walk around, a few steps ahead of it.
function detourTile(engine: GameEngine): { x: number; y: number } {
  const manager = engine.enemyManager!;
  const spawn = engine.grid!.spawns[0]!;
  const spawnDistance = manager.distanceToBase(spawn.x, spawn.y);
  for (const tile of tilesWhere(engine, (tileX, tileY) => engine.grid!.isPath(tileX, tileY))) {
    const distance = manager.distanceToBase(tile.x, tile.y);
    if (distance < 4 || distance > spawnDistance - 4) continue;
    const tower = build(engine, tile);
    engine.update(stepSeconds);
    const stillOpen = engine.grid!.spawns.every((entry) => manager.distanceToBase(entry.x, entry.y) >= 0);
    engine.executeCancel(tower);
    engine.update(stepSeconds);
    if (stillOpen) return tile;
  }
  throw new Error("every path tile of this map seals a lane");
}

function terrainTile(engine: GameEngine): { x: number; y: number } {
  const grid = engine.grid!;
  return tilesWhere(engine, (tileX, tileY) => grid.isTerrain(tileX, tileY) && grid.canBuild(tileX, tileY))[0]!;
}

const singleLaneMap = 0;
const wideLaneMap = 5;

beforeEach(() => {
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

describe("Commander Stubbs in a running game", () => {
  it("fells a tower the enemies could walk around, then lets them reach the base", () => {
    const engine = quietEngine(wideLaneMap);
    const tower = build(engine, detourTile(engine));
    const decide = stubbs();
    const enemy = spawnSturdy(engine);
    expect(runUntil(engine, 300, () => tower.isGhost, decide)).toBe(true);
    expect(runUntil(engine, 300, () => enemy.attackingBase, decide)).toBe(true);
    engine.dispose();
  });

  it("fells every tower across the lane, though a terrain tower has the most health", () => {
    const engine = quietEngine(singleLaneMap);
    const outer = build(engine, laneTile(engine, 15));
    const inner = build(engine, laneTile(engine, 8));
    inner.health = inner.maxHealth * 2;
    const immune = build(engine, terrainTile(engine));
    immune.health = 1e9;
    const decide = stubbs();
    const enemy = spawnSturdy(engine);
    expect(runUntil(engine, 400, () => outer.isGhost && inner.isGhost, decide)).toBe(true);
    expect(immune.isGhost).toBe(false);
    expect(runUntil(engine, 300, () => enemy.attackingBase, decide)).toBe(true);
    engine.dispose();
  });

  it("turns to a second wall that shuts off the tower it ordered besieged", () => {
    const engine = quietEngine(singleLaneMap);
    const inner = build(engine, laneTile(engine, 8));
    const secondTile = laneTile(engine, 15);
    const decide = stubbs();
    spawnSturdy(engine);
    runUntil(engine, 3, () => false, decide);
    const outer = build(engine, secondTile);
    expect(runUntil(engine, 400, () => outer.isGhost && inner.isGhost, decide)).toBe(true);
    engine.dispose();
  });

  it("lets the enemies walk when only terrain towers stand", () => {
    const engine = quietEngine(singleLaneMap);
    build(engine, terrainTile(engine));
    const enemy = spawnSturdy(engine);
    expect(runUntil(engine, 200, () => enemy.attackingBase, stubbs())).toBe(true);
    engine.dispose();
  });
});

describe("the strongestAhead policy in a running game", () => {
  it.each([
    ["a tower they could walk around", wideLaneMap, detourTile],
    ["a wall across the lane", singleLaneMap, (engine: GameEngine) => laneTile(engine, 8)],
  ])("fells %s", (_label, mapIndex, pickTile) => {
    const engine = quietEngine(mapIndex);
    const tower = build(engine, pickTile(engine));
    const enemy = spawnSturdy(engine);
    enemy.targetingMode = "strongestAhead";
    expect(runUntil(engine, 300, () => tower.isGhost)).toBe(true);
    expect(runUntil(engine, 300, () => enemy.attackingBase)).toBe(true);
    engine.dispose();
  });

  it("finishes the tower it is hitting before it turns to one that is now stronger", () => {
    const engine = quietEngine(wideLaneMap);
    const first = build(engine, detourTile(engine));
    const enemy = spawnSturdy(engine);
    enemy.targetingMode = "strongestAhead";
    expect(runUntil(engine, 300, () => enemy.motionLock === "park")).toBe(true);
    expect(enemy.siegeTower).toBe(first);
    const second = build(engine, laneTile(engine, 20));
    second.health = 1e9;
    expect(runUntil(engine, 60, () => first.isGhost)).toBe(true);
    expect(second.health).toBe(1e9);
    engine.dispose();
  });
});

describe("an order to besiege a terrain tower", () => {
  it("is refused, and the enemies walk on", () => {
    const engine = quietEngine(singleLaneMap);
    const tile = terrainTile(engine);
    build(engine, tile);
    const orders: Command[] = [
      { commandId: 1, type: "llm:siegeTower", enemyIds: [spawnSturdy(engine).id], towerTile: tile },
      { commandId: 2, type: "llm:setSpawnOrder", towerTile: tile },
    ];
    const errors = submit(engine, orders);
    expect(errors).toHaveLength(2);
    for (const error of errors) expect(error).toContain("terrain");
    const enemies = [...engine.enemyManager!.enemies, spawnSturdy(engine)];
    expect(enemies.map((enemy) => enemy.routingMode)).toEqual(["default", "default"]);
    engine.dispose();
  });
});
