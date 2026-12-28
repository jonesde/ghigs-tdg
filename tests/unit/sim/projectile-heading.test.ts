/** @vitest-environment node */
import { describe, expect, it, vi } from "vitest";
import type { Enemy } from "@/sim/enemies/Enemy.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";
import { baseSelectionId } from "@/sim/towers/BaseDefense.js";
import { firingRange } from "../../helpers/firing-range.js";
import { freshEngine, pinEnemy } from "../../helpers/simFixtures";

function headingTo(shot: { x: number; y: number }, enemy: Enemy): number {
  return Math.atan2(enemy.y - shot.y, enemy.x - shot.x);
}

describe("the heading and art type a projectile ships", () => {
  it("points at the target from the muzzle on, before the shot has moved", () => {
    const { tower, placeAt, fireAt, projectileManager } = firingRange("sniper", 1, []);
    const enemy = placeAt(-80, 60);
    tower.angle = Math.atan2(60, -80);
    fireAt(enemy, 0);
    const [shot] = projectileManager.getRenderData();
    expect(shot!.shotType).toBe("sniper");
    expect(shot!.angle).toBeCloseTo(Math.atan2(60, -80), 6);
  });

  it("follows a target that moves, and keeps the last heading on the impact frame", () => {
    const { placeAt, fireAt, projectileManager } = firingRange("basic", 1, []);
    const enemy = placeAt(60, 0);
    fireAt(enemy, 0);
    enemy.y += 30;
    const before = { ...projectileManager.getRenderData()[0]! };
    projectileManager.postPhysics(fixedDeltaSeconds);
    const heading = headingTo(before, enemy);
    expect(projectileManager.getRenderData()[0]!.angle).toBeCloseTo(heading, 6);

    while (enemy.hp === enemy.maxHp) projectileManager.postPhysics(fixedDeltaSeconds);
    expect(projectileManager.getRenderData()[0]!.angle).toBeCloseTo(heading, 3);
  });

  it("turns toward the enemy a bounce sends it to", () => {
    const { placeAt, fireAt, projectileManager } = firingRange("basic", 4, [2]);
    const struck = placeAt(60, 0);
    const bounceTarget = placeAt(60, 70);
    fireAt(struck, 0);
    while (struck.hp === struck.maxHp) projectileManager.postPhysics(fixedDeltaSeconds);
    const before = { ...projectileManager.getRenderData()[0]! };
    projectileManager.postPhysics(fixedDeltaSeconds);
    const [shot] = projectileManager.getRenderData();
    expect(shot!.angle).toBeCloseTo(headingTo(before, bounceTarget), 6);
    expect(shot!.angle).toBeGreaterThan(1);
  });

  it("turns toward the next enemy when the target dies in flight", () => {
    const { placeAt, fireAt, projectileManager } = firingRange("basic", 1, []);
    const target = placeAt(70, 0);
    const nextInLine = placeAt(100, 8);
    fireAt(target, fixedDeltaSeconds);
    target.removed = true;
    const before = { ...projectileManager.getRenderData()[0]! };
    projectileManager.postPhysics(fixedDeltaSeconds);
    expect(projectileManager.getRenderData()[0]!.angle).toBeCloseTo(headingTo(before, nextInLine), 6);
  });

  it("gives the long base gun the sniper shot without the Spotters mark of a real sniper", () => {
    const engine = freshEngine();
    const projectileManager = engine.projectileManager!;
    const baseDefense = engine.baseDefense!;
    const spawnShot = vi.spyOn(projectileManager, "spawn");
    projectileManager.setKeystones({ spotters: true });
    baseDefense.level = 4;
    const base = engine.grid!.getBase();
    const center = engine.grid!.tileToWorld(base.x, base.y);
    const enemy = engine.enemyManager!.spawn("minion", 1, 0, 1)!;
    enemy.hp = enemy.maxHp = 1e6;
    pinEnemy(enemy, center.x - engine.grid!.tileSize * 2.5, center.y);

    baseDefense.update(fixedDeltaSeconds, engine.enemyManager!, projectileManager, engine.host, 1);
    const shots = spawnShot.mock.calls.map(([options]) => options);
    expect(shots.length).toBeGreaterThan(4);
    expect(shots.every((shot) => shot.towerId === baseSelectionId && shot.towerType === "basic")).toBe(true);
    const shippedShotTypes = projectileManager.getRenderData().map((shot) => shot.shotType);
    expect(new Set(shippedShotTypes)).toEqual(new Set(["basic", "sniper"]));

    for (let tick = 0; tick < 120; tick++) projectileManager.update(fixedDeltaSeconds);
    expect(enemy.hp).toBeLessThan(enemy.maxHp);
    expect(enemy.markTargetMult).toBe(0);

    const { x, y, id: targetId } = enemy;
    const sniperShot = { x: x - 30, y, damage: 1, speed: 400, range: 5, towerType: "sniper", towerLevel: 1, targetId };
    projectileManager.spawn(sniperShot);
    for (let tick = 0; tick < 30; tick++) projectileManager.update(fixedDeltaSeconds);
    expect(enemy.markTargetMult).toBeGreaterThan(0);
    engine.dispose();
  });
});
