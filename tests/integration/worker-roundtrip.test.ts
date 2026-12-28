/**
 * Worker round-trip smoke test (Phase 7).
 *
 * A real `import GameWorker from "@/sim/WorkerEntry.ts?worker"` does not run
 * under Vitest's jsdom pool reliably, so we exercise the worker's actual
 * message-handler logic directly. The worker module binds its `onmessage` and
 * reads `self.postMessage` at runtime, so we install a `self` interceptor that
 * captures `postMessage` output while preserving the rest of the jsdom global
 * scope. This matters under the Rapier physics flag: `world.step()` reaches
 * into Web APIs (TextEncoder, etc.) on `self`, so replacing `self` wholesale
 * with a bare mock would break stepping. We therefore override only the two
 * members the worker touches (`postMessage`, `onmessage`) and restore them
 * afterwards.
 *
 * Time is Vitest's fake clock: the worker's loop is a setTimeout that measures
 * performance.now(), so on the real clock a busy machine decides how many ticks
 * fit into a wait, and the exact snapshot counts below fail at random.
 */
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import type { Command } from "@/sim/Command.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { Grid } from "@/sim/grid/Grid.js";
import { getMap } from "@/sim/grid/Map.js";
import { initNavMesh } from "@/sim/navmesh/recastContext.js";
import { initPhysics } from "@/sim/physics/rapierContext.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import type { MainToWorkerMessage, WorkerToMainMessage } from "@/sim/WorkerProtocol.js";
import { createTestPersistState, createTestThemeBundle } from "../helpers/mock-stores";
import { freshEngine } from "../helpers/simFixtures";

type WorkerMessageHandler = ((event: { data: MainToWorkerMessage }) => void) | null;

type SnapshotMessage = Extract<WorkerToMainMessage, { type: "snapshot" }>;

function snapshotMessages(messages: WorkerToMainMessage[]): SnapshotMessage[] {
  return messages.filter((m): m is SnapshotMessage => m.type === "snapshot");
}

