/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { EnemyManager } from "@/sim/enemies/EnemyManager.js";
import { Grid } from "@/sim/grid/Grid.js";
import { NoopParticleSpawner } from "@/sim/ParticleSystem.js";
import { ProjectileManager } from "@/sim/ProjectileManager.js";
import {
  type BonusOffer,
  isKeystoneId,
  type KeystoneId,
  offerWithKeystone,
  replaceOwnedKeystone,
  rollBonusOfferFor,
} from "@/sim/runBonuses.js";
import { makeBastionMap } from "../../helpers/mock-grid.js";
import { freshEngine } from "../../helpers/simFixtures";

const baseOffer: BonusOffer = ["sharpened", "quickHands", "bounty"];

describe("keystone offers", () => {
  it("never appear in the ordinary card pool", () => {
    for (let packageId = 0; packageId < 200; packageId++) {
      expect(rollBonusOfferFor(1234, packageId).some((bonusId) => isKeystoneId(bonusId))).toBe(false);
    }
  });

  it("join boss drops only from the first keystone wave, deterministically, and never repeat one held", () => {
    expect(offerWithKeystone(baseOffer, {}, 10, 99, 3)).toBe(baseOffer);
    let withKeystone = 0;
    for (let packageId = 0; packageId < 100; packageId++) {
      const offer = offerWithKeystone(baseOffer, {}, 20, 99, packageId);
      expect(offerWithKeystone(baseOffer, {}, 20, 99, packageId)).toEqual(offer);
      if (isKeystoneId(offer[2])) withKeystone++;
      const held = offerWithKeystone(baseOffer, { shatterpoint: true, staticChill: true }, 20, 99, packageId);
      expect(held.includes("shatterpoint") || held.includes("staticChill")).toBe(false);
    }
    expect(withKeystone).toBeGreaterThan(25);
    expect(withKeystone).toBeLessThan(75);
  });
});

describe("a dismissed drop whose keystone the run took elsewhere", () => {
  const everyKeystone: Record<KeystoneId, true> = {
    shatterpoint: true,
    staticChill: true,
    spotters: true,
    ramparts: true,
    bountyHunter: true,
  };

  it("offers a keystone the run lacks when it is reopened, and the same one every time", () => {
    const engine = freshEngine();
    const path = engine.grid!.spawns[0]!;
    engine.runState.currentWave = 20;
    for (let id = 100; id < 140; id++) {
      engine.supplyDrops.push({ id, tileX: path.x, tileY: path.y, offer: ["smallPurse", "bounty", "armor"] });
    }
    const spawnWorld = engine.grid!.tileToWorld(path.x, path.y);
    const dropsByKeystone = new Map<string, number[]>();
    const drops = [...engine.supplyDrops];
    // One drop on the board at a time, so the click opens the one under test.
    const openDrop = (id: number): BonusOffer => {
      engine.sites.supplyDrops = drops.filter((drop) => drop.id === id);
      engine.handleClick(spawnWorld.x, spawnWorld.y);
      return engine.runState.bonusPicker!.offer;
    };
    for (const drop of drops) {
      const lastCard = openDrop(drop.id)[2];
      engine.dismissBonus();
      if (isKeystoneId(lastCard)) {
        dropsByKeystone.set(lastCard, [...(dropsByKeystone.get(lastCard) ?? []), drop.id]);
      }
    }
    const [keystone, [takenId, reopenedId]] = [...dropsByKeystone].find(([, ids]) => ids.length >= 2)!;
    openDrop(takenId!);
    expect(engine.pickBonus(2)).toBe(true);
    expect(engine.runState.runBonuses.keystones).toEqual({ [keystone]: true });

    const reopened = [...openDrop(reopenedId!)];
    expect(reopened[2]).not.toBe(keystone);
    expect(isKeystoneId(reopened[2]!)).toBe(true);
    expect(reopened.slice(0, 2)).toEqual(["smallPurse", "bounty"]);
    engine.dismissBonus();
    expect(openDrop(reopenedId!)).toEqual(reopened);
  });

  it("falls back to an ordinary card once the run holds every keystone", () => {
    const offer: BonusOffer = ["sharpenedType", "bounty", "spotters"];
    for (let packageId = 0; packageId < 50; packageId++) {
      const replaced = replaceOwnedKeystone(offer, everyKeystone, 99, packageId);
      expect(replaced.some((bonusId) => isKeystoneId(bonusId))).toBe(false);
      expect(new Set(replaced).size).toBe(3);
      expect(replaceOwnedKeystone(offer, everyKeystone, 99, packageId)).toEqual(replaced);
    }
    expect(replaceOwnedKeystone(offer, { ramparts: true }, 99, 1)).toBe(offer);
  });
});

function enemyAt(x: number, slowFactor: number) {
  return {
    id: 1,
    type: "tank",
    x,
    y: 200,
    hp: 500,
    maxHp: 500,
    removed: false,
    slowFactor,
    takeDamage: vi.fn(),
    applySlow: vi.fn(),
  };
}

