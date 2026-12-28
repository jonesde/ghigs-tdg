// @ts-nocheck
import { readFileSync } from "node:fs";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";
import type { RouteRecordRaw } from "vue-router";
import { createMemoryHistory, createRouter } from "vue-router";
import PauseMenu from "@/components/PauseMenu.vue";
import { getGameContent } from "@/content/gameContent.js";
import type { Command } from "@/sim/Command.js";
import { setCommandDispatcher } from "@/sim/commandBus.js";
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

function createTestRouter(): ReturnType<typeof createRouter> {
  const routes: RouteRecordRaw[] = [
    { path: "/", name: "main-menu", component: { template: "<div/>" } },
    { path: "/map-select", name: "map-select", component: { template: "<div/>" } },
    { path: "/game", name: "game", component: { template: "<div/>" } },
    { path: "/game-over", name: "game-over", component: { template: "<div/>" } },
    { path: "/skill-tree", name: "skill-tree", component: { template: "<div/>" } },
  ];
  return createRouter({ history: createMemoryHistory(), routes });
}

function mountPauseMenu(): MountResult {
  const pinia = createPinia();
  setActivePinia(pinia);
  const gameStore = useGameStore();
  const persistStore = usePersistStore();
  const uiStore = useUiStore();
  const router = createTestRouter();
  return { pinia, gameStore, persistStore, uiStore, router };
}

describe("PauseMenu", () => {
  beforeEach(() => {
    createPinia();
    setActivePinia(createPinia());
  });

  it("renders Resume button", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("Resume");
  });

  it("renders End Run button", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("End Run");
  });

  it("renders Upgrades! button", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("Upgrades!");
  });

  it("does not render New Game button", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).not.toContain("New Game");
  });

  it("does not render Run History button", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).not.toContain("Run History");
  });

  it("does not render game title", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).not.toContain("Ground Held is Ground Stood");
  });

  it("renders difficulty slider", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    expect(slider.exists()).toBe(true);
  });

  it("displays gem count", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    persistStore.gems = 250;
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("250");
  });

  it("displays current difficulty value", () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    persistStore.setDifficultyTick(4);
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    expect(wrapper.text()).toContain("×2.00");
  });

  it("changes the difficulty of the run, and shows what its gems pay at", async () => {
    const { pinia, gameStore, persistStore, router } = mountPauseMenu();
    const commands: Command[] = [];
    setCommandDispatcher({ dispatch: (command) => commands.push(command) });
    persistStore.setDifficultyTick(4);
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    expect((slider.element as HTMLInputElement).value).toBe("4");
    expect(wrapper.find(`#${slider.attributes("aria-describedby")}`).text()).toContain("lowest one used");
    await slider.setValue("8");
    setCommandDispatcher(null);
    expect(commands).toEqual([expect.objectContaining({ type: "action:setDifficulty", tick: 8 })]);
    expect(persistStore.difficulty.multiplierTick).toBe(8);

    const { difficultyMultGemBase, difficultyMultTick } = getGameContent().economy;
    const gemsShownAt = (tick: number) =>
      `Gems: ×${(1 + difficultyMultGemBase * difficultyMultTick * tick).toFixed(2)}`;
    expect(wrapper.text()).toContain("Enemy: ×3.00");
    expect(wrapper.text()).toContain(gemsShownAt(8));
    gameStore.lowestDifficultyTick = 4;
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("Enemy: ×3.00");
    expect(wrapper.text()).toContain(gemsShownAt(4));
  });

  it("puts the difficulty back when a touch on the slider turns into scrolling the menu", async () => {
    const { pinia, persistStore, router } = mountPauseMenu();
    const sentTicks: number[] = [];
    setCommandDispatcher({
      dispatch: (command) => {
        if (command.type === "action:setDifficulty") sentTicks.push(command.tick);
      },
    });
    persistStore.setDifficultyTick(3);
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    const slider = wrapper.find('input[type="range"]');
    const sliderElement = slider.element as HTMLInputElement;

    await slider.trigger("pointerdown");
    await slider.setValue("11");
    await slider.trigger("pointercancel");
    expect(persistStore.difficulty.multiplierTick).toBe(3);
    expect(sliderElement.value).toBe("3");
    expect(sentTicks).toEqual([11, 3]);

    // The cancel can come before the slider has drawn the touch.
    slider.trigger("pointerdown");
    slider.setValue("0");
    await slider.trigger("pointercancel");
    expect(sliderElement.value).toBe("3");
    expect(sentTicks).toEqual([11, 3, 0, 3]);

    await slider.trigger("pointerdown");
    await slider.setValue("7");
    await slider.trigger("pointerup");
    expect(persistStore.difficulty.multiplierTick).toBe(7);
    expect(sentTicks.at(-1)).toBe(7);
    setCommandDispatcher(null);
  });

  it("Resume button calls closePauseMenu", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    const resumeBtn = wrapper.findAll("button").find((button) => button.text().includes("Resume"))!;
    await resumeBtn.trigger("click");
    expect(uiStore.showPauseMenu).toBe(false);
  });

  it("End Run button shows confirm dialog", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    const endRunBtn = wrapper.findAll("button").find((button) => button.text().includes("End Run"))!;
    await endRunBtn.trigger("click");
    expect(uiStore.confirmDialog).not.toBeNull();
    expect(uiStore.confirmDialog!.title).toBe("End Run");
  });

  it("names the wave Save and Quit resumes at, and offers it only once a wave is cleared", async () => {
    const { pinia, gameStore, uiStore, router } = mountPauseMenu();
    await router.push("/map-select");
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    const saveButton = wrapper.findAll("button").find((button) => button.text().includes("Save and Quit"))!;
    expect(saveButton.attributes("disabled")).toBeDefined();
    expect(saveButton.text()).toContain("Clear a wave first");

    gameStore.resumeWave = 8;
    await wrapper.vm.$nextTick();
    expect(saveButton.attributes("disabled")).toBeUndefined();
    expect(saveButton.text()).toContain("Resumes at wave 8");
    await saveButton.trigger("click");
    expect(gameStore.leavingRun).toBe("keep");
    await waitForPath(router, "/");
    expect(uiStore.confirmDialog).toBeNull();
  });

  // jsdom lays nothing out, so this only guards the rule. On a phone held sideways the menu is
  // taller than the screen, and centered without a scrollbar it hides the first buttons.
  it("keeps a menu taller than the screen scrollable", () => {
    const source = readFileSync("src/components/PauseMenu.vue", "utf8");
    const menuRule = source.match(/\.menu-content \{([^}]*)\}/)?.[1];
    expect(menuRule).toMatch(/max-height: 100%/);
    expect(menuRule).toMatch(/overflow-y: auto/);
  });

  it("Upgrades! button calls openSkillTreeFromGame", async () => {
    // biome-ignore lint/correctness/noUnusedVariables: unused stores from mount helper
    const { pinia, gameStore, persistStore, uiStore, router } = mountPauseMenu();
    const wrapper = mount(PauseMenu, { global: { plugins: [router, pinia] } });
    const skillBtn = wrapper.findAll("button").find((button) => button.text().includes("Upgrades"))!;
    await skillBtn.trigger("click");
    expect(uiStore.showSkillTree).toBe(true);
    expect(uiStore.showPauseMenu).toBe(false);
  });
});
