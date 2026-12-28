// @ts-nocheck
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { nextTick } from "vue";
import { enemyOrder } from "@/components/enemyOrder.js";
import HelpDialog from "@/components/HelpDialog.vue";
import { getGameContent } from "@/content/gameContent.js";
import { enemyDrawSize } from "@/render/enemyDrawSize.js";
import { getMap } from "@/sim/grid/Map.js";
import { generateProgressiveMapByIndex } from "@/sim/grid/ProgressiveMap.js";
import { WaveManager } from "@/sim/waves/WaveManager.js";
import { rampedEnemyLevel } from "@/sim/waves/waveComposition.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { useUiStore } from "@/stores/ui.js";
import { createTestEngine } from "../../helpers/engine-snapshot";
import { mockDefaultTheme } from "../../helpers/mock-stores";

const towerBase = getGameContent().towers.base;

function mountHelpDialog() {
  const pinia = createPinia();
  setActivePinia(pinia);
  const themeStore = useMapThemeStore();
  themeStore.defaultTheme = mockDefaultTheme;
  themeStore.activeTheme = mockDefaultTheme;
  return mount(HelpDialog, { global: { plugins: [pinia] } });
}

function tabLabels() {
  return Array.from(document.querySelectorAll(".help-tab")).map((tab) => tab.textContent.trim());
}

function clickTab(index) {
  document.querySelectorAll(".help-tab")[index].click();
}

function setSlider(selector, value) {
  const input = document.querySelector(selector);
  input.value = String(value);
  input.dispatchEvent(new Event("input"));
}

function statRows() {
  return Array.from(document.querySelectorAll(".stat-table tbody tr"));
}

function cellText(row, index) {
  return row.children[index].textContent.trim();
}

