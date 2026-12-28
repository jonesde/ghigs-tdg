import type { CommanderMemory } from "@/commanders/brain.js";
import type { CommanderObservation, ObservationEnemy } from "@/commanders/observation.js";
import { createStubbyBrain } from "@/commanders/stubby/brain.js";
import type { Command } from "@/sim/Command.js";
import { gameplayEnemyCap } from "@/sim/enemies/enemyCaps.js";
import { validateCommand } from "@/sim/validateCommand.js";

import { freshCommanderMemory } from "../../helpers/commander-memory.js";

type SyncBrain = { decide(observation: CommanderObservation, memory: CommanderMemory): Command[] };

function enemy(id: number, tileX: number, tileY: number, wave?: number): ObservationEnemy {
  return { id, tileX, tileY, level: 1, hp: 10, maxHp: 10, ...(wave === undefined ? {} : { wave }) };
}

function observation(opts: {
  currentWave: number;
  remainingScheduledSpawns: number;
  pendingEnemyCount?: number;
  enemies?: ObservationEnemy[];
}): CommanderObservation {
  const pendingEnemyCount = opts.pendingEnemyCount ?? 0;
  return {
    map: undefined,
    enemies: opts.enemies ?? [],
    towers: [],
    wave: {
      currentWave: opts.currentWave,
      pendingEnemyCount,
      spawnStates: [],
      remainingScheduledSpawns: opts.remainingScheduledSpawns,
      active: opts.remainingScheduledSpawns > 0,
      baseHealth: 20,
      maxBaseHealth: 20,
      countdownRemaining: null,
    },
  };
}

