/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { firingRange } from "../../helpers/firing-range.js";

describe("Napalm burns", () => {
  it("add up for two equal cannons, and stay single for one that fires twice", () => {
    const { placeAt, fireAt, buildTower } = firingRange("cannon", 5, []);
    const struck = placeAt(60, 0);
    const splashed = placeAt(75, 0);
    fireAt(struck, 1);
    fireAt(struck, 1);
    expect(struck.burnStack).toHaveLength(1);
    const { dps } = struck.burnStack[0]!;

    fireAt(struck, 1, buildTower());
    for (const enemy of [struck, splashed]) {
      expect(enemy.burnStack.map((burn) => [burn.sourceTowerId, burn.dps])).toEqual([
        ["tower-1", dps],
        ["tower-2", dps],
      ]);
    }
  });

  it("leave the time of the last hit alone, so a burning enemy does not flinch every tick", () => {
    const { placeAt } = firingRange("cannon", 1, []);
    const enemy = placeAt(60, 0);
    enemy.computeIntent(0.5, null);
    enemy.takeDamage(1);
    const hitAt = enemy.hitAnimTime;
    expect(hitAt).toBe(enemy.gameSeconds);

    enemy.applyBurn(20, 2, "tower-1");
    const healthBefore = enemy.hp;
    for (let tick = 0; tick < 30; tick++) enemy.computeIntent(1 / 60, null);
    expect(enemy.hp).toBeLessThan(healthBefore - 9);
    expect(enemy.hitAnimTime).toBe(hitAt);

    enemy.takeDamage(1);
    expect(enemy.hitAnimTime).toBe(enemy.gameSeconds);
    expect(enemy.hitAnimTime).toBeGreaterThan(hitAt);
  });
});
