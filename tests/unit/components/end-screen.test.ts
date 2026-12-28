// @ts-nocheck
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { RouteRecordRaw } from "vue-router";
import { createMemoryHistory, createRouter } from "vue-router";
import EndScreen from "@/components/EndScreen.vue";
import { MAP_THEME_LOADERS } from "@/render/themes/index.js";
import { createFreshGemBreakdown, customProgressiveMapIndex, customRandomMapIndex } from "@/sim/GameRunState.js";
import { useGameStore } from "@/stores/game.js";
import { usePersistStore } from "@/stores/persist.js";
import { useUiStore } from "@/stores/ui.js";
import { waitForPath } from "../../helpers/navigation.js";

interface MountResult {
  pinia: ReturnType<typeof createPinia>;
  gameStore: ReturnType<typeof useGameStore>;
  persistStore: ReturnType<typeof usePersistStore>;
  uiStore: ReturnType<typeof useUiStore>;
  router: ReturnType<typeof createRouter>;
}

function createRouterWithRoutes(): ReturnType<typeof createRouter> {
  const routes: RouteRecordRaw[] = [
    { path: "/", name: "main-menu", component: { template: "<div>MainMenu</div>" } },
    { path: "/map-select", name: "map-select", component: { template: "<div>MapSelect</div>" } },
    { path: "/skill-tree", name: "skill-tree", component: { template: "<div>SkillTree</div>" } },
    { path: "/game", name: "game", component: { template: "<div>Game</div>" } },
    { path: "/game-over", name: "game-over", component: { template: "<div>GameOver</div>" } },
    { path: "/victory", name: "victory", component: { template: "<div>Victory</div>" } },
  ];
  return createRouter({ history: createMemoryHistory(), routes });
}

function mountEndScreen(props: Record<string, unknown> = {}): MountResult {
  const pinia = createPinia();
  setActivePinia(pinia);
  const gameStore = useGameStore();
  const persistStore = usePersistStore();
  const uiStore = useUiStore();
  gameStore.resetToMenu();
  const router = createRouterWithRoutes();
  return { pinia, gameStore, persistStore, uiStore, router, ...props };
}

