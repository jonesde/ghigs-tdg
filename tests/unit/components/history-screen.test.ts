import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import HistoryScreen from "@/components/HistoryScreen.vue";
import { MAP_THEME_LOADERS } from "@/render/themes/index.js";
import { customProgressiveMapIndex, customRandomMapIndex } from "@/sim/GameRunState.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { useUiStore } from "@/stores/ui.js";
import { mockDefaultTheme } from "../../helpers/mock-stores";

const breakdownSection = { base: 4, afterDiff: 5, afterRegion: 6, afterFirstTime: 6 };
const campaignEntry = {
  mapIndex: 0,
  themeId: "default",
  victory: false,
  wave: 12,
  gems: 40,
  bossesKilled: 1,
  bossesReachedBase: 0,
  gemBreakdown: {
    bossKills: breakdownSection,
    milestones: breakdownSection,
    waveCompletion: breakdownSection,
    firstClearBonus: 0,
  },
  date: 1000,
};
const randomMapParams = { width: 20, height: 20, level: 2, style: "open", regionId: 1, seed: 77 };

function mountHistory(runHistory: unknown[]) {
  usePersistStore().runHistory = runHistory;
  const blankPage = { template: "<div />" };
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/", component: blankPage },
      { path: "/game", component: blankPage },
    ],
  });
  return { router, wrapper: mount(HistoryScreen, { global: { plugins: [router] } }) };
}

describe("HistoryScreen", () => {
  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
    const themeStore = useMapThemeStore();
    themeStore.defaultTheme = mockDefaultTheme;
    themeStore.activeTheme = mockDefaultTheme;
  });

  it("lists the newest run first", () => {
    const { wrapper } = mountHistory([campaignEntry, { ...campaignEntry, victory: true, date: 2000 }]);
    const cards = wrapper.findAll(".history-card");
    expect(cards.map((card) => card.classes("victory"))).toEqual([true, false]);
  });

  it("shows the readable runs when the save holds a damaged entry", () => {
    const { wrapper } = mountHistory([null, "damaged", campaignEntry]);
    expect(wrapper.findAll(".history-card")).toHaveLength(1);
  });

  it("keeps a run whose gem breakdown is damaged", () => {
    const { wrapper } = mountHistory([
      { ...campaignEntry, gemBreakdown: { bossKills: null, milestones: breakdownSection } },
    ]);
    expect(wrapper.findAll(".history-card")).toHaveLength(1);
    expect(wrapper.text()).toContain("Milestones");
    expect(wrapper.text()).not.toContain("Boss Kills");
  });

  it("offers no replay for a custom board whose parameters were not saved", () => {
    const { wrapper } = mountHistory([
      { ...campaignEntry, mapIndex: customRandomMapIndex },
      { ...campaignEntry, mapIndex: customProgressiveMapIndex },
    ]);
    expect(wrapper.findAll(".history-card")).toHaveLength(2);
    expect(wrapper.findAll(".play-btn")).toHaveLength(0);
  });

  it("lists a run on a map its world does not have, without a replay", () => {
    const { wrapper } = mountHistory([campaignEntry, { ...campaignEntry, mapIndex: 999 }]);
    const cards = wrapper.findAll(".history-card");
    expect(cards).toHaveLength(2);
    expect(cards[0]!.text()).toContain("Unknown Map 1000");
    expect(cards[0]!.find(".play-btn").exists()).toBe(false);
    expect(cards[1]!.find(".play-btn").exists()).toBe(true);
  });

  it("starts no replay when the run's world cannot be loaded", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const load = vi.spyOn(MAP_THEME_LOADERS["the-aftermath"]!, "load").mockRejectedValue(new Error("offline"));
    const { wrapper, router } = mountHistory([{ ...campaignEntry, themeId: "the-aftermath" }]);
    await wrapper.get(".play-btn").trigger("click");
    await vi.waitUntil(() => useUiStore().notification, { timeout: 4000 });
    expect(load).toHaveBeenCalledOnce();
    expect(router.currentRoute.value.path).toBe("/");
    expect(useGameStore().map).toBeNull();
    expect(usePersistStore().lastSelectedThemeId).toBe("default");
    vi.restoreAllMocks();
  });

  it("replays a custom generated map from its saved parameters", async () => {
    const { wrapper, router } = mountHistory([{ ...campaignEntry, mapIndex: customRandomMapIndex, randomMapParams }]);
    await wrapper.get(".play-btn").trigger("click");
    await vi.waitUntil(() => router.currentRoute.value.path === "/game", { timeout: 4000 });
    const gameStore = useGameStore();
    expect(gameStore.mapIndex).toBe(customRandomMapIndex);
    expect(gameStore.map?.seed).toBe(randomMapParams.seed);
    expect(gameStore.randomMapParams).toEqual(randomMapParams);
  });
});