describe("worker round-trip", () => {
  // `self` is the jsdom global; we keep it intact (Rapier needs its Web APIs)
  // and only swap `postMessage` so we can capture the worker's output. The
  // worker binds its `onmessage` handler once at module import (module
  // caching), so we leave that binding in place across tests and only manage
  // `postMessage` (re-installed per test, restored after).
  const workerScope = globalThis.self as unknown as {
    postMessage: (message: WorkerToMainMessage) => void;
    onmessage: WorkerMessageHandler;
  };
  const gw = globalThis as unknown as {
    self: { postMessage: (message: WorkerToMainMessage) => void; onmessage: WorkerMessageHandler } | undefined;
  };
  const originalPostMessage = workerScope.postMessage;
  const posted: WorkerToMainMessage[] = [];
  // `mockSelf` aliases the live worker scope so the test can invoke the handler
  // the worker registered via `self.onmessage = ...`.
  const mockSelf = workerScope;

  // The first init compiles both WASM modules on real threads, which a fake clock
  // cannot wait for. Later inits resolve at once.
  beforeAll(async () => {
    await initPhysics();
    await initNavMesh();
  });

  // Re-install the capture interceptor before each test (afterEach restores it,
  // so the next test must re-apply it).
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "performance"] });
    workerScope.postMessage = (msg: WorkerToMainMessage) => {
      posted.push(msg);
    };
  });

  afterEach(() => {
    workerScope.postMessage = originalPostMessage;
    ackReceived = 0;
    vi.useRealTimers();
  });
  function sendInit(runSeed = 1): void {
    const [persistState, themeBundle] = [createTestPersistState(), createTestThemeBundle()];
    mockSelf.onmessage!({ data: { type: "init", persistState, themeBundle, mapIndex: 0, runSeed } });
  }
  function sendCommand(command: Command): void {
    mockSelf.onmessage!({ data: { type: "command", command } });
  }
  function sendDispose(): void {
    mockSelf.onmessage!({ data: { type: "dispose" } });
  }
  function snapshotCount(): number {
    return snapshotMessages(posted).length;
  }
  async function wait(milliseconds: number): Promise<void> {
    await vi.advanceTimersByTimeAsync(milliseconds);
  }
  async function waitFor(condition: () => boolean, timeoutMs = 1000, intervalMs = 10): Promise<boolean> {
    for (let waitedMs = 0; waitedMs < timeoutMs && !condition(); waitedMs += intervalMs) await wait(intervalMs);
    return condition();
  }

  // Counts acks actually delivered to the worker (the worker processes snapshotAck
  // synchronously), so this equals "acks received by the worker" used by the
  // backpressure assertions below.
  let ackReceived = 0;
  // Mirrors the real main thread: ack the frameId of the most recently posted
  // snapshot — the one the rAF loop would just have rendered.
  function latestPostedFrameId(): number {
    const snapshots = snapshotMessages(posted);
    return snapshots[snapshots.length - 1]?.snapshot.frameId ?? 0;
  }
  function sendAck(): void {
    mockSelf.onmessage!({ data: { type: "snapshotAck", frameId: latestPostedFrameId() } });
    ackReceived++;
  }
  // Drives a fake main-thread rAF that posts one ack roughly every frame. Returns
  // a stop() to clear the interval. Each tick counts as one received ack.
  function startAckDriver(intervalMs = 16): { stop: () => void; acks: () => number } {
    const handle = setInterval(sendAck, intervalMs);
    return { stop: () => clearInterval(handle), acks: () => ackReceived };
  }

  it("initializes and produces snapshots with expected meta", async () => {
    gw.self = mockSelf;
    posted.length = 0;

    // Import after self is installed so the module binds self.onmessage to the mock.
    await import("@/sim/WorkerEntry.js");
    expect(typeof mockSelf.onmessage).toBe("function");

    sendInit();

    // Let the setTimeout-driven fixed-timestep loop run a few ticks.
    await waitFor(() => snapshotMessages(posted).length > 0);

    // Stop the loop cleanly.
    mockSelf.onmessage!({ data: { type: "dispose" } });

    const snapshots = snapshotMessages(posted);
    expect(snapshots.length).toBeGreaterThan(0);

    const firstSnapshot = snapshots[0]!.snapshot;
    expect(firstSnapshot.meta.mapIndex).toBe(0);
    expect(firstSnapshot.meta.gold).toBeGreaterThan(0);
  });

  it("builds a tower via selectBuildType + input:click commands", async () => {
    gw.self = mockSelf;
    posted.length = 0;

    await import("@/sim/WorkerEntry.js");

    // Find a buildable tile so the click actually places a tower (catches the
    // bug where the worker never received the active build type).
    const mapData = getMap(0);
    const grid = new Grid(mapData);
    let buildTile: { tx: number; ty: number } | null = null;
    for (let ty = 0; ty < grid.height && !buildTile; ty++) {
      for (let tx = 0; tx < grid.width && !buildTile; tx++) {
        if (grid.canBuild(tx, ty)) buildTile = { tx, ty };
      }
    }
    expect(buildTile).not.toBeNull();

    sendInit();

    // Select a build type (this is what the main thread sends via the command seam).
    mockSelf.onmessage!({
      data: { type: "command", command: { commandId: 1, type: "action:selectBuildType", towerType: "basic" } },
    });

    await waitFor(() => snapshotMessages(posted).some((m) => m.snapshot.meta.selectedTowerType === "basic"));
    const afterSelect = snapshotMessages(posted);
    expect(afterSelect[afterSelect.length - 1]!.snapshot.meta.selectedTowerType).toBe("basic");

    // Click the buildable tile to place a tower.
    const ts = 36;
    mockSelf.onmessage!({
      data: {
        type: "command",
        command: {
          commandId: 2,
          type: "input:click",
          worldX: buildTile!.tx * ts + 18,
          worldY: buildTile!.ty * ts + 18,
        },
      },
    });

    await wait(80);
    mockSelf.onmessage!({ data: { type: "dispose" } });

    const finalSnapshots = snapshotMessages(posted);
    expect(finalSnapshots.length).toBeGreaterThan(0);
    const last = finalSnapshots[finalSnapshots.length - 1]!.snapshot;
    expect(last.towers.length).toBeGreaterThan(0);
  });

  it("(Finding 3a) posts no snapshot while paused and idle", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40); // baseline snapshot posts while paused

    // Start the game running so the loop actively posts.
    sendCommand({ commandId: 1, type: "action:togglePause" });
    await wait(120);
    const runningCount = snapshotCount();
    expect(runningCount).toBeGreaterThan(1);

    // Pause: scaledDt becomes 0. The pause command itself posts once (it mutated
    // state that tick), then the idle skip must hold for every subsequent tick.
    sendCommand({ commandId: 2, type: "action:togglePause" });
    await wait(120);
    expect(snapshotCount()).toBe(runningCount + 1);
    await wait(120);
    expect(snapshotCount()).toBe(runningCount + 1);
    sendDispose();
  });

  it("(Finding 3b) posts exactly one snapshot on the frame a command applies while paused", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await waitFor(() => snapshotCount() > 0);

    // Paused + idle: only the baseline snapshot was posted.
    const before = snapshotCount();
    expect(before).toBeGreaterThan(0);

    // A state-mutating command (selectBuildType) must force exactly one post.
    sendCommand({ commandId: 3, type: "action:selectBuildType", towerType: "basic" });
    await waitFor(() => snapshotCount() >= before + 1);
    expect(snapshotCount()).toBe(before + 1);
    // Duplicates would arrive within a few loop ticks; give the window a beat.
    await wait(40);
    expect(snapshotCount()).toBe(before + 1);
    sendDispose();
  });

  it("(Finding 3c) posts the terminal snapshot exactly once before the loop stops", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);

    const before = snapshotCount();
    sendCommand({ commandId: 4, type: "action:debugEndRun", victory: true });
    await wait(50);
    // Exactly one terminal snapshot was posted.
    expect(snapshotCount()).toBe(before + 1);
    const terminal = snapshotMessages(posted)[snapshotMessages(posted).length - 1]!;
    expect(terminal.snapshot.meta.state).toBe("victory");
    // Loop is stopped: no further snapshots even after a long wait.
    await wait(100);
    expect(snapshotCount()).toBe(before + 1);
    sendDispose();
  });

  it("(Finding 3d) a subsequent init re-enables the loop cleanly", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);

    // Drive to terminal, loop stops.
    sendCommand({ commandId: 5, type: "action:debugEndRun", victory: true });
    await wait(50);
    expect(snapshotMessages(posted).some((m) => m.snapshot.meta.state === "victory")).toBe(true);

    // Re-init on the same (stopped) worker → loop resumes, fresh baseline snapshot.
    const beforeReinit = snapshotCount();
    sendInit();
    await wait(60);
    expect(snapshotCount()).toBeGreaterThan(beforeReinit);
    const resumed = snapshotMessages(posted)[snapshotMessages(posted).length - 1]!;
    // Fresh run starts paused again.
    expect(resumed.snapshot.meta.state).toBe("paused");
    sendDispose();
  });

  it("action:syncPersist reaches the engine and forces a snapshot post", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40); // baseline snapshot

    const before = snapshotCount();
    const syncedState = createTestPersistState();
    syncedState.unlocked.basic!.variantA[0] = true;
    sendCommand({
      commandId: 6,
      type: "action:syncPersist",
      unlocked: syncedState.unlocked,
      generalAddons: syncedState.generalAddons,
      baseUnlocks: syncedState.baseUnlocks,
      gemDelta: 0,
    });
    await wait(40);
    // syncPersist returns true → the worker must post a fresh snapshot.
    expect(snapshotCount()).toBe(before + 1);
    sendDispose();
  });

  it("action:debug addGold reaches the worker and reflects in the snapshot", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40); // baseline snapshot

    const before = snapshotCount();
    const beforeGold = snapshotMessages(posted)[snapshotMessages(posted).length - 1]!.snapshot.meta.gold;
    sendCommand({ commandId: 7, type: "action:debug", kind: "addGold", amount: 500 });
    await wait(40);
    // debug returns true → a fresh snapshot is posted.
    expect(snapshotCount()).toBe(before + 1);
    const afterGold = snapshotMessages(posted)[snapshotMessages(posted).length - 1]!.snapshot.meta.gold;
    expect(afterGold).toBe(beforeGold + 500);
    sendDispose();
  });

  it("(P2-1a) no ack → only baseline + command-induced frames; running-idle ticks drop", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40); // baseline posts while paused (awaitingAck = true)

    // Go running with NO acks sent from the "main thread".
    sendCommand({ commandId: 1, type: "action:togglePause" });
    await wait(40);
    // Exactly two snapshots: baseline + the togglePause forced post.
    expect(snapshotCount()).toBe(2);

    // Further running-idle ticks must be dropped (awaitingAck still true).
    await wait(120);
    expect(snapshotCount()).toBe(2);
    sendDispose();
  });

  it("(P2-1b) with ack each frame → rate-matched; snapshots track received acks", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);
    // Baseline (1) posted while paused.

    // Start running. The togglePause command is itself a forced post.
    sendCommand({ commandId: 1, type: "action:togglePause" });
    await wait(20);
    const postsBeforeAckLoop = snapshotCount(); // baseline + togglePause
    expect(postsBeforeAckLoop).toBeGreaterThanOrEqual(2);

    // Drive a fake main-thread rAF that acks one snapshot per frame (~16ms),
    // with no further commands, for ~250ms.
    const driver = startAckDriver(16);
    await wait(250);
    driver.stop();

    // Posts made after the running start must track the acks the worker actually
    // received. The tolerance is the two timers being out of step. A command sent
    // mid-segment would add +1; none is sent here, so upper bound is ackCount.
    const postsAfterStart = snapshotCount() - postsBeforeAckLoop;
    const acks = driver.acks();
    expect(postsAfterStart).toBeGreaterThanOrEqual(acks - 2);
    expect(postsAfterStart).toBeLessThanOrEqual(acks + 2);
    sendDispose();
  });

  it("(P2-1b-frameId) ignores a stale ack; acks the last posted frame releases the gate", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40); // baseline posts (awaitingAck = true)
    const baselineFrameId = latestPostedFrameId();

    // Go running. togglePause is a forced post; afterwards awaitingAck is true and
    // running-idle ticks must drop until a current-frame ack arrives.
    sendCommand({ commandId: 1, type: "action:togglePause" });
    await wait(40);
    const postsAfterStart = snapshotCount();
    expect(postsAfterStart).toBeGreaterThanOrEqual(2);

    // Stale ack (the baseline frame, older than the last post) must NOT release.
    mockSelf.onmessage!({ data: { type: "snapshotAck", frameId: baselineFrameId } });
    await wait(120);
    expect(snapshotCount()).toBe(postsAfterStart);

    // Acking the last posted frame releases the gate; running ticks post again.
    sendAck();
    await wait(120);
    expect(snapshotCount()).toBeGreaterThan(postsAfterStart);
    sendDispose();
  });

  it("(P2-1b-paused) a command while paused force-posts exactly one snapshot", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);
    const before = snapshotCount(); // baseline only (paused + idle)

    // Select a build type while paused — must force exactly one post.
    sendCommand({ commandId: 3, type: "action:selectBuildType", towerType: "basic" });
    await wait(40);
    expect(snapshotCount()).toBe(before + 1);
    // And a subsequent paused-idle tick must still be gated (awaitingAck was reset
    // false by the pausedMutation post, but idle → no post anyway).
    await wait(60);
    expect(snapshotCount()).toBe(before + 1);
    sendDispose();
  });

  it("(P2-1c) terminal → exactly one final post regardless of awaitingAck", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);
    // Baseline posts (awaitingAck = true). Send NO ack, then drive to victory.
    const before = snapshotCount();

    sendCommand({ commandId: 4, type: "action:debugEndRun", victory: true });
    await wait(50);
    // Exactly one terminal snapshot was posted even though awaitingAck was set.
    expect(snapshotCount()).toBe(before + 1);
    const terminal = snapshotMessages(posted)[snapshotMessages(posted).length - 1]!;
    expect(terminal.snapshot.meta.state).toBe("victory");
    // Loop is stopped: no further snapshots even after a long wait.
    await wait(100);
    expect(snapshotCount()).toBe(before + 1);
    sendDispose();
  });

  it("(P2-1d) init re-entry resets the gate; fresh baseline posts and running frames resume with acks", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);

    // Drive to terminal (sets the gate via awaitingAck on the baseline).
    sendCommand({ commandId: 5, type: "action:debugEndRun", victory: true });
    await wait(50);
    expect(snapshotMessages(posted).some((m) => m.snapshot.meta.state === "victory")).toBe(true);

    // Re-init on the same (stopped) worker → gate resets, fresh baseline posts.
    const beforeReinit = snapshotCount();
    sendInit();
    await wait(40);
    expect(snapshotCount()).toBeGreaterThan(beforeReinit);
    const resumed = snapshotMessages(posted)[snapshotMessages(posted).length - 1]!;
    expect(resumed.snapshot.meta.state).toBe("paused");

    // Now run with acks flowing: running frames must resume posting.
    sendCommand({ commandId: 6, type: "action:togglePause" });
    await wait(20);
    const postsBeforeAckLoop = snapshotCount();
    const driver = startAckDriver(16);
    await wait(200);
    driver.stop();
    const postsAfterStart = snapshotCount() - postsBeforeAckLoop;
    const acks = driver.acks();
    expect(postsAfterStart).toBeGreaterThanOrEqual(acks - 2);
    expect(postsAfterStart).toBeLessThanOrEqual(acks + 2);
    sendDispose();
  });

  it("tells the player when the saved run cannot be restored, drops it, and only then", async () => {
    gw.self = mockSelf;
    await import("@/sim/WorkerEntry.js");
    const saved = freshEngine(36);
    const checkpoint = saved.captureCheckpoint()!;
    saved.dispose();
    const otherBoard = structuredClone(checkpoint);
    otherBoard.progressive!.config.seed += 1;

    const checkpointMessages = () => posted.filter((message) => message.type === "checkpoint");
    async function noticesAfterResuming(sent: RunCheckpoint): Promise<string[]> {
      posted.length = 0;
      mockSelf.onmessage!({
        data: {
          type: "init",
          persistState: createTestPersistState(),
          themeBundle: createTestThemeBundle(),
          mapIndex: 36,
          runSeed: 1,
          checkpoint: sent,
        },
      });
      expect(await waitFor(() => posted.some((message) => message.type === "workerReady"))).toBe(true);
      return posted.flatMap((message) =>
        message.type === "notifyUi" && message.event.type === "showNotification" ? [message.event.message] : [],
      );
    }

    expect(await noticesAfterResuming(checkpoint)).toEqual([]);
    expect(checkpointMessages()).toEqual([]);
    const notices = await noticesAfterResuming(otherBoard);
    expect(notices).toHaveLength(1);
    expect(notices[0]).toContain("could not be restored");
    expect(checkpointMessages()).toEqual([{ type: "checkpoint", checkpoint: null }]);
    sendDispose();
  });

  it("saves the run's gems on dispose, and ends the run unless it is to be kept", async () => {
    await import("@/sim/WorkerEntry.js");
    const saved = freshEngine(0);
    const checkpoint = { ...saved.captureCheckpoint()!, wave: 12 };
    saved.dispose();

    async function postedByDispose(keepRun: boolean): Promise<WorkerToMainMessage[]> {
      posted.length = 0;
      const persistState = createTestPersistState();
      const gemsBefore = persistState.gems;
      mockSelf.onmessage!({
        data: { type: "init", persistState, themeBundle: createTestThemeBundle(), mapIndex: 0, runSeed: 1, checkpoint },
      });
      expect(await waitFor(() => posted.some((message) => message.type === "workerReady"))).toBe(true);
      posted.length = 0;
      sendCommand({ commandId: 1, type: "action:debug", kind: "addGems", amount: 7 });
      mockSelf.onmessage!({ data: { type: "dispose", ...(keepRun && { keepRun }) } });
      expect(posted[posted.length - 1]).toEqual({ type: "disposed" });
      const saves = posted.flatMap((message) => (message.type === "schedulePersistSave" ? [message.state] : []));
      expect(saves).toHaveLength(1);
      expect(saves[0]!.runHistory).toHaveLength(keepRun ? 0 : 1);
      if (keepRun) expect(saves[0]!.gems).toBe(gemsBefore + 7);
      else expect(saves[0]!.gems).toBeGreaterThan(gemsBefore + 7);
      return posted.filter((message) => message.type === "checkpoint" || message.type === "notifyUi");
    }

    expect(await postedByDispose(true)).toEqual([]);
    const ended = await postedByDispose(false);
    expect(ended).toContainEqual({ type: "checkpoint", checkpoint: null });
    expect(ended).toContainEqual({ type: "notifyUi", event: expect.objectContaining({ type: "endGame" }) });
  });

  it("loads the map with the run seed of the init message", async () => {
    posted.length = 0;
    const seeds: number[] = [];
    const loadMap = vi.spyOn(GameEngine.prototype, "loadMap").mockImplementation(function (this: GameEngine) {
      seeds.push(this.runSeed);
      throw new Error("the seed is all this test needs");
    });
    sendInit(4711);
    expect(await waitFor(() => posted.some((message) => message.type === "initFailed"))).toBe(true);
    loadMap.mockRestore();
    expect(seeds).toEqual([4711]);
  });

  it("reports an init that failed, and can start the next run", async () => {
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    vi.spyOn(GameEngine.prototype, "loadMap").mockImplementationOnce(() => {
      throw new Error("no such map");
    });
    sendInit();
    await wait(40);
    expect(posted.map((message) => message.type)).toEqual(["initFailed"]);
    // Leaving saves nothing: no history entry, no gems, no word on the stored checkpoint.
    mockSelf.onmessage!({ data: { type: "dispose", keepRun: true } });
    expect(posted.map((message) => message.type)).toEqual(["initFailed", "disposed"]);

    sendInit();
    expect(await waitFor(() => snapshotCount() > 0)).toBe(true);
    sendDispose();
  });

  it("tells the player once when ticks keep failing, and not for a single failure", async () => {
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);
    sendCommand({ commandId: 1, type: "action:togglePause" });
    await wait(40);
    const notices = () =>
      posted.filter((message) => message.type === "notifyUi" && message.event.type === "showNotification");
    const update = vi.spyOn(GameEngine.prototype, "update");
    const failure = () => {
      throw new Error("broken step");
    };
    update.mockImplementationOnce(failure);
    await wait(1000);
    expect(posted.filter((message) => message.type === "workerError")).toHaveLength(1);
    expect(notices()).toHaveLength(0);

    update.mockImplementation(failure);
    await wait(3000);
    expect(notices()).toHaveLength(1);
    update.mockRestore();
    sendDispose();
  });

  it("commanderHold freezes simSeconds while the run stays playing", async () => {
    gw.self = mockSelf;
    posted.length = 0;
    await import("@/sim/WorkerEntry.js");
    sendInit();
    await wait(40);

    sendCommand({ commandId: 1, type: "action:togglePause" });
    const driver = startAckDriver(16);
    const started = await waitFor(() => {
      const snapshots = snapshotMessages(posted);
      const latest = snapshots[snapshots.length - 1];
      const simSeconds = latest?.snapshot.meta.simSeconds ?? 0;
      return latest !== undefined && latest.snapshot.meta.state === "playing" && simSeconds > 0;
    });
    expect(started).toBe(true);

    sendCommand({ commandId: 2, type: "action:commanderHold", hold: true });
    const held = await waitFor(() => {
      const snapshots = snapshotMessages(posted);
      const latest = snapshots[snapshots.length - 1];
      return latest?.snapshot.meta.commanderHold === true;
    });
    expect(held).toBe(true);
    const snapshotsAtHold = snapshotMessages(posted);
    const heldSnapshot = snapshotsAtHold[snapshotsAtHold.length - 1]!;
    const frozenSimSeconds = heldSnapshot.snapshot.meta.simSeconds ?? 0;
    expect(heldSnapshot.snapshot.meta.state).toBe("playing");

    await wait(200);
    const snapshotsWhileHeld = snapshotMessages(posted);
    const stillHeld = snapshotsWhileHeld[snapshotsWhileHeld.length - 1]!;
    expect(stillHeld.snapshot.meta.commanderHold).toBe(true);
    expect(stillHeld.snapshot.meta.state).toBe("playing");
    expect(stillHeld.snapshot.meta.simSeconds ?? 0).toBe(frozenSimSeconds);

    sendCommand({ commandId: 3, type: "action:commanderHold", hold: false });
    const released = await waitFor(() => {
      const snapshots = snapshotMessages(posted);
      const latest = snapshots[snapshots.length - 1];
      return (
        latest !== undefined &&
        latest.snapshot.meta.commanderHold !== true &&
        (latest.snapshot.meta.simSeconds ?? 0) > frozenSimSeconds
      );
    });
    expect(released).toBe(true);
    const snapshotsAfterRelease = snapshotMessages(posted);
    const releasedSnapshot = snapshotsAfterRelease[snapshotsAfterRelease.length - 1]!;
    expect(releasedSnapshot.snapshot.meta.state).toBe("playing");
    driver.stop();
    sendDispose();
  });
});
