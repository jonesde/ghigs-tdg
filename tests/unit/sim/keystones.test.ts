/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import { ProjectileManager } from "@/sim/ProjectileManager.js";
import { type BonusOffer, isKeystoneId, offerWithKeystone, rollBonusOfferFor } from "@/sim/runBonuses.js";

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
