// @ts-nocheck
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import GameShop from "@/components/GameShop.vue";
import { TowerIds } from "@/content/towerIds.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { useUiStore } from "@/stores/ui.js";
import { mockDefaultTheme } from "../../helpers/mock-stores";

interface MountResult {
  pinia: ReturnType<typeof createPinia>;
  gameStore: ReturnType<typeof useGameStore>;
  persistStore: ReturnType<typeof usePersistStore>;
  uiStore: ReturnType<typeof useUiStore>;
}

function mountGameShop(): MountResult {
  const pinia = createPinia();
  setActivePinia(pinia);
  const gameStore = useGameStore();
  const persistStore = usePersistStore();
  const uiStore = useUiStore();
  return { pinia, gameStore, persistStore, uiStore };
}

describe("GameShop", () => {
  beforeEach(() => {
    createPinia();
    setActivePinia(createPinia());
  });

  it("renders all 8 tower types", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const towers = wrapper.findAll(".shop-tower");
    expect(towers.length).toBe(8);
  });

  it("shows a picture of each tower the theme has art for, and the icon for the others", () => {
    const { pinia } = mountGameShop();
    const themeStore = useMapThemeStore();
    const { basic } = mockDefaultTheme.towers;
    const wall = { ...basic, name: "Wall", mount: '<svg viewBox="0 0 36 36"><path d="M0 0h36v36z"/></svg>' };
    const theme = {
      ...mockDefaultTheme,
      towers: { basic, sturdyWall: { ...wall, animation: null }, ice: { ...basic, icon: "*", animation: null } },
    };
    themeStore.defaultTheme = theme;
    themeStore.activeTheme = theme;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const buttonOf = (type) => wrapper.findAll(".shop-tower")[Object.values(TowerIds).indexOf(type)];

    expect(buttonOf("basic").find("svg.tower-portrait rect").exists()).toBe(true);
    expect(buttonOf("sturdyWall").find("svg.tower-portrait path").exists()).toBe(true);
    expect(buttonOf("basic").find(".tower-icon").exists()).toBe(false);
    expect(buttonOf("ice").find("svg").exists()).toBe(false);
    expect(buttonOf("ice").find(".tower-icon").text()).toBe("*");
  });

  it("displays tower cost for each type", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const costs = wrapper.findAll(".tower-cost");
    expect(costs.length).toBe(8);
    costs.forEach((cost) => {
      expect(cost.text()).toMatch(/\d+/);
    });
  });

  it("shows discounted cost when sellActive=discount", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    persistStore.generalAddons.sellActive = "discount";
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const costs = wrapper.findAll(".tower-cost");
    const firstCost = parseInt(costs[0].text().match(/\d+/)[0], 10);
    expect(firstCost).toBe(15);
  });

  it("highlights selected tower type", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 1000;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const firstTower = wrapper.findAll(".shop-tower")[0];
    await firstTower.trigger("click");
    expect(firstTower.classes("selected")).toBe(true);
  });

  it("selects tower type on click", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 1000;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const firstTower = wrapper.findAll(".shop-tower")[0];
    await firstTower.trigger("click");
    expect(gameStore.selectedTowerType).toBeTruthy();
  });

  it("disables towers player cannot afford", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 0;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    // Native :disabled rather than a cosmetic class, so the browser blocks the
    // click and assistive tech reports the state.
    const disabledTowers = wrapper.findAll<HTMLButtonElement>(".shop-tower[disabled]");
    expect(disabledTowers.length).toBe(8);
    expect(disabledTowers.every((tower) => tower.element.tagName === "BUTTON")).toBe(true);
  });

  it("enables every tower the player can afford", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 100000;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    expect(wrapper.findAll(".shop-tower[disabled]").length).toBe(0);
  });

  it("marks the selected build type with aria-pressed", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 100000;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const firstTower = wrapper.findAll(".shop-tower")[0];
    expect(firstTower?.attributes("aria-pressed")).toBe("false");

    await firstTower?.trigger("click");
    await wrapper.vm.$nextTick();
    const selected = wrapper.findAll(".shop-tower").filter((tower) => tower.attributes("aria-pressed") === "true");
    expect(selected.length).toBe(1);
  });

  it("does not select unaffordable tower on click", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 0;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const firstTower = wrapper.findAll(".shop-tower")[0];
    await firstTower.trigger("click");
    expect(gameStore.selectedTowerType).toBeNull();
  });

  it("snaps the build hover to the selected tower tile", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 1000;
    gameStore.selectedTower = { tileX: 4, tileY: 7 };
    gameStore.hoverTile = { tileX: 1, tileY: 1 };
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    await wrapper.findAll(".shop-tower")[0].trigger("click");
    expect(gameStore.selectedTowerType).toBeTruthy();
    expect(gameStore.hoverTile).toEqual({ tileX: 4, tileY: 7 });
    expect(gameStore.buildHoverHeld).toBe(true);
    expect(gameStore.selectedTower).toEqual({ tileX: 4, tileY: 7 });
  });

  it("deselects when clicking already-selected affordable tower", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore } = mountGameShop();
    gameStore.gold = 1000;
    const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
    const firstTower = wrapper.findAll(".shop-tower")[0];
    await firstTower.trigger("click");
    expect(gameStore.selectedTowerType).toBeTruthy();
    await firstTower.trigger("click");
    expect(gameStore.selectedTowerType).toBeNull();
  });

  it("centers again when a window that was narrower than the bar grows", async () => {
    vi.useFakeTimers();
    const fullWidth = 1268;
    const originalWidth = window.innerWidth;
    // jsdom has no layout; the CSS caps the bar at the window width.
    vi.spyOn(HTMLElement.prototype, "offsetWidth", "get").mockImplementation(() =>
      Math.min(fullWidth, window.innerWidth),
    );
    vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockReturnValue(86);
    const resizeTo = (width: number) => {
      window.innerWidth = width;
      window.dispatchEvent(new Event("resize"));
    };
    try {
      window.innerWidth = 800;
      const { pinia, gameStore } = mountGameShop();
      const wrapper = mount(GameShop, { global: { plugins: [pinia] } });
      vi.advanceTimersByTime(20);
      expect(gameStore.gameShopPos.x).toBe(0);
      resizeTo(1600);
      expect(gameStore.gameShopPos.x).toBe((1600 - fullWidth) / 2);
      wrapper.unmount();
    } finally {
      window.innerWidth = originalWidth;
      vi.restoreAllMocks();
      vi.useRealTimers();
    }
  });
});
