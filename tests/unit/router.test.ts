import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { endRun, saveAndQuit } from "@/composables/leaveRun.js";
import router from "@/router/index.js";
import { GameState } from "@/sim/GameRunState.js";
import type { GeneratedMap } from "@/sim/grid/Map.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { storeRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { mockDefaultTheme } from "../helpers/mock-stores.js";
import { campaignCheckpoint } from "../helpers/run-checkpoints.js";

vi.mock("@/components/MainMenu.vue", () => ({ default: {} }));
vi.mock("@/components/MapSelect.vue", () => ({ default: {} }));
vi.mock("@/components/SkillTree.vue", () => ({ default: {} }));
vi.mock("@/components/GameScreen.vue", () => ({ default: {} }));
vi.mock("@/components/EndScreen.vue", () => ({ default: {} }));

// Answers dispose as the sim worker does, so leaving /game does not wait for the timeout.
function makeMockWorker() {
  const target = new EventTarget();
  return {
    addEventListener: target.addEventListener.bind(target),
    removeEventListener: target.removeEventListener.bind(target),
    postMessage: vi.fn(() => {
      target.dispatchEvent(new MessageEvent("message", { data: { type: "disposed" } }));
    }),
    terminate: vi.fn(),
  } as unknown as Worker;
}

