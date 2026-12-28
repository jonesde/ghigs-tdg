import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { backupStorageKeys, storageKey, usePersistStore } from "@/stores/persist.js";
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

function backups(): string[] {
  return backupStorageKeys.map((key) => localStorage.getItem(key)).filter((text) => text !== null);
}

function reload() {
  setActivePinia(createPinia());
  const store = usePersistStore();
  store.load();
  return store;
}

function loadSave(raw: string, key = storageKey) {
  localStorage.clear();
  localStorage.setItem(key, raw);
  return reload();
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
    expect(backups()).toEqual([]);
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
    // Migrating fills these with defaults, so only the text as saved shows the damage.
    ...["themeProgress", "unlocked", "baseUnlocks", "generalAddons", "difficulty"].flatMap(
      (section): [string, Record<string, unknown>][] => [
        [`a null ${section}`, { [section]: null }],
        [`a ${section} that is a text`, { [section]: "x" }],
      ],
    ),
    ["a null run history", { runHistory: null }],
    ["null active waves", { activeWaves: null }],
    ["an active wave that is a text", { activeWaves: { "default:0": "7" } }],
    ["a null theme bucket", { themeProgress: { default: defaultProgress, "the-aftermath": null } }],
    ["a tower whose unlocks are null", { unlocked: { basic: null } }],
    ["tower levels that are null", { unlocked: { basic: { levels: null } } }],
    ["one tower level that is null", { unlocked: { basic: { levels: [true, true, null] } } }],
    ["base levels that are null", { baseUnlocks: { levels: null } }],
    ["one base level that is a text", { baseUnlocks: { levels: [true, true, "x"] } }],
    ["a null commander list", { llmCommanders: null }],
    ["a null commander", { llmCommanders: [commander, null] }],
    ["a commander timeout that is a text", { llmCommanders: [{ ...commander, requestTimeoutMs: "9" }] }],
    ["a null save version", { saveVersion: null }],
  ];

  for (const [label, damage] of damages) {
    it(`keeps the gems and backs up the original text with ${label}`, () => {
      const raw = JSON.stringify({ ...intact, ...damage });
      const store = loadSave(raw);
      expect(store.gems).toBe(savedGems);
      expect(backups()).toEqual([raw]);
      expect(useUiStore().notification?.message).toContain("backup copy was kept");
      store.save();
      const reloaded = loadSave(localStorage.getItem(storageKey)!);
      expect(reloaded.gems).toBe(savedGems);
      expect(backups()).toEqual([]);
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
    expect(backups()).toEqual([raw]);
    expect(useUiStore().notification?.message).toContain("could not be read");
  });

  it.each([
    [
      "version 1",
      { gems: 5, highestUnlockedMap: 2, bestWaves: { best_0: 9 }, unlocked: { basic: { levels: [true] } } },
    ],
    ["version 3", { saveVersion: 3, gems: 5, llmCommanders: [{ ...commander, requestTimeoutMs: undefined }] }],
    [
      "version 6",
      {
        saveVersion: 6,
        gems: 5,
        generalAddons: { sellRefundUnlocked: true, sellDiscountUnlocked: false, sellActive: "refund" },
        baseUnlocks: { levels: [true, true] },
      },
    ],
    ["a commander setting outside today's range", { gems: 5, llmCommanders: [{ ...commander, requestTimeoutMs: 1 }] }],
  ])("does not call missing keys damage: %s", (_label, saved) => {
    expect(loadSave(JSON.stringify(saved)).gems).toBe(5);
    expect(backups()).toEqual([]);
    expect(useUiStore().notification).toBeNull();
  });
});

describe("backup copies of damaged saves", () => {
  let largeSave: string;

  beforeEach(() => {
    vi.spyOn(console, "warn").mockImplementation(() => {});
    localStorage.clear();
    largeSave = JSON.stringify({ ...intactSave(), soundEnabled: null });
    localStorage.clear();
  });

  function damageAgain(damage: Record<string, unknown>) {
    const saved = JSON.parse(localStorage.getItem(storageKey)!) as object;
    localStorage.setItem(storageKey, JSON.stringify({ ...saved, ...damage }));
    return reload();
  }

  it("keeps the first copy when small defects follow", () => {
    loadSave(largeSave).save();
    for (let defect = 0; defect < 6; defect++) {
      damageAgain({ gems: defect, unlocked: null }).save();
      expect(backups()).toContain(largeSave);
    }
    expect(backups()).toHaveLength(backupStorageKeys.length);
  });

  it("replaces the shortest copy with a longer one, and says when a copy is not kept", () => {
    loadSave("[1]");
    for (const text of ["[22]", "[333]"]) {
      localStorage.setItem(storageKey, text);
      reload();
    }
    localStorage.setItem(storageKey, largeSave);
    reload();
    expect(backups().sort()).toEqual(["[22]", "[333]", largeSave].sort());

    localStorage.setItem(storageKey, "[]");
    reload();
    expect(backups()).toHaveLength(3);
    expect(backups()).not.toContain("[]");
    expect(useUiStore().notification?.message).toContain("No backup copy could be kept");
  });

  it("stores the same text once however often the page reloads", () => {
    loadSave(largeSave);
    reload();
    expect(backups()).toEqual([largeSave]);
  });

  it("leaves API keys out of the copies, even of a text that does not parse", () => {
    const damaged = JSON.stringify({ llmCommanders: [{ ...commander, name: 5, token: 'sk-"quoted\\' }], gems: 5 });
    loadSave(damaged);
    expect(backups()[0]).toBe(JSON.stringify({ llmCommanders: [{ ...commander, name: 5, token: "" }], gems: 5 }));
    loadSave(damaged.slice(0, damaged.indexOf("quoted")));
    expect(backups()[0]).toContain('"token":""');
    expect(backups()[0]).not.toContain("sk-");
  });

  it("removes the copies when the profile is reset", () => {
    const store = loadSave(largeSave);
    expect(backups()).toHaveLength(1);
    localStorage.setItem("gempath_save_v1", "{}");
    store.reset();
    expect(backups()).toEqual([]);
    expect(localStorage.getItem("gempath_save_v1")).toBeNull();
  });
});

describe("a save under a former name of the game", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.spyOn(console, "warn").mockImplementation(() => {});
  });

  it("moves to the current name", () => {
    const store = loadSave(JSON.stringify({ gems: 400 }), "gempath_save_v1");
    expect(store.gems).toBe(400);
    expect(localStorage.getItem("gempath_save_v1")).toBeNull();
    expect(reload().gems).toBe(400);
  });

  it("does not replace a current save", () => {
    localStorage.setItem("lol_ya_tdg_save_1", JSON.stringify({ gems: 400 }));
    localStorage.setItem(storageKey, JSON.stringify({ gems: 9000 }));
    expect(reload().gems).toBe(9000);
    expect(JSON.parse(localStorage.getItem(storageKey)!)).toEqual({ gems: 9000 });
  });

  it("backs up the original text when it is damaged", () => {
    const raw = JSON.stringify({ gems: 400, unlocked: "broken" });
    expect(loadSave(raw, "gempath_save_v1").gems).toBe(400);
    expect(backups()).toEqual([raw]);
  });
});