describe("HelpDialog", () => {
  beforeEach(() => {
    createPinia();
    setActivePinia(createPinia());
  });

  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("renders the dialog", () => {
    const pinia = createPinia();
    setActivePinia(pinia);
    mount(HelpDialog, { global: { plugins: [pinia] } });
    expect(document.querySelector(".help-dialog")).not.toBeNull();
  });

  it("renders the debug bug button", () => {
    const pinia = createPinia();
    setActivePinia(pinia);
    mount(HelpDialog, { global: { plugins: [pinia] } });
    const bugBtn = document.querySelector(".debug-bug");
    expect(bugBtn).not.toBeNull();
    expect(bugBtn.getAttribute("aria-label")).toBe("Open Debug Panel");
  });

  it("opens debug panel when bug is clicked", async () => {
    const pinia = createPinia();
    setActivePinia(pinia);
    const uiStore = useUiStore();
    uiStore.showHelpDialog = true;
    mount(HelpDialog, { global: { plugins: [pinia] } });
    const bugBtn = document.querySelector(".debug-bug");
    bugBtn.click();
    expect(uiStore.debugPanelVisible).toBe(true);
  });

  it("closes when overlay background is clicked", async () => {
    const pinia = createPinia();
    setActivePinia(pinia);
    const uiStore = useUiStore();
    uiStore.showHelpDialog = true;
    mount(HelpDialog, { global: { plugins: [pinia] } });
    const overlay = document.querySelector(".help-overlay");
    overlay.click();
    expect(uiStore.showHelpDialog).toBe(false);
  });

  describe("stat tabs", () => {
    it("shows three tabs and opens on How to Play", () => {
      mountHelpDialog();
      expect(tabLabels()).toEqual(["How to Play", "Towers", "Enemies"]);
      expect(document.querySelector(".help-tab.active").textContent.trim()).toBe("How to Play");
      expect(document.querySelector(".help-table")).not.toBeNull();
      expect(document.querySelector("#help-tower-level")).toBeNull();
      expect(document.querySelector("#help-enemy-wave")).toBeNull();
    });

    it("wires each tab to its panel with the WAI-ARIA tabs pattern", () => {
      mountHelpDialog();
      const tablist = document.querySelector(".help-tabs");
      expect(tablist.getAttribute("role")).toBe("tablist");
      const tabs = Array.from(document.querySelectorAll(".help-tab"));
      expect(tabs.length).toBe(3);
      for (const tab of tabs) {
        expect(tab.getAttribute("role")).toBe("tab");
        expect(tab.getAttribute("aria-selected")).toMatch(/true|false/);
      }
      // Only the selected tab's panel is rendered, so only that tab may point at
      // one; an aria-controls naming a missing id is invalid.
      const active = document.querySelector(".help-tab[aria-selected='true']");
      const controls = active.getAttribute("aria-controls");
      expect(controls).not.toBeNull();
      const panel = document.getElementById(controls);
      expect(panel).not.toBeNull();
      expect(panel.getAttribute("role")).toBe("tabpanel");
      expect(panel.getAttribute("aria-labelledby")).toBe(active.id);
      for (const tab of tabs.filter((candidate) => candidate !== active)) {
        expect(tab.getAttribute("aria-controls")).toBeNull();
      }
    });

    it("keeps one tab stop in the strip and moves it with the arrow keys", async () => {
      mountHelpDialog();
      const focusable = () =>
        Array.from(document.querySelectorAll(".help-tab"))
          .map((tab) => tab.getAttribute("tabindex"))
          .filter((value) => value === "0");
      expect(focusable().length).toBe(1);

      const tablist = document.querySelector(".help-tabs");
      tablist.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
      await nextTick();
      expect(document.querySelector(".help-tab.active").textContent.trim()).toBe("Towers");
      // The selected tab is the strip's only tab stop, so focus has to follow
      // the selection or the keyboard is stranded on a tabindex="-1" button.
      expect(document.activeElement.id).toBe("help-tab-towers");

      tablist.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowLeft", bubbles: true }));
      await nextTick();
      expect(document.querySelector(".help-tab.active").textContent.trim()).toBe("How to Play");
      expect(document.activeElement.id).toBe("help-tab-howto");
    });

    it("wraps around the strip and honors Home/End", async () => {
      mountHelpDialog();
      const tablist = document.querySelector(".help-tabs");

      tablist.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowLeft", bubbles: true }));
      await nextTick();
      expect(document.querySelector(".help-tab.active").textContent.trim()).toBe("Enemies");
      expect(document.activeElement.id).toBe("help-tab-enemies");

      tablist.dispatchEvent(new KeyboardEvent("keydown", { key: "Home", bubbles: true }));
      await nextTick();
      expect(document.querySelector(".help-tab.active").textContent.trim()).toBe("How to Play");
      expect(document.activeElement.id).toBe("help-tab-howto");

      tablist.dispatchEvent(new KeyboardEvent("keydown", { key: "End", bubbles: true }));
      await nextTick();
      expect(document.querySelector(".help-tab.active").textContent.trim()).toBe("Enemies");
      expect(document.activeElement.id).toBe("help-tab-enemies");
    });

    it("ignores keys that are not tab navigation", async () => {
      mountHelpDialog();
      const tablist = document.querySelector(".help-tabs");
      tablist.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true }));
      await nextTick();
      expect(document.querySelector(".help-tab.active").textContent.trim()).toBe("How to Play");
    });

    it("lists one row per tower type at level 1", async () => {
      mountHelpDialog();
      clickTab(1);
      await nextTick();
      expect(document.querySelector("#help-tower-level")).not.toBeNull();
      expect(document.querySelector(".help-table")).toBeNull();
      expect(statRows().length).toBe(Object.keys(towerBase).length);
      const basicRow = statRows()[0];
      expect(cellText(basicRow, 1)).toContain("Rifle Tower");
      expect(cellText(basicRow, 4)).toBe(String(Number(towerBase.basic.damage.toFixed(1))));
      expect(basicRow.querySelector(".sprite svg rect")).not.toBeNull();
    });

    it("shows both specializations once the level slider reaches 5", async () => {
      mountHelpDialog();
      clickTab(1);
      await nextTick();
      setSlider("#help-tower-level", 7);
      await nextTick();
      expect(statRows().length).toBe(Object.keys(towerBase).length * 2);
      const basicRows = statRows().slice(0, 2);
      expect(basicRows[0].querySelector(".variant-badge").textContent.trim()).toBe("Rapid");
      expect(basicRows[1].querySelector(".variant-badge").textContent.trim()).toBe("Heavy");
      expect(basicRows[1].textContent).toContain("Heavy");
    });

    it("lists every enemy type with the wave context", async () => {
      mountHelpDialog();
      clickTab(2);
      await nextTick();
      expect(document.querySelector("#help-enemy-wave")).not.toBeNull();
      expect(statRows().length).toBe(enemyOrder.length);
      const context = document.querySelector(".wave-context").textContent;
      expect(context).toContain("Enemy level 1");
      expect(context).toContain("No boss");
      expect(statRows()[0].querySelector(".sprite svg")).not.toBeNull();
    });

    it("shows the enemies at their relative sizes, the boss the biggest", async () => {
      const pinia = createPinia();
      setActivePinia(pinia);
      const themeStore = useMapThemeStore();
      const { minion } = mockDefaultTheme.enemies;
      const theme = { ...mockDefaultTheme, enemies: Object.fromEntries(enemyOrder.map((type) => [type, minion])) };
      themeStore.defaultTheme = theme;
      themeStore.activeTheme = theme;
      mount(HelpDialog, { global: { plugins: [pinia] } });
      clickTab(2);
      await nextTick();
      const widthOf = (type) =>
        Number.parseFloat(statRows()[enemyOrder.indexOf(type)].querySelector(".sprite").style.width);
      const widths = enemyOrder.map(widthOf);
      expect(widthOf("minion")).toBe(Math.min(...widths));
      expect(widthOf("boss")).toBe(Math.max(...widths));
      expect(widthOf("boss") / widthOf("minion")).toBeCloseTo(enemyDrawSize("boss") / enemyDrawSize("minion"), 1);
    });

    it("dims enemies that cannot spawn yet at wave 1", async () => {
      mountHelpDialog();
      clickTab(2);
      await nextTick();
      const dimmed = statRows().filter((row) => row.classList.contains("row-dim"));
      expect(statRows()[0].classList.contains("row-dim")).toBe(false);
      expect(dimmed.length).toBeGreaterThan(0);
      setSlider("#help-enemy-wave", 10);
      await nextTick();
      const dimmedAtEnd = statRows().filter((row) => row.classList.contains("row-dim"));
      expect(dimmedAtEnd.length).toBe(0);
    });

    it("shows the unit and boss counts a progressive board spawns early on", async () => {
      const pinia = createPinia();
      setActivePinia(pinia);
      const gameStore = useGameStore();
      gameStore.map = generateProgressiveMapByIndex(47);
      const waveManager = new WaveManager(gameStore.map, null);
      mount(HelpDialog, { global: { plugins: [pinia] } });
      clickTab(2);
      for (const [stop, wave] of [
        [1, 10],
        [2, 20],
      ]) {
        await nextTick();
        setSlider("#help-enemy-wave", stop);
        await nextTick();
        const spawned = waveManager.generateWave(wave);
        const bosses = spawned.filter((entry) => entry.type === "boss").length;
        const context = document.querySelector(".wave-context").textContent;
        expect(context).toContain(`${spawned.length - bosses} units`);
        expect(context).toContain(bosses > 0 ? `Boss ×${bosses}` : "No boss");
        const bossRow = statRows()[enemyOrder.indexOf("boss")];
        expect(bossRow.classList.contains("row-dim")).toBe(bosses === 0);
      }
    });

    it("maps slider positions to wave stops 1, 10, ..., 100", async () => {
      mountHelpDialog();
      clickTab(2);
      await nextTick();
      setSlider("#help-enemy-wave", 1);
      await nextTick();
      expect(document.querySelector(".help-slider-value").textContent.trim()).toBe("Wave 10");
      setSlider("#help-enemy-wave", 10);
      await nextTick();
      expect(document.querySelector(".help-slider-value").textContent.trim()).toBe("Wave 100");
    });

    it("grows enemy health with the wave stop", async () => {
      mountHelpDialog();
      clickTab(2);
      await nextTick();
      const minionHpAtStart = Number(cellText(statRows()[0], 2));
      setSlider("#help-enemy-wave", 10);
      await nextTick();
      const minionHpAtEnd = Number(cellText(statRows()[0], 2));
      const baseHp = getGameContent().enemies.types.minion.baseHp;
      expect(minionHpAtStart).toBe(Math.round(baseHp));
      expect(minionHpAtEnd).toBeGreaterThan(minionHpAtStart);
    });

    it.each([5, 15, 35])("lists the health and damage the engine spawns on campaign map %i", async (mapIndex) => {
      const engine = createTestEngine(mapIndex);
      const wave = 100;
      const level = rampedEnemyLevel(wave, engine.runState.map.level);
      const spawned = engine.enemyManager.spawn("minion", level, 0, wave);
      const pinia = createPinia();
      setActivePinia(pinia);
      useGameStore().map = engine.runState.map;
      mount(HelpDialog, { global: { plugins: [pinia] } });
      clickTab(2);
      await nextTick();
      setSlider("#help-enemy-wave", 10);
      await nextTick();
      const minionRow = statRows()[enemyOrder.indexOf("minion")];
      expect(cellText(minionRow, 2)).toBe(String(Math.round(spawned.maxHp)));
      expect(Number(cellText(minionRow, 3))).toBeCloseTo(spawned.attackDamage, 1);
    });

    it("explains the region and late-wave factors behind the numbers", async () => {
      const pinia = createPinia();
      setActivePinia(pinia);
      const { economy, enemies } = getGameContent();
      useGameStore().map = { ...getMap(35) };
      mount(HelpDialog, { global: { plugins: [pinia] } });
      clickTab(2);
      await nextTick();
      const footnote = document.querySelector(".help-footnote").textContent;
      expect(footnote).toContain(`Region grows evenly to ${1 + economy.regionDifficultyMult * 2} on this map`);
      expect(footnote).toContain(`Late = 1 through wave ${enemies.lateWaveStartWave}`);
    });

    it("returns to How to Play and hides the stat tables", async () => {
      mountHelpDialog();
      clickTab(2);
      await nextTick();
      expect(document.querySelector(".stat-table")).not.toBeNull();
      clickTab(0);
      await nextTick();
      expect(document.querySelector(".stat-table")).toBeNull();
      expect(document.querySelector(".help-table")).not.toBeNull();
    });
  });
});
