import type { Enemy } from "@/sim/enemies/Enemy.js";
import { EnemyManager } from "@/sim/enemies/EnemyManager.js";
import { Grid } from "@/sim/grid/Grid.js";
import { NoopParticleSpawner } from "@/sim/ParticleSystem.js";
import { createDefaultPersistState } from "@/sim/PersistState.js";
import { ProjectileManager } from "@/sim/ProjectileManager.js";
import { fixedDeltaSeconds } from "@/sim/stepBudget.js";
import { Tower } from "@/sim/towers/Tower.js";
import { makeBastionMap } from "./mock-grid.js";

const sound = { playSound() {} };

// One real tower that fires at real enemies that stand still. addons lists the owned add-on indexes.
export function firingRange(towerType: string, level: number, addons: number[]) {
  const grid = new Grid(makeBastionMap());
  const enemyManager = new EnemyManager(grid, new NoopParticleSpawner(), 0);
  const projectileManager = new ProjectileManager(enemyManager, null, null, grid);
  const save = createDefaultPersistState();
  const unlocked = save.unlocked[towerType]!;
  unlocked.levels = unlocked.levels.map(() => true);
  unlocked.variantB = [true, true, true];
  unlocked.addons = [0, 1, 2].map((index) => addons.includes(index));
  const towers: Tower[] = [];
  const buildTower = (): Tower => {
    const built = new Tower(towerType, 5, 5, save, grid);
    towers.push(built);
    built.id = `tower-${towers.length}`;
    while (built.level < level) {
      if (built.level === 4) built.specialize("B", save, 1);
      else built.doUpgrade(save, 1);
    }
    return built;
  };
  const tower = buildTower();
  const placeAt = (offsetX: number, offsetY: number): Enemy => {
    const enemy = enemyManager.spawn("minion", 1, 0, 1)!;
    enemy.x = tower.x + offsetX;
    enemy.y = tower.y + offsetY;
    enemy.hp = 1e6;
    enemy.maxHp = 1e6;
    return enemy;
  };
  const fireAt = (enemy: Enemy, seconds: number, shooter = tower): void => {
    shooter.fire({ kind: "enemy", x: enemy.x, y: enemy.y, id: enemy.id }, projectileManager, sound);
    for (let elapsed = 0; elapsed < seconds; elapsed += fixedDeltaSeconds) projectileManager.update(fixedDeltaSeconds);
  };
  return { tower, placeAt, fireAt, buildTower, enemyManager, projectileManager };
}
