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
});
