/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { armorIgnoringHit, damageAfterArmor, plainHit, trueDamage } from "@/sim/enemies/damage.js";
import { Enemy } from "@/sim/enemies/Enemy.js";
import { Grid } from "@/sim/grid/Grid.js";
import { makeBastionMap } from "../../helpers/mock-grid";

const minFraction = getGameContent().enemies.armorMinDamageFraction;

function makeEnemy(type: string, overrides: { armor?: number; shield?: number } = {}): Enemy {
  const enemy = new Enemy(type, 1, 0, new Grid(makeBastionMap()), 1, 0);
  if (overrides.armor !== undefined) enemy.armor = overrides.armor;
  if (overrides.shield !== undefined) {
    enemy.shield = overrides.shield;
    enemy.maxShield = overrides.shield;
  }
  enemy.resist = 0;
  return enemy;
}

describe("damageAfterArmor", () => {
  it("removes flat armor from a hit, never below the minimum fraction", () => {
    expect(damageAfterArmor(100, 30, 0, 0.2)).toBe(70);
    expect(damageAfterArmor(10, 30, 0, 0.2)).toBe(2);
  });

  it("scales the armor taken by the pierce fraction", () => {
    expect(damageAfterArmor(100, 30, 0.5, 0.2)).toBe(85);
    expect(damageAfterArmor(100, 30, 1, 0.2)).toBe(100);
  });
});

describe("Enemy.takeDamage modifiers", () => {
  it("lets a big hit through armor far better than many small hits", () => {
    const heavy = makeEnemy("tank", { armor: 20 });
    const rapid = makeEnemy("tank", { armor: 20 });
    heavy.hp = heavy.maxHp = 10_000;
    rapid.hp = rapid.maxHp = 10_000;
    heavy.takeDamage(100, plainHit);
    for (let hitIndex = 0; hitIndex < 4; hitIndex++) rapid.takeDamage(25, plainHit);
    expect(10_000 - heavy.hp).toBe(80);
    expect(10_000 - rapid.hp).toBeCloseTo(4 * Math.max(25 * minFraction, 5), 6);
  });

  it("ignores armor for armor-ignoring hits and true damage", () => {
    const shocked = makeEnemy("tank", { armor: 20 });
    shocked.hp = shocked.maxHp = 1000;
    shocked.takeDamage(10, armorIgnoringHit);
    expect(shocked.hp).toBe(990);
    shocked.takeDamage(10, trueDamage);
    expect(shocked.hp).toBe(980);
  });

  it("multiplies damage to the shield by shieldBreaker and passes the remainder at face value", () => {
    const enemy = makeEnemy("shielded", { shield: 30, armor: 0 });
    enemy.hp = enemy.maxHp = 1000;
    enemy.takeDamage(20, { shieldPiercing: false, armorPierce: 0, shieldBreaker: 2 });
    expect(enemy.shield).toBe(0);
    expect(enemy.hp).toBe(995);
  });

  it("skips the shield for shield-piercing damage", () => {
    const enemy = makeEnemy("shielded", { shield: 30, armor: 0 });
    enemy.hp = enemy.maxHp = 1000;
    enemy.takeDamage(20, trueDamage);
    expect(enemy.shield).toBe(30);
    expect(enemy.hp).toBe(980);
  });

  it("scales armor with enemy level from the pack", () => {
    const content = getGameContent().enemies;
    const tankArmor = content.types.tank!.armor!;
    const enemy = new Enemy("tank", 5, 0, new Grid(makeBastionMap()), 1, 0);
    const levelMult = content.levelArmorMult.intercept + content.levelArmorMult.slopePerLevel * 4;
    expect(enemy.armor).toBeCloseTo(tankArmor * levelMult, 6);
  });
});
