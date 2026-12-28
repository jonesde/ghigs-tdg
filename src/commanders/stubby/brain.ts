import type { Command } from "@/sim/Command.js";
import { gameplayEnemyCap } from "@/sim/enemies/enemyCaps.js";
import type { CommanderBrain, CommanderMemory } from "../brain.js";
import type { CommanderObservation } from "../observation.js";

// Sergeant Stubby — hold-then-rush. While the current wave is still emerging he
// holds each of its enemies at its current tile; once the whole wave has emerged
// (no scheduled spawns and no overflow-pending enemies) he releases them in one rush
// to the base, and that wave stays released. seenByWave holds the ids still on hold,
// keyed by wave number, so a rush already under way is never held again.
export function createStubbyBrain(): CommanderBrain {
  return {
    decide(observation: CommanderObservation, memory: CommanderMemory): Command[] {
      const commands: Command[] = [];
      const currentWave = observation.wave.currentWave;
      const liveIds = new Set(observation.enemies.map((enemy) => enemy.id));

      // Only live ids: a wave can outgrow the command's id limit over its whole life.
      const release = (heldIds: Set<number>): void => {
        const enemyIds = Array.from(heldIds).filter((id) => liveIds.has(id));
        if (enemyIds.length === 0) return;
        commands.push({ commandId: 0, type: "llm:routeGroup", enemyIds, hold: false, waypoints: [] });
      };

      // The wave timer can start the next wave before the last one has fully emerged.
      for (const [wave, heldIds] of memory.seenByWave) {
        if (wave === currentWave) continue;
        release(heldIds);
        memory.seenByWave.delete(wave);
      }
      if (memory.lastRushWaveNumber === currentWave) return commands;

      const heldIds = memory.seenByWave.get(currentWave) ?? new Set<number>();
      const waveStillEmerging = observation.wave.remainingScheduledSpawns > 0 || observation.wave.pendingEnemyCount > 0;
      // At the live cap nothing more can emerge until something dies, and held enemies do not.
      const boardIsFull = observation.enemies.length >= gameplayEnemyCap;

      if (waveStillEmerging && !boardIsFull) {
        const freshIds: number[] = [];
        for (const enemy of observation.enemies) {
          if ((enemy.wave ?? currentWave) !== currentWave || heldIds.has(enemy.id)) continue;
          heldIds.add(enemy.id);
          freshIds.push(enemy.id);
        }
        memory.seenByWave.set(currentWave, heldIds);
        // One batched hold per tick, without holdTile: the engine parks each enemy
        // at its current tile at apply time, which is fresher than the observed tile.
        if (freshIds.length > 0) {
          commands.push({ commandId: 0, type: "llm:routeGroup", enemyIds: freshIds, hold: true, waypoints: [] });
        }
        memory.phase = "holding";
        return commands;
      }

      if (heldIds.size > 0) {
        release(heldIds);
        memory.seenByWave.delete(currentWave);
        memory.lastRushWaveNumber = currentWave;
        memory.phase = "rushing";
      }
      return commands;
    },
  };
}
