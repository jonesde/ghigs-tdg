/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { getGameContent } from "@/content/gameContent.js";
import { applyCommand } from "@/sim/applyCommand.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { stepSecondsForTimeScale } from "@/sim/stepBudget.js";
import { createTestPersistState, createTestThemeBundle, MockHostBindings } from "../../helpers/mock-stores";

const stepSeconds = stepSecondsForTimeScale(8);

describe("Last Stand", () => {
  it("fires once, damages and stuns enemies near the base, then waits out its cooldown", () => {
    const engine = new GameEngine(createTestPersistState(), createTestThemeBundle(), new MockHostBindings(), 0);
    engine.loadMap(0);
    if (engine.runState.state === GameState.PAUSED) engine.togglePause();
    for (let elapsed = 0; elapsed < 20 && engine.enemyManager!.enemies.length === 0; elapsed += stepSeconds) {
      engine.update(stepSeconds);
    }
    const base = engine.grid!.getBase();
    const center = engine.grid!.tileToWorld(base.x, base.y);
    const enemy = engine.enemyManager!.enemies[0]!;
    enemy.x = center.x + 20;
    enemy.y = center.y;
    const hpBefore = enemy.hp;
    enemy.applyStun(10);

    expect(applyCommand(engine, { commandId: 1, type: "action:lastStand" })).toBe(true);
    expect(enemy.hp).toBeLessThan(hpBefore);
    const { cooldownSeconds, stunSeconds } = getGameContent().towers.baseDefense.lastStand;
    expect(enemy.stunTimer).toBeCloseTo(stunSeconds, 6);
    const { stuns } = engine.projectileManager!.getRenderVisualEffects();
    expect(stuns.map((stun) => stun.targetId)).toEqual([enemy.id]);
    expect(engine.lastStandCooldown()).toBeCloseTo(cooldownSeconds, 6);
    expect(applyCommand(engine, { commandId: 2, type: "action:lastStand" })).toBe(false);
  });
});