function managerFor(enemy: ReturnType<typeof enemyAt>) {
  const enemies = [enemy];
  return new ProjectileManager(
    {
      enemies,
      getEnemiesInRange: () => enemies,
      forEachEnemyInRange: (_x: number, _y: number, _range: number, visit: (target: unknown) => void) =>
        enemies.forEach(visit),
      getEnemyById: () => enemy,
      castShapePierce: (
        _originX: number,
        _originY: number,
        _directionX: number,
        _directionY: number,
        _radius: number,
        _distance: number,
        _maxHits: number,
        visit: (target: unknown) => boolean,
      ) => {
        visit(enemy);
      },
    } as never,
    null,
  );
}

function fireBasicAt(manager: ProjectileManager): void {
  manager.spawn({ x: 100, y: 200, damage: 40, speed: 1000, range: 5, towerType: "basic", towerLevel: 1, targetId: 1 });
  manager.update(0.5);
}

describe("Shatterpoint", () => {
  it("raises armor pierce to half against a slowed enemy and leaves an unslowed one alone", () => {
    const slowed = enemyAt(105, 0.6);
    const slowedManager = managerFor(slowed);
    slowedManager.setKeystones({ shatterpoint: true });
    fireBasicAt(slowedManager);
    expect(slowed.takeDamage).toHaveBeenCalledWith(40, expect.objectContaining({ armorPierce: 0.5 }));

    const moving = enemyAt(105, 1);
    const movingManager = managerFor(moving);
    movingManager.setKeystones({ shatterpoint: true });
    fireBasicAt(movingManager);
    expect(moving.takeDamage).toHaveBeenCalledWith(40, expect.objectContaining({ armorPierce: 0 }));
  });
});

describe("Shatterpoint with lightning", () => {
  // One bolt of each kind: the first strike, a chain, a Stormcall strike, a Double Discharge.
  function hitPointsLost(armor: number, shatterpoint: boolean): number[] {
    const grid = new Grid(makeBastionMap());
    const enemyManager = new EnemyManager(grid, new NoopParticleSpawner(), 0);
    const enemies = [60, 80, 200].map((offsetX) => {
      const enemy = enemyManager.spawn("tank", 1, 0, 1)!;
      Object.assign(enemy, { x: offsetX, y: 0, hp: 1e6, maxHp: 1e6, armor });
      enemy.applySlow(0.4, 5);
      return enemy;
    });
    const manager = new ProjectileManager(enemyManager, null, null, grid);
    manager.setRng(() => 0.5);
    manager.setKeystones(shatterpoint ? { shatterpoint: true } : {});
    manager.fireLightning({
      originX: 0,
      originY: 0,
      damage: 100,
      towerLevel: 4,
      targetId: enemies[0]!.id,
      stunDuration: 0,
      chain: 1,
      stormcall: true,
      doubleDischarge: 1,
      range: 10,
    });
    return enemies.map((enemy) => 1e6 - enemy.hp);
  }

  it("ignores half the armor of slowed enemies on every kind of bolt", () => {
    const armor = 20;
    const withKeystone = hitPointsLost(armor, true);
    expect(withKeystone).toEqual(hitPointsLost(armor / 2, false));
    const withoutKeystone = hitPointsLost(armor, false);
    for (const [index, lost] of withKeystone.entries()) expect(lost).toBeGreaterThan(withoutKeystone[index]!);
  });
});

describe("Double Discharge", () => {
  it("strikes a second enemy for the damage share in the pack", () => {
    const grid = new Grid(makeBastionMap());
    const enemyManager = new EnemyManager(grid, new NoopParticleSpawner(), 0);
    const [first, second] = [60, 80].map((offsetX) =>
      Object.assign(enemyManager.spawn("minion", 1, 0, 1)!, { x: offsetX, y: 0, hp: 1e6, maxHp: 1e6 }),
    );
    const manager = new ProjectileManager(enemyManager, null, null, grid);
    manager.fireLightning({
      originX: 0,
      originY: 0,
      damage: 100,
      towerLevel: 1,
      targetId: first!.id,
      stunDuration: 0,
      chain: 0,
      doubleDischarge: 1,
      range: 10,
    });
    expect(1e6 - second!.hp).toBeCloseTo((1e6 - first!.hp) * getGameContent().towers.tuning.doubleDischargeDamageMult);
  });
});

describe("Spotters", () => {
  it("makes every sniper shot mark its target", () => {
    const enemy = { ...enemyAt(105, 1), applyMarkTarget: vi.fn() };
    const manager = managerFor(enemy);
    manager.setKeystones({ spotters: true });
    manager.spawn({
      x: 100,
      y: 200,
      damage: 40,
      speed: 1000,
      range: 5,
      towerType: "sniper",
      towerLevel: 1,
      targetId: 1,
    });
    manager.update(0.5);
    expect(enemy.applyMarkTarget).toHaveBeenCalledWith(0.2, expect.any(Number));
  });
});
