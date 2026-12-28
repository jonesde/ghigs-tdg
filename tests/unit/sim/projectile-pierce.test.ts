/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import type { Enemy } from "@/sim/enemies/Enemy.js";
import { firingRange } from "../../helpers/firing-range.js";

function struckCount(enemies: Enemy[]): number {
  return enemies.filter((enemy) => enemy.hp < enemy.maxHp).length;
}

const layouts: [string, [number, number][]][] = [
  [
    "in a line",
    [
      [60, 0],
      [100, 0],
      [140, 0],
    ],
  ],
  [
    "bunched up",
    [
      [60, 0],
      [75, 12],
      [60, -30],
    ],
  ],
  [
    "across the shot",
    [
      [60, 0],
      [60, 20],
      [60, 50],
    ],
  ],
  [
    "on one spot",
    [
      [60, 0],
      [60, 0],
      [60, 0],
    ],
  ],
];

describe("a homing shot that pierces", () => {
  it.each(layouts)("strikes three enemies %s once each from a level 5 Piercer", (_layout, offsets) => {
    const { placeAt, fireAt, projectileManager } = firingRange("sniper", 5, []);
    const enemies = offsets.map(([offsetX, offsetY]) => placeAt(offsetX, offsetY));
    fireAt(enemies[0]!, 1);
    expect(struckCount(enemies)).toBe(3);
    expect(projectileManager.getRenderData()).toHaveLength(0);
  });

  it("hits each enemy after the first for half the damage of the one before", () => {
    const { tower, placeAt, fireAt } = firingRange("sniper", 5, []);
    tower.stats.critChance = 0;
    const enemies = [placeAt(60, 0), placeAt(100, 0), placeAt(140, 0)];
    fireAt(enemies[0]!, 1);
    const [first, second, third] = enemies.map((enemy) => enemy.maxHp - enemy.hp);
    expect(second! / first!).toBeCloseTo(0.5, 2);
    expect(third! / first!).toBeCloseTo(0.25, 2);
  });

  it.each(layouts)("strikes three enemies %s from an auto-aim railgun", (_layout, offsets) => {
    const { placeAt, fireAt, projectileManager } = firingRange("railgun", 5, []);
    const enemies = offsets.map(([offsetX, offsetY]) => placeAt(offsetX, offsetY));
    fireAt(enemies[0]!, 1);
    expect(struckCount(enemies)).toBe(3);
    expect(projectileManager.getRenderData()).toHaveLength(0);
  });

  it("bounces onto an enemy standing where the first one stands", () => {
    const { placeAt, fireAt, projectileManager } = firingRange("basic", 1, [2]);
    const enemies = [placeAt(60, 0), placeAt(60, 0)];
    fireAt(enemies[0]!, 1);
    expect(struckCount(enemies)).toBe(2);
    expect(projectileManager.getRenderData()).toHaveLength(0);
  });
});
