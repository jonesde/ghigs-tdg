import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createBrain } from "@/commanders/brain.js";
import { buildObservation } from "@/commanders/observation.js";
import type { CommanderSnapshotSlice } from "@/commanders/protocol.js";
import { forgetRelayRun, resetRelayForTests, startRelay, stopRelay } from "@/commanders/relay.js";
import type { GameEngine } from "@/sim/GameEngine.js";
import { GameState } from "@/sim/GameRunState.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { resetSnapshotMirror, SnapshotStore } from "@/sim/SnapshotStore.js";
import { useGameStore } from "@/stores/game.js";
import { freshCommanderMemory } from "../../helpers/commander-memory.js";
import { createTestEngine } from "../../helpers/engine-snapshot.js";

const framesPerRelayTick = 10;
const frameMs = 25;

describe("relay against a running engine", () => {
  const workerMessages: { type: string; slice?: CommanderSnapshotSlice }[] = [];
  let snapshotStore: SnapshotStore;

  const slices = (): CommanderSnapshotSlice[] =>
    workerMessages.flatMap((message) => (message.slice ? [message.slice] : []));

  // One relay interval of play: a snapshot every frame, of which the relay sees the last.
  async function playOneRelayTick(engine: GameEngine): Promise<void> {
    for (let frame = 0; frame < framesPerRelayTick; frame++) {
      engine.update(frameMs / 1000);
      snapshotStore.apply(structuredClone(buildSnapshot(engine, 0)));
      await vi.advanceTimersByTimeAsync(frameMs);
    }
  }

  // What SvgGameRoot does when it creates the sim worker of a run.
  function startRun(): GameEngine {
    resetSnapshotMirror();
    forgetRelayRun();
    snapshotStore = new SnapshotStore(useGameStore());
    const engine = createTestEngine(0);
    engine.runState.state = GameState.PLAYING;
    engine.runState.gold = 100_000;
    return engine;
  }

  function buildTowerWhere(engine: GameEngine, accepts: (tileX: number, tileY: number) => boolean): void {
    const grid = engine.grid!;
    for (let tileY = 0; tileY < grid.height; tileY++) {
      for (let tileX = 0; tileX < grid.width; tileX++) {
        if (!grid.canBuild(tileX, tileY) || !accepts(tileX, tileY)) continue;
        const world = grid.tileToWorld(tileX, tileY);
        engine.runState.selectedTowerType = "basic";
        engine.handleClick(world.x, world.y);
        return;
      }
    }
    throw new Error("no tile accepted the tower");
  }

  beforeEach(() => {
    vi.useFakeTimers();
    setActivePinia(createPinia());
    resetRelayForTests();
    workerMessages.length = 0;
    vi.stubGlobal(
      "Worker",
      class {
        postMessage(message: { type: string; slice?: CommanderSnapshotSlice }): void {
          workerMessages.push(message);
        }
        terminate(): void {}
      },
    );
  });

  afterEach(() => {
    stopRelay();
    resetSnapshotMirror();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it("hands over the nav field although only one snapshot between two polls carries it", async () => {
    const engine = startRun();
    await playOneRelayTick(engine);
    startRelay("stubbs");
    await playOneRelayTick(engine);
    const { pathVersion } = engine.grid!;
    buildTowerWhere(engine, (tileX, tileY) => engine.grid!.isPath(tileX, tileY));
    expect(engine.grid!.pathVersion).toBeGreaterThan(pathVersion);
    await playOneRelayTick(engine);
    await playOneRelayTick(engine);
    expect(slices().length).toBeGreaterThanOrEqual(3);
    for (const slice of slices()) expect(slice.nav).toBeDefined();
    expect(slices()[slices().length - 1]!.nav!.pathVersion).toBe(engine.grid!.pathVersion);
  });

  it("gives Stubbs what he needs to send a wave at a tower", async () => {
    const engine = startRun();
    const nearBase = (tileX: number, tileY: number) => engine.navDistanceField!.getDistanceToBase(tileX, tileY) === 3;
    buildTowerWhere(engine, (tileX, tileY) => engine.grid!.isTerrain(tileX, tileY) && nearBase(tileX + 1, tileY));
    engine.waveManager!.startNextWave();
    startRelay("stubbs");
    for (let tick = 0; tick < 12; tick++) await playOneRelayTick(engine);
    const brain = createBrain("stubbs");
    const memory = freshCommanderMemory();
    const commandTypes = slices().flatMap((slice) =>
      (brain.decide(buildObservation(slice), memory) as { type: string }[]).map((command) => command.type),
    );
    expect(commandTypes).toContain("llm:siegeTower");
  });

  it("starts a new run without the nav field and observation count of the last one", async () => {
    const firstRun = startRun();
    startRelay("stubbs");
    await playOneRelayTick(firstRun);
    await playOneRelayTick(firstRun);
    expect(slices()[slices().length - 1]!.observationId).toBeGreaterThan(1);

    const secondRun = startRun();
    workerMessages.length = 0;
    // The first frames of a run can reach the relay before any nav field does.
    const snapshot = structuredClone(buildSnapshot(secondRun, 0));
    snapshot.navField = undefined as never;
    snapshotStore.apply(snapshot);
    await vi.advanceTimersByTimeAsync(250);
    expect(slices()[0]!.observationId).toBe(1);
    expect(slices()[0]!.nav).toBeFalsy();
  });

  it("posts while the run is playing or paused, and stops once it has ended", async () => {
    const engine = startRun();
    startRelay("stubby");
    await playOneRelayTick(engine);
    engine.togglePause();
    expect(engine.runState.state).toBe(GameState.PAUSED);
    await playOneRelayTick(engine);
    expect(slices().map((slice) => slice.meta.state)).toEqual([GameState.PLAYING, GameState.PAUSED]);

    engine.endGame(false);
    snapshotStore.apply(structuredClone(buildSnapshot(engine, 0)));
    await vi.advanceTimersByTimeAsync(5000);
    expect(slices()).toHaveLength(2);
  });
});
