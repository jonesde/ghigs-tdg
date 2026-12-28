/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { buildObservation } from "@/commanders/observation.js";
import { createStubbyBrain } from "@/commanders/stubby/brain.js";
import type { Command } from "@/sim/Command.js";
import { createCommandQueueReceipt, drainCommandQueue } from "@/sim/commandDrain.js";
import { gameplayEnemyCap } from "@/sim/enemies/enemyCaps.js";
import { GameState } from "@/sim/GameRunState.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { freshCommanderMemory } from "../../helpers/commander-memory.js";
import { createTestEngine } from "../../helpers/engine-snapshot.js";

const ticksPerSecond = 30;
const ticksPerDecision = 8;

describe("Sergeant Stubby on a wave larger than the board", () => {
  it("releases the wave once held enemies fill the live cap", () => {
    const engine = createTestEngine(0);
    engine.debug("setWave", 84);
    engine.runState.state = GameState.PLAYING;
    const brain = createStubbyBrain();
    const memory = freshCommanderMemory();
    const receipt = createCommandQueueReceipt();
    const rejections: string[] = [];
    let liveAtRush = 0;
    for (let tick = 0; tick < 200 * ticksPerSecond && liveAtRush === 0; tick++) {
      if (tick % ticksPerDecision === 0) {
        const snapshot = buildSnapshot(engine, 0);
        const observation = buildObservation({
          observationId: 1,
          gridLayout: snapshot.gridLayout,
          enemies: snapshot.enemies,
          towers: snapshot.towers,
          spawnStates: snapshot.spawnStates,
          meta: snapshot.meta,
          nav: undefined,
        });
        const commands = brain.decide(observation, memory) as Command[];
        if (commands.some((command) => command.type === "llm:routeGroup" && command.hold === false)) {
          liveAtRush = observation.enemies.length;
        }
        drainCommandQueue(engine, commands, receipt, (message) => rejections.push(message));
      }
      engine.update(1 / ticksPerSecond);
    }
    expect(rejections).toEqual([]);
    expect(liveAtRush).toBeGreaterThanOrEqual(gameplayEnemyCap);
  });
});
