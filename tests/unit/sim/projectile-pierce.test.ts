/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import type { Enemy } from "@/sim/enemies/Enemy.js";
import { EnemyManager } from "@/sim/enemies/EnemyManager.js";
import { Grid } from "@/sim/grid/Grid.js";
import { NoopParticleSpawner } from "@/sim/ParticleSystem.js";
import { createDefaultPersistState } from "@/sim/PersistState.js";
import { ProjectileManager } from "@/sim/ProjectileManager.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";
import { Tower } from "@/sim/towers/Tower.js";
import { makeBastionMap } from "../../helpers/mock-grid.js";

const sound = { playSound() {} };

function firingRange(towerType: string, level: number, addons: number[]) {
  const grid = new Grid(makeBastionMap());
  const enemyManager = new EnemyManager(grid, new NoopParticleSpawner(), 0);
  const projectileManager = new ProjectileManager(enemyManager, null, null, grid);
  const save = createDefaultPersistState();
  const unlocked = save.unlocked[towerType]!;
  unlocked.levels = unlocked.levels.map(() => true);
  unlocked.variantB = [true, true, true];
  unlocked.addons = [0, 1, 2].map((index) => addons.includes(index));
  const tower = new Tower(towerType, 5, 5, save, grid);
  tower.id = "tower-1";
  while (tower.level < level) {
    if (tower.level === 4) tower.specialize("B", save, 1);
    else tower.doUpgrade(save, 1);
  }
  const placeAt = (offsetX: number, offsetY: number): Enemy => {
    const enemy = enemyManager.spawn("minion", 1, 0, 1)!;
    enemy.x = tower.x + offsetX;
    enemy.y = tower.y + offsetY;
    enemy.hp = 1e6;
    enemy.maxHp = 1e6;
    return enemy;
  };
  const fireAt = (enemy: Enemy, seconds: number): void => {
    tower.fire({ kind: "enemy", x: enemy.x, y: enemy.y, id: enemy.id }, enemyManager, projectileManager, sound);
    for (let elapsed = 0; elapsed < seconds; elapsed += fixedDeltaSeconds) projectileManager.update(fixedDeltaSeconds);
  };
  return { placeAt, fireAt, projectileManager };
}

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
