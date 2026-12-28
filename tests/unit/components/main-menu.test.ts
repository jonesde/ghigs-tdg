// @ts-nocheck
import { enableAutoUnmount, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { RouteRecordRaw } from "vue-router";
import { createMemoryHistory, createRouter } from "vue-router";
import { mockDefaultTheme } from "@/../tests/helpers/mock-stores.js";
import MainMenu from "@/components/MainMenu.vue";
import { getGameContent } from "@/content/gameContent.js";
import { PersistStateSchema } from "@/content/schemas/persist.js";
import { customProgressiveMapIndex, customRandomMapIndex } from "@/sim/GameRunState.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { useUiStore } from "@/stores/ui.js";
import { waitForPath } from "../../helpers/navigation.js";

const themeBgSvg = "<svg viewBox='0 0 1600 900'><rect width='1600' height='900' fill='themebgmarker'/></svg>";

interface MountResult {
  pinia: ReturnType<typeof createPinia>;
  gameStore: ReturnType<typeof useGameStore>;
  persistStore: ReturnType<typeof usePersistStore>;
  uiStore: ReturnType<typeof useUiStore>;
  themeStore: ReturnType<typeof useMapThemeStore>;
  router: ReturnType<typeof createRouter>;
}

function createRouterWithRoutes(): ReturnType<typeof createRouter> {
  const routes: RouteRecordRaw[] = [
    { path: "/", name: "main-menu", component: { template: "<div>MainMenu</div>" } },
    { path: "/map-select", name: "map-select", component: { template: "<div>MapSelect</div>" } },
    { path: "/skill-tree", name: "skill-tree", component: { template: "<div>SkillTree</div>" } },
    { path: "/game", name: "game", component: { template: "<div>Game</div>" } },
  ];
  return createRouter({ history: createMemoryHistory(), routes });
}

function mountMainMenu(): MountResult {
  const pinia = createPinia();
  setActivePinia(pinia);
  const gameStore = useGameStore();
  const persistStore = usePersistStore();
  const uiStore = useUiStore();
  const themeStore = useMapThemeStore();
  const themedMock = { ...mockDefaultTheme, menuBackground: themeBgSvg };
  const aftermathMock = { ...themedMock, id: "the-aftermath", label: "Aftermath" };
  const chrithmathMock = { ...themedMock, id: "chrithmath", label: "Chrithmath" };
  themeStore.defaultTheme = themedMock;
  themeStore.activeTheme = themedMock;
  // Preload every manifest theme so onMounted's ensureActiveTheme call resolves
  // from cache; a late async load would mutate loadedThemes and re-render stale
  // unmounted wrappers from prior tests, crashing their body teleports.
  themeStore.loadedThemes[themedMock.id] = themedMock;
  themeStore.loadedThemes["the-aftermath"] = aftermathMock;
  themeStore.loadedThemes.chrithmath = chrithmathMock;
  // The world card paints from menuBackgrounds, not loadedThemes, so that
  // prefill too — the same late-mutation hazard applies to the preview cache.
  themeStore.menuBackgrounds[themedMock.id] = themeBgSvg;
  themeStore.menuBackgrounds["the-aftermath"] = themeBgSvg;
  themeStore.menuBackgrounds.chrithmath = themeBgSvg;
  gameStore.resetToMenu();
  const router = createRouterWithRoutes();
  return { pinia, gameStore, persistStore, uiStore, themeStore, router };
}

async function flushNavigation() {
  await new Promise((resolve) => setTimeout(resolve, 100));
}

// The map dialogs teleport into body and listen for keys on window.
enableAutoUnmount(afterEach);

describe("MainMenu", () => {
  beforeEach(() => {
    createPinia();
    setActivePinia(createPinia());
    document.body.innerHTML = "";
  });

  it("renders the New Game panel with a primary Select Map button and custom map buttons", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.find(".section-label").exists()).toBe(false);
    expect(wrapper.text()).not.toMatch(/New Game|Worlds|Browse every region/);
    expect(wrapper.find(".play-primary").text()).toBe("Select Map");
    const customButtons = wrapper.findAll(".custom-row button");
    expect(customButtons.map((button) => button.text())).toEqual(["Progressive Run", "Generate Map"]);
  });

  it("renders skill tree button", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("Upgrades!");
  });

  it("renders the CC0 license notice and GitHub repo link in the footer", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const footer = wrapper.find(".home-footer");
    expect(footer.text()).toContain("CC0 1.0 Universal");
    const repoLink = footer.find('a[href="https://github.com/jonesde/ghigs-tdg"]');
    expect(repoLink.exists()).toBe(true);
    expect(repoLink.text()).toBe("Source on GitHub");
  });

  it("renders difficulty slider", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    expect(slider.exists()).toBe(true);
  });

  it("bounds the difficulty slider at the tick index the pack's ladder reaches", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    const economy = getGameContent().economy;
    const ladderBound = (economy.difficultyMultMax - economy.difficultyMultMin) / economy.difficultyMultTick;
    expect(slider.attributes("max")).toBe(String(ladderBound));
    expect(slider.attributes("min")).toBe("0");
  });

  it("displays current difficulty value", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    persistStore.setDifficultyTick(4);
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("×2.00");
  });

  it("updates difficulty on slider change", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    await slider.setValue(6);
    expect(persistStore.difficulty.multiplierTick).toBe(6);
  });

  it("puts the difficulty back when a swipe on the slider scrolls the page", async () => {
    const { pinia, persistStore, router } = mountMainMenu();
    persistStore.setDifficultyTick(3);
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    await slider.trigger("pointerdown");
    await slider.setValue("11");
    await slider.trigger("pointercancel");
    expect(persistStore.difficulty.multiplierTick).toBe(3);
    expect((slider.element as HTMLInputElement).value).toBe("3");
  });

  it("slider reflects store difficulty changes from outside", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    persistStore.setDifficultyTick(8);
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    expect(parseInt((slider.element as HTMLInputElement).value, 10)).toBe(8);
  });

  it("displays the gem count inside the upgrades button", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    persistStore.gems = 250;
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const upgradesButton = wrapper.find(".upgrades-btn");
    expect(upgradesButton.exists()).toBe(true);
    expect(upgradesButton.text()).toContain("Upgrades!");
    expect(upgradesButton.find(".gem-count").text()).toContain("250");
    expect(wrapper.find(".gems-display").exists()).toBe(false);
  });

  it("navigates to /map-select on Select Map click", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const selectMapBtn = wrapper.findAll("button").find((button) => button.text().includes("Select Map"))!;
    await selectMapBtn.trigger("click");
    await waitForPath(router, "/map-select");
  });

  it("navigates to /skill-tree on skill tree click when not in game", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const skillBtn = wrapper.findAll("button").find((button) => button.text().includes("Upgrades"))!;
    await skillBtn.trigger("click");
    await waitForPath(router, "/skill-tree");
  });

  it("renders a world card for every theme in the manifest", () => {
    const { pinia, themeStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const cards = wrapper.findAll(".world-card");
    expect(cards.length).toBe(themeStore.availableThemes.length);
    expect(cards.length).toBe(3);
  });

  it("paints every world card from the menu background preview cache", () => {
    const { pinia, themeStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const backgrounds = wrapper.findAll(".world-card-bg");
    expect(backgrounds.length).toBe(themeStore.availableThemes.length);
    for (const background of backgrounds) expect(background.html()).toContain("themebgmarker");
  });

  it("mounting the menu previews every world without loading its theme", async () => {
    const { pinia, themeStore, router } = mountMainMenu();
    themeStore.loadedThemes = {};
    themeStore.menuBackgrounds = {};
    mount(MainMenu, { global: { plugins: [router, pinia] } });
    await vi.waitUntil(() => themeStore.menuBackgrounds["the-aftermath"], { timeout: 4000 });
    // Card previews resolve from the sidecars alone — here the real shipped
    // Aftermath background — while the unselected world is never loaded in full.
    // That is what keeps the rail off the theme-size catalog.
    expect(Object.keys(themeStore.loadedThemes)).not.toContain("the-aftermath");
    expect(themeStore.menuBackgrounds["the-aftermath"]).toContain('id="a-menu-ground"');
  });

  it("highlights the currently selected world card", () => {
    const { pinia, persistStore, router } = mountMainMenu();
    persistStore.lastSelectedThemeId = "the-aftermath";
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const selected = wrapper.findAll(".world-card").find((card) => card.classes("selected"));
    expect(selected).toBeDefined();
    expect(selected!.find(".world-card-label").text()).toBe("Aftermath");
    expect(selected!.find(".world-play-btn").text()).toBe("▶ Play Region 1 · Map 1");
  });

  it("selecting a world card persists the theme id and loads it", async () => {
    const { pinia, persistStore, themeStore, router } = mountMainMenu();
    persistStore.lastSelectedThemeId = "the-aftermath";
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const card = wrapper.findAll(".world-card").find((c) => c.text().includes("Polymath"))!;
    await card.trigger("click");
    expect(persistStore.lastSelectedThemeId).toBe("default");
    expect(themeStore.activeThemeId).toBe("default");
  });

  it("selects a world with Enter on its card, but leaves Enter on the Play button to the button", async () => {
    const { pinia, persistStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const card = wrapper.findAll(".world-card").find((element) => element.text().includes("Aftermath"))!;
    const press = (element: Element, key: string) => {
      const event = new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true });
      element.dispatchEvent(event);
      return event.defaultPrevented;
    };
    for (const key of ["Enter", " "]) expect(press(card.find(".world-play-btn").element, key)).toBe(false);
    expect(persistStore.lastSelectedThemeId).toBe("default");
    expect(press(card.element, "Enter")).toBe(true);
    expect(persistStore.lastSelectedThemeId).toBe("the-aftermath");
  });

  it("renders the active theme menu background", () => {
    const { pinia, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const background = wrapper.find(".menu-background");
    expect(background.exists()).toBe(true);
    expect(background.html()).toContain("themebgmarker");
  });

  it("renders each world card's menu background as a preview", () => {
    const { pinia, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const card = wrapper.findAll(".world-card").find((c) => c.text().includes("Polymath"))!;
    const cardBackground = card.find(".world-card-bg");
    expect(cardBackground.exists()).toBe(true);
    expect(cardBackground.html()).toContain("themebgmarker");
  });

  it("activates that world and selects its farthest unlocked map for the region map", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: themeStore prepared by mount helper
    const { pinia, persistStore, themeStore, router } = mountMainMenu();
    persistStore.lastSelectedThemeId = "the-aftermath";
    persistStore.ensureThemeProgress("the-aftermath").highestUnlockedMap = 13;
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const card = wrapper.findAll(".world-card").find((c) => c.text().includes("Polymath"))!;
    const playButton = card.find(".world-play-btn");
    expect(playButton.text()).toBe("▶ Play Region 1 · Map 1");
    await playButton.trigger("click");
    await waitForPath(router, "/map-select");
    expect(persistStore.lastSelectedThemeId).toBe("default");
    expect(persistStore.lastSelectedMapIndex).toBe(0);
  });

  it("selects the active world's farthest map without switching worlds", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: themeStore prepared by mount helper
    const { pinia, persistStore, themeStore, router } = mountMainMenu();
    persistStore.ensureThemeProgress("default").highestUnlockedMap = 14;
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    const card = wrapper.findAll(".world-card").find((c) => c.text().includes("Polymath"))!;
    await card.find(".world-play-btn").trigger("click");
    await waitForPath(router, "/map-select");
    expect(persistStore.lastSelectedThemeId).toBe("default");
    expect(persistStore.lastSelectedMapIndex).toBe(14);
  });

  it("hides the custom map dialogs until a New Game section button opens them", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    expect(document.body.querySelector(".form-overlay")).toBeNull();
    const progressiveButton = wrapper.findAll("button").find((button) => button.text() === "Progressive Run");
    const generateButton = wrapper.findAll("button").find((button) => button.text() === "Generate Map");
    expect(progressiveButton).toBeTruthy();
    expect(generateButton).toBeTruthy();
  });

  it("opens the progressive map dialog from the Progressive Run button", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Progressive Run")!
      .trigger("click");
    await wrapper.vm.$nextTick();
    expect(document.body.querySelectorAll(".form-overlay").length).toBe(1);
    expect(document.body.textContent).toContain("Progressive Map");
    expect(document.body.querySelector("#progressive-seed")).toBeTruthy();
    expect(document.body.querySelector("#random-seed")).toBeNull();
  });

  it("opens the generated map dialog from the Generate Map button and keeps one dialog open at a time", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Progressive Run")!
      .trigger("click");
    await wrapper.vm.$nextTick();
    expect(document.body.querySelector("#progressive-seed")).toBeTruthy();
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Generate Map")!
      .trigger("click");
    await wrapper.vm.$nextTick();
    expect(document.body.querySelector("#random-seed")).toBeTruthy();
    expect(document.body.querySelector("#progressive-seed")).toBeNull();
    expect(document.body.querySelectorAll(".form-overlay").length).toBe(1);
  });

  it("closes the open dialog from the close button and on Escape", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Generate Map")!
      .trigger("click");
    await wrapper.vm.$nextTick();
    expect(document.body.querySelector(".form-overlay")).not.toBeNull();
    (document.body.querySelector("button.form-close") as HTMLButtonElement).click();
    await wrapper.vm.$nextTick();
    expect(document.body.querySelector(".form-overlay")).toBeNull();
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Progressive Run")!
      .trigger("click");
    await wrapper.vm.$nextTick();
    expect(document.body.querySelector(".form-overlay")).not.toBeNull();
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    await wrapper.vm.$nextTick();
    expect(document.body.querySelector(".form-overlay")).toBeNull();
  });

  it("starts a custom generated map from the menu with a pinned seed", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: uiStore unused
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Generate Map")!
      .trigger("click");
    await wrapper.vm.$nextTick();
    const seedInput = document.body.querySelector("#random-seed") as HTMLInputElement;
    seedInput.value = "777";
    seedInput.dispatchEvent(new Event("input", { bubbles: true }));
    const levelInput = document.body.querySelector("#random-level") as HTMLInputElement;
    levelInput.value = "4";
    levelInput.dispatchEvent(new Event("input", { bubbles: true }));
    const playButton = [...document.body.querySelectorAll("button")].find(
      (button) => button.textContent === "Play Generated Map",
    );
    expect(playButton).toBeTruthy();
    playButton!.click();
    await waitForPath(router, "/game");
    expect(gameStore.mapIndex).toBe(customRandomMapIndex);
    expect(gameStore.map.seed).toBe(777);
    expect(gameStore.randomMapParams.seed).toBe(777);
    expect(gameStore.randomMapParams.level).toBe(4);
    expect(persistStore.randomMapSeed).toBe(777);
  });

  it("starts a custom progressive map from the menu with the chosen entries and seed", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: uiStore unused
    const { pinia, gameStore, persistStore, uiStore, router } = mountMainMenu();
    const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
    await wrapper
      .findAll("button")
      .find((button) => button.text() === "Progressive Run")!
      .trigger("click");
    await wrapper.vm.$nextTick();
    const entriesSelect = document.body.querySelector("#progressive-entries") as HTMLSelectElement;
    entriesSelect.value = "3";
    entriesSelect.dispatchEvent(new Event("change", { bubbles: true }));
    const seedInput = document.body.querySelector("#progressive-seed") as HTMLInputElement;
    seedInput.value = "424242";
    seedInput.dispatchEvent(new Event("input", { bubbles: true }));
    const playButton = [...document.body.querySelectorAll("button")].find(
      (button) => button.textContent === "Play Progressive Map",
    );
    expect(playButton).toBeTruthy();
    playButton!.click();
    await waitForPath(router, "/game");
    expect(gameStore.mapIndex).toBe(customProgressiveMapIndex);
    expect(gameStore.map.style).toBe("progressive");
    expect(gameStore.map.entryCount).toBe(3);
    expect(gameStore.map.seed).toBe(424242);
    expect(persistStore.progressiveMapEntries).toBe(3);
  });

  describe.each([
    { opener: "Generate Map", play: "Play Generated Map", field: "random", store: "randomMap" },
    { opener: "Progressive Run", play: "Play Progressive Map", field: "progressive", store: "progressiveMap" },
  ])("number fields of $opener", ({ opener, play, field, store }) => {
    const mapsPerRegion = getGameContent().maps.mapsPerRegion;

    async function openDialog() {
      const { pinia, persistStore, router } = mountMainMenu();
      persistStore[`${store}Level`] = 3;
      persistStore[`${store}Seed`] = 77;
      const wrapper = mount(MainMenu, { global: { plugins: [router, pinia] } });
      await wrapper
        .findAll("button")
        .find((button) => button.text() === opener)!
        .trigger("click");
      return { persistStore, router };
    }

    async function type(id: string, value: string): Promise<void> {
      const input = document.body.querySelector(`#${field}-${id}`) as HTMLInputElement;
      input.value = value;
      input.dispatchEvent(new Event("input", { bubbles: true }));
      await flushNavigation();
      expect(input.value).toBe(value);
    }

    async function pressPlay(): Promise<void> {
      [...document.body.querySelectorAll("button")].find((button) => button.textContent === play)!.click();
      await flushNavigation();
    }

    it("keeps the save loadable while the level is empty, out of range, or a fraction", async () => {
      const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
      const { persistStore, router } = await openDialog();
      for (const value of ["", "0", String(mapsPerRegion + 1), "2.5"]) {
        await type("level", value);
        expect(persistStore[`${store}Level`]).toBe(3);
        expect(PersistStateSchema.safeParse(persistStore.$state).success).toBe(true);
        await pressPlay();
        expect(alertSpy).toHaveBeenLastCalledWith(expect.stringContaining("Map Level"));
        expect(router.currentRoute.value.path).not.toBe("/game");
      }
      await type("level", String(mapsPerRegion));
      expect(persistStore[`${store}Level`]).toBe(mapsPerRegion);
      alertSpy.mockRestore();
    });

    it("saves an empty seed as Auto and refuses a negative or fractional one", async () => {
      const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
      const { persistStore, router } = await openDialog();
      for (const value of ["-5", "1.5"]) {
        await type("seed", value);
        expect(persistStore[`${store}Seed`]).toBe(77);
        await pressPlay();
        expect(alertSpy).toHaveBeenLastCalledWith(expect.stringContaining("Seed"));
        expect(router.currentRoute.value.path).not.toBe("/game");
      }
      await type("seed", "");
      expect(persistStore[`${store}Seed`]).toBeNull();
      await pressPlay();
      expect(router.currentRoute.value.path).toBe("/game");
      alertSpy.mockRestore();
    });

    it("stays open when a text selection ends on the scrim, and closes on a click there", async () => {
      await openDialog();
      const scrim = document.body.querySelector(".form-overlay")!;
      const input = document.body.querySelector(`#${field}-seed`)!;
      input.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
      scrim.dispatchEvent(new MouseEvent("click", { bubbles: true }));
      await flushNavigation();
      expect(document.body.querySelector(".form-overlay")).not.toBeNull();
      scrim.dispatchEvent(new MouseEvent("mousedown", { bubbles: true }));
      scrim.dispatchEvent(new MouseEvent("click", { bubbles: true }));
      await flushNavigation();
      expect(document.body.querySelector(".form-overlay")).toBeNull();
    });
  });
});