describe("EndScreen", () => {
  beforeEach(() => {
    createPinia();
    setActivePinia(createPinia());
  });

  it("shows game over text when won=false", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("GAME OVER");
  });

  it("shows victory text when won=true", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    const wrapper = mount(EndScreen, { props: { won: true }, global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("VICTORY");
  });

  it("displays wave count reached", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    gameStore.endScreenData = { wave: 42, gems: 0, victory: false, gemBreakdown: createFreshGemBreakdown() };
    const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
    const labels = wrapper.findAll(".stat-item").map((item) => item.text());
    expect(labels).toContain("Wave Reached42");
  });

  it("displays gem breakdown", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    gameStore.endScreenData = {
      wave: 100,
      gems: 50,
      victory: true,
      gemBreakdown: {
        ...createFreshGemBreakdown(),
        waveCompletion: { base: 30, afterDiff: 30, afterRegion: 60, afterFirstTime: 60 },
        bossKills: { base: 10, afterDiff: 10, afterRegion: 20, afterFirstTime: 20 },
        milestones: { base: 5, afterDiff: 5, afterRegion: 10, afterFirstTime: 10 },
      },
    };
    const wrapper = mount(EndScreen, { props: { won: true }, global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("Wave Completion");
    expect(wrapper.text()).toContain("Boss Kills");
    expect(wrapper.text()).toContain("Milestones");
  });

  it("displays boss kill gems", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    gameStore.endScreenData = {
      wave: 100,
      gems: 50,
      victory: true,
      gemBreakdown: {
        ...createFreshGemBreakdown(),
        bossKills: { base: 20, afterDiff: 20, afterRegion: 40, afterFirstTime: 40 },
      },
    };
    const wrapper = mount(EndScreen, { props: { won: true }, global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("Boss Kills");
  });

  it("displays milestone gems", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    gameStore.endScreenData = {
      wave: 100,
      gems: 50,
      victory: true,
      gemBreakdown: {
        ...createFreshGemBreakdown(),
        milestones: { base: 10, afterDiff: 10, afterRegion: 20, afterFirstTime: 20 },
      },
    };
    const wrapper = mount(EndScreen, { props: { won: true }, global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("Milestones");
  });

  it("navigates to /skill-tree on continue", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    const wrapper = mount(EndScreen, { props: { won: true }, global: { plugins: [router, pinia] } });
    const upgradeBtn = wrapper.findAll("button").find((button) => button.text().includes("Upgrades"))!;
    await upgradeBtn.trigger("click");
    await waitForPath(router, "/skill-tree");
  });

  it("navigates to / on return to menu", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
    await router.push("/game-over");
    const menuBtn = wrapper.findAll("button").find((button) => button.text().includes("Main Menu"))!;
    await menuBtn.trigger("click");
    await waitForPath(router, "/");
  });

  it("replays a custom progressive run from the history entry params", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: uiStore unused
    const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
    persistStore.runHistory = [
      {
        mapIndex: customProgressiveMapIndex,
        victory: true,
        wave: 20,
        gems: 50,
        bossesKilled: 1,
        bossesReachedBase: 0,
        gemBreakdown: {},
        date: 0,
        progressiveMapParams: { regionId: 1, level: 4, entryCount: 2, seed: 31337 },
      },
    ];
    const wrapper = mount(EndScreen, { props: { won: true }, global: { plugins: [router, pinia] } });
    const replayButton = wrapper.findAll("button").find((button) => button.text() === "Play Again")!;
    await replayButton.trigger("click");
    await vi.waitUntil(() => gameStore.mapIndex === customProgressiveMapIndex, { timeout: 4000 });
    expect(gameStore.map.style).toBe("progressive");
    expect(gameStore.map.regionId).toBe(1);
    expect(gameStore.map.level).toBe(4);
    expect(gameStore.map.entryCount).toBe(2);
    expect(gameStore.map.seed).toBe(31337);
  });

  describe("play next", () => {
    function playNextButton(wrapper) {
      return wrapper.findAll("button").find((button) => button.text().startsWith("Play Next"));
    }

    it("offers the next campaign map when it is unlocked", async () => {
      const { pinia, gameStore, persistStore, router } = mountEndScreen();
      gameStore.mapIndex = 0;
      gameStore.map = { regionId: 0, level: 1 };
      persistStore.ensureThemeProgress(persistStore.lastSelectedThemeId).highestUnlockedMap = 1;

      const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
      expect(playNextButton(wrapper).text()).toBe("Play Next: Region 1 Map 2");

      await playNextButton(wrapper).trigger("click");
      await waitForPath(router, "/game");
      expect(gameStore.mapIndex).toBe(1);
      expect(gameStore.map.regionId).toBe(0);
      expect(gameStore.map.level).toBe(2);
      expect(gameStore.isInGame).toBe(true);
    });

    it("stays on the end screen when the selected world cannot be loaded", async () => {
      vi.spyOn(console, "error").mockImplementation(() => {});
      vi.spyOn(MAP_THEME_LOADERS["the-aftermath"], "load").mockRejectedValue(new Error("offline"));
      const { pinia, gameStore, persistStore, uiStore, router } = mountEndScreen();
      persistStore.lastSelectedThemeId = "the-aftermath";
      gameStore.mapIndex = 0;
      gameStore.map = { regionId: 0, level: 1 };
      persistStore.ensureThemeProgress("the-aftermath").highestUnlockedMap = 1;
      await router.push("/game-over");
      const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
      await playNextButton(wrapper).trigger("click");
      await vi.waitUntil(() => uiStore.notification, { timeout: 4000 });
      expect(router.currentRoute.value.path).toBe("/game-over");
      expect(gameStore.mapIndex).toBe(0);
      vi.restoreAllMocks();
    });

    it("hides the button while the next map is still locked", () => {
      const { pinia, gameStore, persistStore, router } = mountEndScreen();
      gameStore.mapIndex = 0;
      gameStore.map = { regionId: 0, level: 1 };
      persistStore.ensureThemeProgress(persistStore.lastSelectedThemeId).highestUnlockedMap = 0;

      const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
      expect(playNextButton(wrapper)).toBeUndefined();
    });

    it("hides the button on the last campaign map", () => {
      const { pinia, gameStore, persistStore, router } = mountEndScreen();
      gameStore.mapIndex = 35;
      gameStore.map = { regionId: 2, level: 12 };
      persistStore.ensureThemeProgress(persistStore.lastSelectedThemeId).highestUnlockedMap = 35;

      const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
      expect(playNextButton(wrapper)).toBeUndefined();
    });

    it.each([
      ["a custom generated map", customRandomMapIndex],
      ["a custom progressive map", customProgressiveMapIndex],
      ["a progressive catalog entry", 36],
    ])("hides the button on %s", (_label, mapIndex) => {
      const { pinia, gameStore, persistStore, router } = mountEndScreen();
      gameStore.mapIndex = mapIndex;
      gameStore.map = { regionId: 0, level: 1 };
      persistStore.ensureThemeProgress(persistStore.lastSelectedThemeId).highestUnlockedMap = 35;

      const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
      expect(playNextButton(wrapper)).toBeUndefined();
    });

    it("sits between Play Again and Select Map", () => {
      const { pinia, gameStore, persistStore, router } = mountEndScreen();
      gameStore.mapIndex = 0;
      gameStore.map = { regionId: 0, level: 1 };
      persistStore.ensureThemeProgress(persistStore.lastSelectedThemeId).highestUnlockedMap = 1;

      const wrapper = mount(EndScreen, { props: { won: false }, global: { plugins: [router, pinia] } });
      const labels = wrapper.findAll("button").map((button) => button.text());
      expect(labels.indexOf("Play Next: Region 1 Map 2")).toBe(labels.indexOf("Play Again") + 1);
      expect(labels.indexOf("Play Next: Region 1 Map 2") + 1).toBe(labels.indexOf("Select Map"));
    });
  });
});
