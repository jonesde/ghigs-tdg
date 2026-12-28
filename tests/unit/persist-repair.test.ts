import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { backupStorageKey, storageKey, usePersistStore } from "@/stores/persist.js";
import { useUiStore } from "@/stores/ui.js";

const savedGems = 777;

const commander = {
  id: "commander-one",
  name: "Tester",
  endpointUrl: "http://localhost:11434/v1",
  token: "",
  modelName: "local-model",
  contextLimit: 8192,
  commanderInstructions: "attack",
  systemPrompt: "prompt",
  requestTimeoutMs: 30000,
  pauseForCommander: false,
  decisionIntervalMs: 1000,
  reasoningEnabled: false,
  temperatureReasoningOff: 0.7,
  temperatureReasoningOn: 0.6,
};

const defaultProgress = {
  highestUnlockedMap: 3,
  bestWaves: { best_0: 40, best_1: 22 },
  firstTimeMilestones: { "0_15": true },
  firstClears: { "0": true },
};

function intactSave(): Record<string, unknown> {
  setActivePinia(createPinia());
  const store = usePersistStore();
  store.gems = savedGems;
  store.themeProgress = { default: structuredClone(defaultProgress) };
  store.unlocked.basic!.levels[2] = true;
  store.generalAddons.extraHealth = 1;
  store.llmCommanders = [structuredClone(commander)];
  store.save();
  return JSON.parse(localStorage.getItem(storageKey)!) as Record<string, unknown>;
}

function loadSave(raw: string) {
  localStorage.clear();
  localStorage.setItem(storageKey, raw);
  setActivePinia(createPinia());
  const store = usePersistStore();
  store.load();
  return store;
}

describe("loading a damaged save", () => {
  let intact: Record<string, unknown>;

  beforeEach(() => {
    localStorage.clear();
    vi.spyOn(console, "warn").mockImplementation(() => {});
    intact = intactSave();
  });

  it("loads an intact save without a backup or a notice", () => {
    const store = loadSave(JSON.stringify(intact));
    expect(store.gems).toBe(savedGems);
    expect(localStorage.getItem(backupStorageKey)).toBeNull();
    expect(useUiStore().notification).toBeNull();
  });

  const damages: [string, Record<string, unknown>][] = [
    [
      "a null best wave",
      { themeProgress: { default: { ...defaultProgress, bestWaves: { best_0: 40, best_1: null } } } },
    ],
    [
      "a theme bucket with no unlocked map",
      { themeProgress: { default: { ...defaultProgress, highestUnlockedMap: null } } },
    ],
    ["a commander without a token", { llmCommanders: [{ ...commander, token: undefined }] }],
    ["an unknown tower with no unlocks", { unlocked: { retiredTower: null } }],
    ["an unknown tower with partial unlocks", { unlocked: { retiredTower: { levels: [true] } } }],
    ["a null sound setting", { soundEnabled: null }],
    ["empty map levels from the custom map dialogs", { randomMapLevel: "", progressiveMapLevel: "" }],
    ["an add-on tier that is not a number", { generalAddons: { extraHealth: "1", startingGold: 2 } }],
    ["a difficulty that is not a number", { difficulty: { multiplierTick: "3" } }],
  ];

  for (const [label, damage] of damages) {
    it(`keeps the gems and backs up the original text with ${label}`, () => {
      const raw = JSON.stringify({ ...intact, ...damage });
      const store = loadSave(raw);
      expect(store.gems).toBe(savedGems);
      expect(localStorage.getItem(backupStorageKey)).toBe(raw);
      expect(useUiStore().notification?.message).toContain("backup copy was kept");
      store.save();
      const reloaded = loadSave(localStorage.getItem(storageKey)!);
      expect(reloaded.gems).toBe(savedGems);
      expect(localStorage.getItem(backupStorageKey)).toBeNull();
    });
  }

  it("loses only the damaged entry of a section", () => {
    const store = loadSave(
      JSON.stringify({
        ...intact,
        themeProgress: { default: { ...defaultProgress, bestWaves: { best_0: 40, best_1: null } } },
        generalAddons: { extraHealth: "1", startingGold: 2 },
        llmCommanders: [{ ...commander, token: undefined }],
        unlocked: { ...(intact.unlocked as object), retiredTower: { levels: [true] } },
        randomMapLevel: "",
        progressiveMapLevel: "",
      }),
    );
    expect(store.themeProgress.default).toEqual({ ...defaultProgress, bestWaves: { best_0: 40 } });
    expect(store.generalAddons.extraHealth).toBeNull();
    expect(store.generalAddons.startingGold).toBe(2);
    expect(store.llmCommanders).toEqual([commander]);
    expect(store.unlocked.basic!.levels[2]).toBe(true);
    expect(store.unlocked).not.toHaveProperty("retiredTower");
    expect(store.randomMapLevel).toBe(1);
    expect(store.progressiveMapLevel).toBe(1);
  });

  it.each([
    ["negative", "-5"],
    ["overflowing", "1e999"],
    ["missing", "null"],
  ])("replaces a %s gem total with 0", (_label, gemText) => {
    const store = loadSave(JSON.stringify(intact).replace(`"gems":${savedGems}`, `"gems":${gemText}`));
    expect(store.gems).toBe(0);
    expect(store.themeProgress.default).toEqual(defaultProgress);
  });

  it.each(["not json", "null", "[]"])("backs up a save it cannot read at all: %s", (raw) => {
    const store = loadSave(raw);
    expect(store.gems).toBe(0);
    store.save();
    expect(localStorage.getItem(backupStorageKey)).toBe(raw);
    expect(useUiStore().notification?.message).toContain("could not be read");
  });
});
