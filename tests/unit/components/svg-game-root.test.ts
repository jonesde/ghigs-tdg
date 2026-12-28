import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import { createMemoryHistory, createRouter, type Router } from "vue-router";
import SvgGameRoot from "@/components/SvgGameRoot.vue";
import { PixiWorldRenderer } from "@/render/pixi/PixiWorldRenderer.js";
import type { MapThemeData } from "@/render/themes/index.js";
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
import { firstTile } from "../../helpers/simFixtures.js";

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
  let runTheme: MapThemeData;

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
    themeStore.defaultTheme = runTheme;
    themeStore.activeTheme = runTheme;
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
    runTheme = mockDefaultTheme;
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

  describe("the board under the WebGL world", () => {
    // Every surface carries a prop, so any cell the hash picks is decorated.
    function decoratedTheme(): MapThemeData {
      const theme = structuredClone(mockDefaultTheme);
      for (const region of theme.regions) {
        region.ground.tone = "<svg><path d='M0 0h9'/></svg>";
        for (const surface of Object.values(region.ground.surfaces)) {
          surface.detail = "<svg><path d='M0 0v9'/></svg>";
          surface.decorations = ["<svg><circle r='4'/></svg>"];
        }
      }
      return theme;
    }

    // Everything the page paints with a pattern, gradient, clip, or symbol, by the id it names.
    function referencedIds(root: Element): Set<string> {
      const ids = new Set<string>();
      for (const element of root.querySelectorAll("*")) {
        for (const { name, value } of element.attributes) {
          for (const [, id] of value.matchAll(/url\(["']?#([^"')]+)["']?\)/g)) ids.add(id!);
          if (name === "href" && value.startsWith("#")) ids.add(value.slice(1));
        }
      }
      return ids;
    }

    const shownDecorations = (root: Element): Element[] =>
      [...root.querySelectorAll<SVGUseElement>(".decoration-layer use")].filter(
        (element) => element.style.display !== "none",
      );

    it("stacks terrain, vignette, board objects, world, and overlay, and moves them together", async () => {
      const wrapper = await mountRun();
      const layers = [...wrapper.element.children].map((element) => [...element.classList].pop());
      expect(layers.slice(0, 6)).toEqual([
        "ground-svg",
        "decoration-svg",
        "ground-vignette",
        "board-objects-svg",
        "world-host",
        "overlay-svg",
      ]);
      gameStore.setViewport(1200, 800);
      gameStore.zoomCamera(1.5, null, null);
      await nextTick();
      const boardViewBox = wrapper.get(".board-objects-svg").attributes("viewBox")!;
      expect(boardViewBox).toMatch(/^-?[\d.]+ -?[\d.]+ [\d.]+ [\d.]+$/);
      expect(wrapper.get(".overlay-svg").attributes("viewBox")).toBe(boardViewBox);

      // The terrain and its props are painted layers of the whole map that the camera moves by CSS.
      const map = gameStore.map!;
      const [originX, originY, viewWidth] = boardViewBox.split(" ").map(Number) as [number, number, number];
      const scale = 1200 / viewWidth;
      for (const name of [".ground-svg", ".decoration-svg"]) {
        const painted = wrapper.get<SVGSVGElement>(name);
        expect(painted.attributes("viewBox"), name).toBe(`0 0 ${map.width * 36} ${map.height * 36}`);
        const [left, top] = painted.element.style.transform.match(/-?[\d.]+(?:e-?\d+)?/g)!.map(Number);
        expect(left, name).toBeCloseTo(-originX * scale, 3);
        expect(top, name).toBeCloseTo(-originY * scale, 3);
      }

      const boardObjects = wrapper.get(".board-objects-svg");
      for (const layer of ["build-mark", "base", "spawn", "site"]) {
        expect(boardObjects.find(`.${layer}-layer`).exists(), layer).toBe(true);
      }
      // A view box moves the board objects, and every prop would be painted again on each frame.
      expect(boardObjects.find(".decoration-layer").exists()).toBe(false);
      expect(wrapper.find(".decoration-svg .decoration-layer").exists()).toBe(true);
      expect(boardObjects.findAll(".spawn-marker")).toHaveLength(gameStore.map!.spawns.length);
      expect(boardObjects.find("#base-structure").exists()).toBe(true);
      expect(wrapper.get(".ground-svg").element.querySelectorAll("use, #base-structure")).toHaveLength(0);
      wrapper.unmount();
    });

    it("paints the terrain again only after the zoom rests", async () => {
      const wrapper = await mountRun();
      gameStore.setViewport(1200, 800);
      await nextTick();
      const paintedWidth = () => wrapper.get<SVGSVGElement>(".ground-svg").element.style.width;
      const fitWidth = paintedWidth();
      gameStore.zoomCamera(1.2, null, null);
      await nextTick();
      expect(paintedWidth()).toBe(fitWidth);
      await vi.waitUntil(() => paintedWidth() !== fitWidth, { timeout: 4000 });
      expect(Number.parseFloat(paintedWidth())).toBeCloseTo(Number.parseFloat(fitWidth) * 1.2, 3);
      const zoomedWidth = paintedWidth();
      gameStore.panCamera(20, 20);
      await settle();
      expect(paintedWidth()).toBe(zoomedWidth);
      wrapper.unmount();
    });

    it("fills the play area around the board with the region's void color", async () => {
      const wrapper = await mountRun();
      const { void: voidColor } = mockDefaultTheme.regions[gameStore.map!.regionId]!.ground;
      const channels = [1, 3, 5].map((start) => Number.parseInt(voidColor.slice(start, start + 2), 16));
      expect((wrapper.element as HTMLElement).style.backgroundColor).toBe(`rgb(${channels.join(", ")})`);
      wrapper.unmount();
    });

    it("leaves the terrain alone when a tower or a site appears, and clears the props under them", async () => {
      runTheme = decoratedTheme();
      const wrapper = await mountRun();
      const terrain = wrapper.get(".terrain-layer").element;
      const firstPath = terrain.firstElementChild!;
      const terrainMarkup = terrain.innerHTML;
      const before = shownDecorations(wrapper.element);
      expect(before.length).toBeGreaterThan(4);
      // A prop stands a little off the middle of its cell, but its own middle never leaves the cell.
      const tileAt = (element: Element, start: string, size: string): number =>
        Math.floor((Number(element.getAttribute(start)) + Number(element.getAttribute(size)) / 2) / 36);
      const cellOf = (element: Element) => ({
        x: tileAt(element, "x", "width") - (gameStore.map!.originTileX ?? 0),
        y: tileAt(element, "y", "height") - (gameStore.map!.originTileY ?? 0),
      });
      const placed = { type: "gridTowerSync", placed: true, ...cellOf(before[0]!) };
      currentWorker().target.dispatchEvent(new MessageEvent("message", { data: placed }));
      await nextTick();
      expect(shownDecorations(wrapper.element)).toEqual(before.slice(1));

      const siteCell = cellOf(before[1]!);
      gameStore.grid!.setReservedTerrain([`${siteCell.x},${siteCell.y}`]);
      await nextTick();
      expect(shownDecorations(wrapper.element)).toEqual(before.slice(2));

      const sold = { ...placed, placed: false };
      currentWorker().target.dispatchEvent(new MessageEvent("message", { data: sold }));
      await nextTick();
      expect(shownDecorations(wrapper.element)).toContain(before[0]);

      expect(terrain.firstElementChild).toBe(firstPath);
      expect(terrain.innerHTML).toBe(terrainMarkup);
      wrapper.unmount();
    });

    it("defines every pattern, clip, gradient, and symbol the page draws with", async () => {
      runTheme = decoratedTheme();
      const wrapper = await mountRun();
      engine.enemyManager!.spawn("minion", 1, 0, 1);
      const grid = engine.grid!;
      const cell = firstTile(grid, (tileX, tileY) => grid.isTerrain(tileX, tileY) && grid.canBuild(tileX, tileY))!;
      engine.towerManager!.build("basic", cell.x, cell.y, engine.persistState, grid, 0);
      deliver(buildSnapshot(engine, 0));
      globalThis.flushRaf();
      gameStore.selectedTowerType = "basic";
      await nextTick();
      const root = wrapper.element as Element;
      const referenced = referencedIds(root);
      const missing = [...referenced].filter((id) => root.querySelector(`[id="${id}"]`) === null);
      expect(missing).toEqual([]);
      // Without these the list above could be empty for the wrong reason.
      const regionId = gameStore.map!.regionId;
      const expected = [
        `ground-r${regionId}-path`,
        `ground-r${regionId}-tone`,
        `ground-r${regionId}-path-decoration-0`,
        "ground-build-marks",
        "tower-basic-f0",
        "enemy-minion-f0",
      ];
      for (const id of expected) expect(referenced, id).toContain(id);
      wrapper.unmount();
    });

    it("marks buildable cells only while a tower type is selected", async () => {
      const wrapper = await mountRun();
      const markedCells = () => wrapper.get(".build-mark-layer path").attributes("d") ?? "";
      expect(markedCells()).toBe("");
      gameStore.selectedTowerType = "basic";
      await nextTick();
      expect(markedCells()).toMatch(/^M/);
      gameStore.selectedTowerType = null;
      await nextTick();
      expect(markedCells()).toBe("");
      wrapper.unmount();
    });

    it("puts tower and enemy symbols into the page only when the SVG managers draw the units", async () => {
      const unitSymbols = (root: Element) => root.querySelectorAll("symbol[id$='-f0']");
      const forced = await mountRun();
      expect(unitSymbols(forced.element).length).toBeGreaterThan(0);
      forced.unmount();

      sessionStorage.clear();
      vi.spyOn(console, "error").mockImplementation(() => {});
      let failInit: (error: Error) => void = () => {};
      vi.spyOn(PixiWorldRenderer.prototype, "init").mockReturnValue(
        new Promise((_resolve, reject) => {
          failInit = reject;
        }),
      );
      const failing = await mountRun();
      expect(unitSymbols(failing.element)).toHaveLength(0);
      expect(failing.find("symbol#spawn-open").exists()).toBe(true);
      failInit(new Error("no WebGL"));
      await settle();
      expect(unitSymbols(failing.element).length).toBeGreaterThan(0);
      failing.unmount();
    });

    it("keeps the art of the theme out of the simulation worker", async () => {
      const wrapper = await mountRun();
      const init = currentWorker().posted.find((message) => message.type === "init") as unknown as {
        themeBundle: { active: { id: string; towers: Record<string, { name: string }> } };
      };
      expect(init.themeBundle.active.id).toBe(mockDefaultTheme.id);
      expect(init.themeBundle.active.towers.basic!.name).toBe(mockDefaultTheme.towers.basic!.name);
      expect(JSON.stringify(init.themeBundle)).not.toContain("<svg");
      wrapper.unmount();
    });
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
