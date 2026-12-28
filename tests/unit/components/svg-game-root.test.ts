import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import { createMemoryHistory, createRouter, type Router } from "vue-router";
import SvgGameRoot from "@/components/SvgGameRoot.vue";
import { PixiWorldRenderer } from "@/render/pixi/PixiWorldRenderer.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { customRandomMapIndex } from "@/sim/GameRunState.js";
import { progressiveConfigFromMap } from "@/sim/grid/ProgressiveMap.js";
import { ParticleSystem } from "@/sim/ParticleSystem.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import type { SimulationSnapshot } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { getLatestSnapshot } from "@/sim/SnapshotStore.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { type PersistStore, usePersistStore } from "@/stores/persist.js";
import { loadRunCheckpoint, storeRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { useUiStore } from "@/stores/ui.js";
import { createTestEngine } from "../../helpers/engine-snapshot.js";
import {
  createTestPersistState,
  createTestThemeBundle,
  MockHostBindings,
  mockDefaultTheme,
} from "../../helpers/mock-stores.js";
import { campaignCheckpoint } from "../../helpers/run-checkpoints.js";

interface StubWorker {
  posted: { type: string; frameId?: number }[];
  target: EventTarget;
}

const workers = vi.hoisted(() => [] as StubWorker[]);

vi.mock("@/sim/WorkerEntry.ts?worker", () => ({
  default: class {
    posted: { type: string }[] = [];
    target = new EventTarget();
    constructor() {
      workers.push(this);
    }
    // A real worker gets a structured clone, which throws on a store's proxy.
    postMessage(message: { type: string }): void {
      this.posted.push(structuredClone(message));
    }
    addEventListener(type: string, listener: EventListener): void {
      this.target.addEventListener(type, listener);
    }
    removeEventListener(type: string, listener: EventListener): void {
      this.target.removeEventListener(type, listener);
    }
    terminate(): void {}
  },
}));

const progressiveMapIndex = 36;

describe("SvgGameRoot", () => {
  let engine: GameEngine;
  let gameStore: ReturnType<typeof useGameStore>;
  let router: Router;

  async function mountRun(
    prepareSave: (persistStore: PersistStore) => void = () => {},
    mapIndex = 0,
    checkpoint: RunCheckpoint | null = null,
  ) {
    const pinia = createPinia();
    setActivePinia(pinia);
    prepareSave(usePersistStore());
    gameStore = useGameStore();
    const themeStore = useMapThemeStore();
    themeStore.defaultTheme = mockDefaultTheme;
    themeStore.activeTheme = mockDefaultTheme;
    // The stub worker runs no simulation, so any board does for a custom map.
    engine = createTestEngine(Math.max(0, mapIndex));
    gameStore.initMap(mapIndex, engine.runState.map!, null);
    gameStore.pendingCheckpoint = checkpoint;
    router = createRouter({
      history: createMemoryHistory(),
      routes: ["/", "/game"].map((path) => ({ path, component: { template: "<div />" } })),
    });
    await router.push("/game");
    const wrapper = mount(SvgGameRoot, { global: { plugins: [pinia, router] } });
    await vi.waitUntil(() => workers.length > 0, { timeout: 4000 });
    await settle();
    return wrapper;
  }

  // Lets the async part of onMounted, watches, and any late dynamic import finish.
  async function settle(): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, 20));
    await nextTick();
  }

  const currentWorker = (): StubWorker => workers[workers.length - 1]!;

  function deliver(snapshot: SimulationSnapshot): void {
    currentWorker().target.dispatchEvent(new MessageEvent("message", { data: { type: "snapshot", snapshot } }));
  }

  const ackedFrames = () =>
    currentWorker()
      .posted.filter((message) => message.type === "snapshotAck")
      .map((message) => message.frameId);

  beforeEach(() => {
    workers.length = 0;
    sessionStorage.setItem("ghigs.renderer", "svg");
  });

  afterEach(() => {
    sessionStorage.clear();
    vi.restoreAllMocks();
  });

  it("keeps drawing and acking after a frame throws, logs the error once, and stops on unmount", async () => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    const wrapper = await mountRun();
    const broken = { ...buildSnapshot(engine, 0), spawnStates: null as never };
    deliver(broken);
    globalThis.flushRaf();
    globalThis.flushRaf();
    expect(ackedFrames()).toEqual([broken.frameId, broken.frameId]);
    expect(logged).toHaveBeenCalledTimes(1);

    const next = buildSnapshot(engine, 0);
    deliver(next);
    globalThis.flushRaf();
    expect(ackedFrames()).toEqual([broken.frameId, broken.frameId, next.frameId]);

    wrapper.unmount();
    globalThis.flushRaf();
    globalThis.flushRaf();
    expect(ackedFrames()).toHaveLength(3);
  });

  it("starts a custom generated map from its parameters", async () => {
    const params = { width: 20, height: 20, level: 2, style: "open", regionId: 1, seed: 77 };
    const wrapper = await mountRun(() => {
      useGameStore().randomMapParams = params;
    }, customRandomMapIndex);
    expect(currentWorker().posted[0]).toMatchObject({
      type: "init",
      mapIndex: customRandomMapIndex,
      randomMapParams: params,
    });
    wrapper.unmount();
  });

  it("gives every run its own seed", async () => {
    const seeds = new Set<unknown>();
    for (let run = 0; run < 3; run++) {
      const wrapper = await mountRun();
      const { runSeed } = currentWorker().posted[0] as { runSeed?: number };
      expect(Number.isInteger(runSeed)).toBe(true);
      seeds.add(runSeed);
      wrapper.unmount();
    }
    expect(seeds.size).toBe(3);
  });

  it("resumes a custom generated run from its checkpoint", async () => {
    const randomMapParams = { width: 20, height: 20, level: 2, style: "open", regionId: 1, seed: 77 };
    const checkpoint = { ...campaignCheckpoint(), mapIndex: customRandomMapIndex, randomMapParams } as RunCheckpoint;
    const wrapper = await mountRun(
      () => {
        useGameStore().randomMapParams = checkpoint.randomMapParams;
      },
      customRandomMapIndex,
      checkpoint,
    );
    expect(currentWorker().posted[0]).toMatchObject({ type: "init", checkpoint, randomMapParams });
    wrapper.unmount();
  });

  it("has nothing to resume once the worker reports that the saved run could not be restored", async () => {
    const checkpoint = campaignCheckpoint();
    storeRunCheckpoint(checkpoint);
    const wrapper = await mountRun(() => {}, checkpoint.mapIndex, checkpoint);
    expect(gameStore.resumeWave).toBe(checkpoint.wave + 1);
    const dropped = { type: "checkpoint", checkpoint: null };
    currentWorker().target.dispatchEvent(new MessageEvent("message", { data: dropped }));
    expect(gameStore.resumeWave).toBeNull();
    expect(loadRunCheckpoint()).toBeNull();
    wrapper.unmount();
  });

  it("closes the overlays of the run on unmount, without a command", async () => {
    const wrapper = await mountRun();
    const uiStore = useUiStore();
    uiStore.openPauseMenu();
    uiStore.openSkillTreeFromGame();
    const warned = vi.spyOn(console, "warn").mockImplementation(() => {});
    wrapper.unmount();
    expect(uiStore.showSkillTree).toBe(false);
    expect(uiStore.anyPauseOverlayOpen).toBe(false);
    expect(warned).not.toHaveBeenCalled();
  });

  it("stops an active commander while its release orders still have a simulation to go to", async () => {
    const wrapper = await mountRun();
    engine.enemyManager!.spawn("minion", 1, 0, 1);
    deliver(buildSnapshot(engine, 0));
    const uiStore = useUiStore();
    // Only the selection: the commander's own worker plays no part in the release.
    uiStore.enemyCommander = "stubby";
    const runWorker = currentWorker();
    const sentBefore = runWorker.posted.length;
    const warned = vi.spyOn(console, "warn").mockImplementation(() => {});
    wrapper.unmount();
    expect(warned).not.toHaveBeenCalled();
    expect(uiStore.enemyCommander).toBe("none");
    const sent = runWorker.posted.slice(sentBefore) as { type: string; command?: { type: string } }[];
    expect(sent.flatMap((message) => (message.command ? [message.command.type] : []))).toEqual([
      "llm:routeGroup",
      "llm:setTargeting",
      "llm:setSpawnOrder",
    ]);

    const nextRun = await mountRun();
    expect(currentWorker()).not.toBe(runWorker);
    expect(currentWorker().posted.filter((message) => message.type === "command")).toEqual([]);
    nextRun.unmount();
  });

  it("draws with the SVG managers when the WebGL world cannot be set up", async () => {
    sessionStorage.clear();
    vi.spyOn(console, "error").mockImplementation(() => {});
    const init = vi.spyOn(PixiWorldRenderer.prototype, "init").mockRejectedValue(new Error("texture failed"));
    const wrapper = await mountRun();
    expect(init).toHaveBeenCalledOnce();
    const snapshot = buildSnapshot(engine, 0);
    deliver(snapshot);
    globalThis.flushRaf();
    expect(ackedFrames()).toEqual([snapshot.frameId]);
    wrapper.unmount();
  });

  describe("a simulation that does not start", () => {
    const failures: Record<string, () => Event> = {
      "the init failed": () => new MessageEvent("message", { data: { type: "initFailed", message: "no memory" } }),
      "the worker script did not load": () => new Event("error"),
    };

    it.each(Object.entries(failures))("offers the main menu when %s", async (_label, failure) => {
      vi.spyOn(console, "error").mockImplementation(() => {});
      const wrapper = await mountRun();
      currentWorker().target.dispatchEvent(failure());
      const uiStore = useUiStore();
      expect(uiStore.confirmDialog?.confirmLabel).toBe("Main Menu");
      expect(uiStore.confirmDialog?.message).toContain("saved run is kept");
      // The app's router reads this when it stops the worker.
      const leftWith: (string | null)[] = [];
      router.beforeEach(() => void leftWith.push(gameStore.leavingRun));
      uiStore.executeConfirm();
      await vi.waitUntil(() => router.currentRoute.value.path === "/", { timeout: 4000 });
      expect(leftWith).toEqual(["keep"]);
      expect(gameStore.isInGame).toBe(false);
      wrapper.unmount();
    });

    it("does not treat an error of a running worker as a failed start", async () => {
      const wrapper = await mountRun();
      currentWorker().target.dispatchEvent(new MessageEvent("message", { data: { type: "workerReady" } }));
      currentWorker().target.dispatchEvent(new Event("error"));
      expect(useUiStore().confirmDialog).toBeNull();
      wrapper.unmount();
    });
  });

  it("ages effects by the simulated time between drawn snapshots, not by one worker tick", async () => {
    const wrapper = await mountRun();
    const aged = vi.spyOn(ParticleSystem.prototype, "update");
    const first = buildSnapshot(engine, 1 / 60);
    const deliverAt = (simSeconds: number, frameId: number) => {
      deliver({ ...first, frameId, meta: { ...first.meta, simSeconds } });
      globalThis.flushRaf();
    };
    deliverAt(10, first.frameId);
    aged.mockClear();
    deliverAt(10 + 3 / 60, first.frameId + 1);
    expect(aged).toHaveBeenCalledTimes(1);
    expect(aged.mock.calls[0]![0]).toBeCloseTo(3 / 60, 6);
    wrapper.unmount();
  });

  it("clears the snapshot mirror for the next run on unmount, and keeps it clear", async () => {
    const wrapper = await mountRun();
    const snapshot = buildSnapshot(engine, 0);
    deliver(snapshot);
    expect(getLatestSnapshot()).toBe(snapshot);

    wrapper.unmount();
    expect(getLatestSnapshot()).toBeNull();
    deliver(buildSnapshot(engine, 0));
    expect(getLatestSnapshot()).toBeNull();
  });

  it("keeps commander configs, with their keys, out of the simulation worker", async () => {
    const wrapper = await mountRun((persistStore) => {
      persistStore.llmCommanders = [{ id: "one", token: "not-a-real-key" } as never];
      persistStore.gems = 12;
    });
    const init = currentWorker().posted.find((message) => message.type === "init") as { persistState?: object };
    expect(init.persistState).toMatchObject({ gems: 12, unlocked: expect.any(Object) });
    expect(JSON.stringify(init)).not.toContain("not-a-real-key");

    const slice = { gems: 20, themeProgress: {}, runHistory: [], bankedRewards: null };
    const flush = { type: "schedulePersistSave", state: slice };
    currentWorker().target.dispatchEvent(new MessageEvent("message", { data: flush }));
    expect(usePersistStore().gems).toBe(20);
    expect(usePersistStore().llmCommanders).toHaveLength(1);
    wrapper.unmount();
  });

  it("stops watching the viewport on unmount", async () => {
    const wrapper = await mountRun();
    wrapper.unmount();
    const readWidth = vi.fn(() => 640);
    gameStore.viewport = {
      get width() {
        return readWidth();
      },
      height: 480,
    };
    await settle();
    expect(readWidth).not.toHaveBeenCalled();
  });

  it("keeps a pause menu opened while the worker loads, and leaves the engine's pause alone", async () => {
    const wrapper = await mountRun();
    const uiStore = useUiStore();
    uiStore.openPauseMenu();
    // The engine load is the last thing that touched the UI state before this fix.
    const loadEvents = new MockHostBindings();
    const loading = new GameEngine(createTestPersistState(), createTestThemeBundle(), loadEvents, 0);
    loading.loadMap(0);
    for (const event of loadEvents.uiEvents) {
      currentWorker().target.dispatchEvent(new MessageEvent("message", { data: { type: "notifyUi", event } }));
    }
    deliver(buildSnapshot(loading, 0));
    globalThis.flushRaf();
    expect(uiStore.showPauseMenu).toBe(true);
    uiStore.closePauseMenu();
    expect(currentWorker().posted.filter((message) => message.type === "command")).toEqual([]);
    expect(gameStore.state).toBe(loading.runState.state);
    wrapper.unmount();
  });

  it("leaves the grid a layout change installed in place", async () => {
    const wrapper = await mountRun(undefined, progressiveMapIndex);
    expect(progressiveConfigFromMap(gameStore.map)).not.toBeNull();
    const base = gameStore.grid!.getBase();
    const tower = { tileX: base.x, tileY: base.y - 2 };
    gameStore.applyProgressiveLayout(1, [], [tower]);
    expect(gameStore.grid!.canBuild(tower.tileX, tower.tileY)).toBe(false);
    const installed = gameStore.grid;
    await settle();
    expect(gameStore.grid).toBe(installed);
    wrapper.unmount();
  });
});