describe("StubbyBrain", () => {
  it("batches newly-seen enemies into one hold command while spawning", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    const commands = brain.decide(
      observation({ currentWave: 1, remainingScheduledSpawns: 3, enemies: [enemy(1, 2, 3), enemy(2, 4, 3)] }),
      memory,
    );
    expect(commands).toHaveLength(1);
    const command = commands[0]!;
    expect(command.type).toBe("llm:routeGroup");
    if (command.type === "llm:routeGroup") {
      expect(command.hold).toBe(true);
      expect(command.enemyIds).toEqual([1, 2]);
      expect(command.holdTile).toBeUndefined();
    }
    expect(memory.seenByWave.get(1)).toEqual(new Set([1, 2]));
  });

  it("does not re-dispatch holds for already-seen enemies (idempotent)", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    brain.decide(observation({ currentWave: 1, remainingScheduledSpawns: 3, enemies: [enemy(1, 2, 3)] }), memory);
    const second = brain.decide(
      observation({ currentWave: 1, remainingScheduledSpawns: 2, enemies: [enemy(1, 2, 3)] }),
      memory,
    );
    expect(second).toHaveLength(0);
    expect(memory.seenByWave.get(1)).toEqual(new Set([1]));
  });

  it("emits exactly one empty-waypoint rush when the wave has fully emerged", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    brain.decide(
      observation({ currentWave: 1, remainingScheduledSpawns: 1, enemies: [enemy(1, 2, 3), enemy(2, 4, 3)] }),
      memory,
    );
    const rush = brain.decide(
      observation({
        currentWave: 1,
        remainingScheduledSpawns: 0,
        pendingEnemyCount: 0,
        enemies: [enemy(1, 2, 3), enemy(2, 4, 3)],
      }),
      memory,
    );
    expect(rush).toHaveLength(1);
    const command = rush[0]!;
    expect(command.type).toBe("llm:routeGroup");
    if (command.type === "llm:routeGroup") {
      expect(command.hold).toBe(false);
      expect(command.waypoints).toEqual([]);
      expect(command.enemyIds).toEqual([1, 2]);
    }
    expect(memory.seenByWave.get(1)).toBeUndefined();
    expect(memory.lastRushWaveNumber).toBe(1);
  });

  it("does NOT rush while remainingScheduledSpawns > 0", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    brain.decide(observation({ currentWave: 1, remainingScheduledSpawns: 5, enemies: [enemy(1, 2, 3)] }), memory);
    // Overflow pending cleared but wave still has scheduled spawns → no rush.
    const commands = brain.decide(
      observation({ currentWave: 1, remainingScheduledSpawns: 4, pendingEnemyCount: 0, enemies: [enemy(1, 2, 3)] }),
      memory,
    );
    expect(commands.some((c) => c.type === "llm:routeGroup" && c.hold === false)).toBe(false);
  });

  it("sends off a wave the timer cut short as soon as the next one starts, and holds only the new wave", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    const firstWave = [enemy(1, 2, 3, 1), enemy(2, 4, 3, 1)];
    brain.decide(observation({ currentWave: 1, remainingScheduledSpawns: 3, enemies: firstWave }), memory);
    const commands = brain.decide(
      observation({ currentWave: 2, remainingScheduledSpawns: 5, enemies: [...firstWave, enemy(3, 6, 3, 2)] }),
      memory,
    );
    expect(commands).toEqual([
      { commandId: 0, type: "llm:routeGroup", enemyIds: [1, 2], hold: false, waypoints: [] },
      { commandId: 0, type: "llm:routeGroup", enemyIds: [3], hold: true, waypoints: [] },
    ]);
    expect(memory.seenByWave).toEqual(new Map([[2, new Set([3])]]));
  });

  it("leaves a rushing wave alone when the next wave starts", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    const firstWave = [enemy(1, 2, 3, 1), enemy(2, 4, 3, 1)];
    brain.decide(observation({ currentWave: 1, remainingScheduledSpawns: 1, enemies: firstWave }), memory);
    brain.decide(observation({ currentWave: 1, remainingScheduledSpawns: 0, enemies: firstWave }), memory);
    const commands = brain.decide(
      observation({ currentWave: 2, remainingScheduledSpawns: 5, enemies: [...firstWave, enemy(3, 6, 3, 2)] }),
      memory,
    );
    expect(commands).toEqual([{ commandId: 0, type: "llm:routeGroup", enemyIds: [3], hold: true, waypoints: [] }]);
  });

  it("names only live enemies in a rush, so a long wave stays within the command's id limit", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    for (let firstId = 0; firstId < 300; firstId += 50) {
      const enemies = Array.from({ length: 50 }, (_, offset) => enemy(firstId + offset, 2, 3, 1));
      brain.decide(observation({ currentWave: 1, remainingScheduledSpawns: 5, enemies }), memory);
    }
    const survivor = enemy(299, 2, 3, 1);
    const [rush] = brain.decide(
      observation({ currentWave: 1, remainingScheduledSpawns: 0, enemies: [survivor] }),
      memory,
    );
    expect(rush).toEqual({ commandId: 0, type: "llm:routeGroup", enemyIds: [299], hold: false, waypoints: [] });
    expect(validateCommand(rush!, null)).toBeNull();
  });

  it("rushes a wave that fills the board, and lets the rest of it follow", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    const board = Array.from({ length: gameplayEnemyCap }, (_, index) => enemy(index + 1, 2, 3, 85));
    brain.decide(observation({ currentWave: 85, remainingScheduledSpawns: 20, enemies: board.slice(1) }), memory);
    const rush = brain.decide(observation({ currentWave: 85, remainingScheduledSpawns: 19, enemies: board }), memory);
    expect(rush).toHaveLength(1);
    expect(rush[0]).toMatchObject({ type: "llm:routeGroup", hold: false });
    const later = [...board.slice(10), enemy(200, 2, 3, 85)];
    expect(brain.decide(observation({ currentWave: 85, remainingScheduledSpawns: 9, enemies: later }), memory)).toEqual(
      [],
    );
  });

  it("resets per wave: a fresh wave's enemies are not treated as already-seen", () => {
    const brain = createStubbyBrain() as unknown as SyncBrain;
    const memory = freshCommanderMemory();
    brain.decide(observation({ currentWave: 1, remainingScheduledSpawns: 3, enemies: [enemy(1, 2, 3)] }), memory);
    // New wave with a previously-seen id reused — it must be held again for the new wave.
    const commands = brain.decide(
      observation({ currentWave: 2, remainingScheduledSpawns: 3, enemies: [enemy(1, 2, 3)] }),
      memory,
    );
    const holds = commands.filter((c) => c.type === "llm:routeGroup" && c.hold === true);
    expect(holds).toHaveLength(1);
    if (holds[0]!.type === "llm:routeGroup") {
      expect(holds[0]!.enemyIds).toEqual([1]);
    }
    expect(memory.seenByWave.get(2)).toEqual(new Set([1]));
  });
});