describe("Router — navigation guards", () => {
  let gameStore: ReturnType<typeof useGameStore>;
  let persistStore: ReturnType<typeof usePersistStore>;

  beforeEach(async () => {
    localStorage.clear();
    setActivePinia(createPinia());
    gameStore = useGameStore();
    persistStore = usePersistStore();
    useMapThemeStore().activeTheme = mockDefaultTheme;
    await router.push("/");
  });

  describe("blocking direct /game access", () => {
    it("redirects to /map-select when no map is loaded", async () => {
      gameStore.map = null;
      gameStore.mapIndex = -1;
      await router.push("/game");
      expect(router.currentRoute.value.path).toBe("/map-select");
    });

    it("goes to the menu that offers Continue when a run is saved", async () => {
      storeRunCheckpoint(campaignCheckpoint());
      await router.push("/map-select");
      await router.push("/game");
      expect(router.currentRoute.value.path).toBe("/");
    });

    it("redirects to /map-select while no theme is loaded", async () => {
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      useMapThemeStore().activeTheme = null;
      await router.push("/game");
      expect(router.currentRoute.value.path).toBe("/map-select");
    });

    it("allows /game when a map is loaded", async () => {
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      await router.push("/game");
      expect(router.currentRoute.value.path).toBe("/game");
    });

    it("allows /game for random maps (mapIndex=-1 but map is set)", async () => {
      gameStore.map = { name: "Random Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = -1;
      await router.push("/game");
      expect(router.currentRoute.value.path).toBe("/game");
    });
  });

  describe("leaving /game", () => {
    it("posts dispose and terminates worker when leaving game route", async () => {
      const worker = makeMockWorker();
      gameStore.worker = worker;
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      await router.push("/game");
      await router.push("/map-select");
      expect(worker.postMessage).toHaveBeenCalledWith({ type: "dispose" });
      expect(worker.terminate).toHaveBeenCalled();
      expect(gameStore.worker).toBeNull();
    });

    it("tells the worker to keep the run only for Save and Quit, and forgets the run's map", async () => {
      const worker = makeMockWorker();
      gameStore.worker = worker;
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      await router.push("/game");
      await saveAndQuit(router);
      expect(worker.postMessage).toHaveBeenCalledExactlyOnceWith({ type: "dispose", keepRun: true });
      expect(router.currentRoute.value.path).toBe("/");
      expect(gameStore.leavingRun).toBeNull();
      // Forward in the browser would otherwise start a new run on it.
      await router.push("/game");
      expect(router.currentRoute.value.path).toBe("/map-select");
    });

    describe("while browser Back is pressed", () => {
      const exits = {
        "Save and Quit": { leave: saveAndQuit, path: "/" },
        "End Run": { leave: endRun, path: "/game-over" },
      };

      // The game screen keeps an extra history entry, so Back stays on the same address.
      async function enterGame(worker: Worker): Promise<void> {
        gameStore.worker = worker;
        gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
        gameStore.mapIndex = 0;
        gameStore.state = GameState.PAUSED;
        await router.push("/game");
        history.pushState(history.state, "", location.href);
      }

      async function pressBack(): Promise<void> {
        const arrived = new Promise((resolve) => window.addEventListener("popstate", resolve, { once: true }));
        history.back();
        await arrived;
      }

      it.each(
        Object.entries(exits).flatMap(([label, exit]) =>
          (["with the click", "while the worker stops"] as const).map((moment) => ({ label, exit, moment })),
        ),
      )("$label still leaves when it comes $moment", async ({ exit, moment }) => {
        const worker = makeMockWorker();
        const answerDispose = vi.mocked(worker.postMessage).getMockImplementation() as () => void;
        vi.mocked(worker.postMessage).mockImplementation(() => {});
        const disposed = () => vi.waitUntil(() => vi.mocked(worker.postMessage).mock.calls.length > 0);
        await enterGame(worker);
        const left = exit.leave(router);
        if (moment === "while the worker stops") await disposed();
        await pressBack();
        await disposed();
        answerDispose();
        await left;
        expect(gameStore.worker).toBeNull();
        expect(gameStore.leavingRun).toBeNull();
        expect(router.currentRoute.value.path).toBe(exit.path);
      });
    });

    it("shows the end screen when the run ended just before Save and Quit", async () => {
      const worker = makeMockWorker();
      const answerDispose = vi.mocked(worker.postMessage).getMockImplementation() as () => void;
      vi.mocked(worker.postMessage).mockImplementation(() => {
        gameStore.state = GameState.GAME_OVER;
        answerDispose();
      });
      gameStore.worker = worker;
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      await router.push("/game");
      await saveAndQuit(router);
      expect(router.currentRoute.value.path).toBe("/game-over");
    });

    it("calls persistStore.save() when leaving game route", async () => {
      const saveMock = vi.spyOn(persistStore, "save");
      const worker = makeMockWorker();
      gameStore.worker = worker;
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      await router.push("/game");
      await router.push("/map-select");
      expect(saveMock).toHaveBeenCalled();
    });

    it("does not dispose or save when navigating game->game", async () => {
      const worker = makeMockWorker();
      const saveMock = vi.spyOn(persistStore, "save");
      gameStore.worker = worker;
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      await router.push("/game");
      await router.push("/game");
      expect(worker.postMessage).not.toHaveBeenCalled();
      expect(worker.terminate).not.toHaveBeenCalled();
      expect(saveMock).not.toHaveBeenCalled();
    });
  });

  describe("auto-redirect on GAME_OVER", () => {
    it("redirects to /game-over from any non-end-screen route", async () => {
      gameStore.state = GameState.GAME_OVER;
      await router.push("/map-select");
      expect(router.currentRoute.value.path).toBe("/game-over");
    });

    it("redirects to /game-over even when navigating from /game", async () => {
      // Start in PLAYING so we can navigate to /game first
      gameStore.state = GameState.PLAYING;
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      const worker = makeMockWorker();
      gameStore.worker = worker;
      await router.push("/game");
      // Now set terminal state and navigate away
      gameStore.state = GameState.GAME_OVER;
      await router.push("/map-select");
      expect(worker.postMessage).toHaveBeenCalledWith({ type: "dispose" });
      expect(router.currentRoute.value.path).toBe("/game-over");
    });

    it("does not redirect when already on /game-over", async () => {
      gameStore.state = GameState.GAME_OVER;
      await router.push("/game-over");
      expect(router.currentRoute.value.path).toBe("/game-over");
    });

    it("does not redirect when already on /victory", async () => {
      gameStore.state = GameState.GAME_OVER;
      await router.push("/victory");
      expect(router.currentRoute.value.path).toBe("/victory");
    });
  });

  describe("auto-redirect on VICTORY", () => {
    it("redirects to /victory from any non-end-screen route", async () => {
      gameStore.state = GameState.VICTORY;
      await router.push("/map-select");
      expect(router.currentRoute.value.path).toBe("/victory");
    });

    it("redirects to /victory even when navigating from /game", async () => {
      // Start in PLAYING so we can navigate to /game first
      gameStore.state = GameState.PLAYING;
      gameStore.map = { name: "Test Map", regionId: 0 } as unknown as GeneratedMap;
      gameStore.mapIndex = 0;
      const worker = makeMockWorker();
      gameStore.worker = worker;
      await router.push("/game");
      // Now set terminal state and navigate away
      gameStore.state = GameState.VICTORY;
      await router.push("/map-select");
      expect(worker.postMessage).toHaveBeenCalledWith({ type: "dispose" });
      expect(router.currentRoute.value.path).toBe("/victory");
    });

    it("does not redirect when already on /victory", async () => {
      gameStore.state = GameState.VICTORY;
      await router.push("/victory");
      expect(router.currentRoute.value.path).toBe("/victory");
    });
  });
});
