import { defineStore } from "pinia";
import type { ZodType } from "zod";
import {
  DEFAULT_LLM_SYSTEM_PROMPT,
  DEFAULT_REQUEST_TIMEOUT_MS,
  DEFAULT_TEMPERATURE_REASONING_OFF,
  DEFAULT_TEMPERATURE_REASONING_ON,
  type LlmCommanderConfig,
  MAX_REQUEST_TIMEOUT_MS,
  MIN_REQUEST_TIMEOUT_MS,
  normalizeDecisionIntervalMs,
  normalizeTemperature,
} from "@/commanders/llm/types.js";
import { getGameContent } from "@/content/gameContent.js";
import {
  GeneralAddonsSchema,
  LlmCommanderConfigSchema,
  PersistStateSchema,
  ThemeProgressSchema,
} from "@/content/schemas/persist.js";
import { DEFAULT_THEME_ID } from "@/render/themes/index.js";
import { storeRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { useUiStore } from "@/stores/ui.js";

const legacyStorageKeys = ["gempath_save_v1", "lol_ya_tdg_save_1"];
export const storageKey = "ghigs_save_1";
export const backupStorageKey = "ghigs_save_1_backup";
const currentSaveVersion = 7;
// Shown while the menu is still loading, so it stays up longer than an in-game toast.
const loadNoticeMs = 15000;

export interface TowerUnlocks {
  levels: boolean[];
  variantA: boolean[];
  variantB: boolean[];
  addons: boolean[];
}

// Gem cap for the base. Index 0 is level 1. Not a tower id: unlocked values are
// TowerUnlocks (variant and addon arrays) and are iterated as tower ids.
export interface BaseUnlocks {
  levels: boolean[];
}

// Map-keyed progress for one world (theme). Save v5 moved these out of the
// top level so each theme keeps its own campaign state; gems, difficulty, and
// skill-tree unlocks stay shared across worlds.
export interface ThemeProgress {
  highestUnlockedMap: number;
  bestWaves: Record<string, number>;
  firstTimeMilestones: Record<string, boolean>;
  firstClears: Record<string, boolean>;
}

export interface GeneralAddons {
  extraHealth: number | null;
  startingGold: number | null;
  // Sell Flexibility is one purchase with two mutually exclusive positions, so this
  // single field is the whole of its state: a mode means bought and in effect, null
  // means not bought. See mergeSellPurchases.
  sellActive: string | null;
  upgradeCostReduction: number | null;
  terrainHeightBonus: number | null;
  terrainHeightRangeBonus: number | null;
  damageMilestoneBonus: number | null;
  enemyWoundDamageReduction: number | null;
  slowHealing: number | null;
  progressiveThirdChoice: number | null;
  [key: string]: number | null | boolean | string;
}

interface PersistStateShape {
  saveVersion: number;
  gems: number;
  themeProgress: Record<string, ThemeProgress>;
  activeWaves: Record<string, number>;
  difficulty: { multiplierTick: number };
  generalAddons: GeneralAddons;
  unlocked: Record<string, TowerUnlocks>;
  baseUnlocks: BaseUnlocks;
  runHistory: unknown[];
  randomMapRegion: number;
  randomMapLevel: number;
  randomMapStyle: string;
  randomMapSeed: number | null;
  randomMapWidth: number;
  randomMapHeight: number;
  progressiveMapRegion: number;
  progressiveMapLevel: number;
  progressiveMapEntries: number;
  progressiveMapSeed: number | null;
  lastSelectedThemeId: string;
  lastSelectedMapIndex: number | null;
  llmCommanders: LlmCommanderConfig[];
  soundEnabled: boolean;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function asRecord(value: unknown): Record<string, unknown> {
  return isRecord(value) ? value : {};
}

function blankTower(): TowerUnlocks {
  return {
    levels: [true, true, false, false, false, false, false],
    variantA: [false, false, false],
    variantB: [false, false, false],
    addons: [false, false, false],
  };
}

function mergeTowerUnlocks(saved: unknown): TowerUnlocks {
  const merged = blankTower();
  const savedTiers = asRecord(saved);
  for (const key of ["levels", "variantA", "variantB", "addons"] as const) {
    const savedFlags = savedTiers[key];
    if (!Array.isArray(savedFlags)) continue;
    const length = Math.max(merged[key].length, savedFlags.length);
    for (let index = 0; index < length; index++) {
      const saved = savedFlags[index];
      merged[key][index] = typeof saved === "boolean" ? saved : (merged[key][index] ?? false);
    }
  }
  return merged;
}

function defaultUnlocked(): Record<string, TowerUnlocks> {
  return {
    basic: blankTower(),
    ice: blankTower(),
    sniper: blankTower(),
    cannon: blankTower(),
    lightning: blankTower(),
    railgun: blankTower(),
    sturdyWall: blankTower(),
    shotgunTank: blankTower(),
  };
}

function defaultBaseUnlocks(): BaseUnlocks {
  return { levels: [true, true, false, false, false, false, false] };
}

// Length-7 boolean array. Missing entries take the default. Owned flags already
// stored as false stay false, including indexes 0 and 1.
function mergeBaseUnlocks(saved: unknown): BaseUnlocks {
  const merged = defaultBaseUnlocks().levels.slice();
  if (typeof saved === "object" && saved !== null && !Array.isArray(saved)) {
    const levels = (saved as { levels?: unknown }).levels;
    if (Array.isArray(levels)) {
      for (let index = 0; index < merged.length; index++) {
        if (typeof levels[index] === "boolean") merged[index] = levels[index];
      }
    }
  }
  return { levels: merged };
}

function defaultGeneralAddons(): GeneralAddons {
  return {
    extraHealth: null,
    startingGold: null,
    sellActive: null,
    upgradeCostReduction: null,
    terrainHeightBonus: null,
    terrainHeightRangeBonus: null,
    damageMilestoneBonus: null,
    enemyWoundDamageReduction: null,
    slowHealing: null,
    progressiveThirdChoice: null,
  };
}

function blankThemeProgress(): ThemeProgress {
  return { highestUnlockedMap: 0, bestWaves: {}, firstTimeMilestones: {}, firstClears: {} };
}

function defaultState(): PersistStateShape {
  return {
    saveVersion: currentSaveVersion,
    gems: 0,
    themeProgress: {},
    activeWaves: {},
    difficulty: { multiplierTick: 0 },
    generalAddons: defaultGeneralAddons(),
    unlocked: defaultUnlocked(),
    baseUnlocks: defaultBaseUnlocks(),
    runHistory: [],
    randomMapRegion: 1,
    randomMapLevel: 1,
    randomMapStyle: "open",
    randomMapSeed: null,
    randomMapWidth: 20,
    randomMapHeight: 20,
    progressiveMapRegion: 1,
    progressiveMapLevel: 1,
    progressiveMapEntries: 1,
    progressiveMapSeed: null,
    lastSelectedThemeId: "default",
    lastSelectedMapIndex: null,
    llmCommanders: [],
    soundEnabled: true,
  };
}

function mergeWithDefaults<T>(defaults: T, parsed: unknown): T {
  return { ...defaults, ...asRecord(parsed) };
}

function blankCommander(): LlmCommanderConfig {
  return {
    id: generateCommanderId(),
    name: "Commander",
    endpointUrl: "",
    token: "",
    modelName: "",
    contextLimit: 32768,
    commanderInstructions: "",
    systemPrompt: DEFAULT_LLM_SYSTEM_PROMPT,
    requestTimeoutMs: DEFAULT_REQUEST_TIMEOUT_MS,
    pauseForCommander: false,
    decisionIntervalMs: normalizeDecisionIntervalMs(undefined),
    reasoningEnabled: false,
    temperatureReasoningOff: DEFAULT_TEMPERATURE_REASONING_OFF,
    temperatureReasoningOn: DEFAULT_TEMPERATURE_REASONING_ON,
  };
}

function generateCommanderId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `l_${Date.now()}_${Math.random().toString(36).slice(2)}`;
}

function fillCommanderTimeouts(commanders: unknown): LlmCommanderConfig[] {
  if (!Array.isArray(commanders)) return [];
  const filled: LlmCommanderConfig[] = [];
  for (const entry of commanders) {
    if (typeof entry !== "object" || entry === null) continue;
    const commander = entry as LlmCommanderConfig;
    const timeout = commander.requestTimeoutMs;
    const requestTimeoutMs =
      typeof timeout === "number" &&
      Number.isInteger(timeout) &&
      timeout >= MIN_REQUEST_TIMEOUT_MS &&
      timeout <= MAX_REQUEST_TIMEOUT_MS
        ? timeout
        : DEFAULT_REQUEST_TIMEOUT_MS;
    const pauseForCommander = commander.pauseForCommander === true;
    const decisionIntervalMs = normalizeDecisionIntervalMs(commander.decisionIntervalMs);
    const reasoningEnabled = commander.reasoningEnabled === true;
    const temperatureReasoningOff = normalizeTemperature(
      commander.temperatureReasoningOff,
      DEFAULT_TEMPERATURE_REASONING_OFF,
    );
    const temperatureReasoningOn = normalizeTemperature(
      commander.temperatureReasoningOn,
      DEFAULT_TEMPERATURE_REASONING_ON,
    );
    filled.push({
      ...commander,
      requestTimeoutMs,
      pauseForCommander,
      decisionIntervalMs,
      reasoningEnabled,
      temperatureReasoningOff,
      temperatureReasoningOn,
    });
  }
  return filled;
}

// Save v4 and earlier kept map progress at the top level. Pre-world saves are
// visual-theme-only, so that progress belongs to the default world's bucket.
function legacyThemeProgress(parsed: Record<string, unknown>): ThemeProgress {
  return {
    highestUnlockedMap: typeof parsed.highestUnlockedMap === "number" ? parsed.highestUnlockedMap : 0,
    bestWaves: asRecord(parsed.bestWaves) as Record<string, number>,
    firstTimeMilestones: asRecord(parsed.firstTimeMilestones) as Record<string, boolean>,
    firstClears: asRecord(parsed.firstClears) as Record<string, boolean>,
  };
}

// Combines the legacy top-level progress (v4 and earlier) with any per-theme
// buckets already present (v5). Saved buckets win over the legacy fallback so a
// hand-edited save carrying both keeps its explicit theme data.
function mergedThemeProgress(parsed: Record<string, unknown>): Record<string, ThemeProgress> {
  const result: Record<string, ThemeProgress> = { [DEFAULT_THEME_ID]: legacyThemeProgress(parsed) };
  const saved = parsed.themeProgress;
  if (typeof saved === "object" && saved !== null && !Array.isArray(saved)) {
    for (const [themeId, bucket] of Object.entries(saved as Record<string, unknown>)) {
      if (typeof bucket !== "object" || bucket === null) continue;
      result[themeId] = mergeWithDefaults(blankThemeProgress(), bucket);
    }
  }
  return result;
}

// Bare numeric keys ("0", "-1") predate per-world resume state; they resolve to
// the default world's bucket. Explicit "themeId:index" keys pass through.
function migrateActiveWaves(saved: unknown): Record<string, number> {
  const result: Record<string, number> = {};
  if (typeof saved !== "object" || saved === null || Array.isArray(saved)) return result;
  for (const [key, wave] of Object.entries(saved as Record<string, unknown>)) {
    if (typeof wave !== "number") continue;
    result[key.includes(":") ? key : `${DEFAULT_THEME_ID}:${key}`] = wave;
  }
  return result;
}

function stripLegacyProgressFields(shape: PersistStateShape): void {
  const record = shape as unknown as Record<string, unknown>;
  delete record.highestUnlockedMap;
  delete record.bestWaves;
  delete record.firstTimeMilestones;
  delete record.firstClears;
}

// Fills whatever the saved document lacks from the defaults, whichever version wrote it.
// v5 moved the top-level map progress into themeProgress; v6 added baseUnlocks.
function mergeSavedDocument(parsed: Record<string, unknown>): PersistStateShape {
  const defaults = defaultState();
  const result: PersistStateShape = { ...defaults, ...parsed };
  result.difficulty = mergeWithDefaults(defaults.difficulty, parsed.difficulty);
  result.generalAddons = mergeWithDefaults(defaults.generalAddons, parsed.generalAddons);
  result.themeProgress = mergedThemeProgress(parsed);
  result.activeWaves = migrateActiveWaves(parsed.activeWaves);
  stripLegacyProgressFields(result);
  result.runHistory = Array.isArray(parsed.runHistory) ? parsed.runHistory : defaults.runHistory;
  result.unlocked = { ...asRecord(parsed.unlocked) } as Record<string, TowerUnlocks>;
  for (const towerId of Object.keys(defaults.unlocked)) {
    result.unlocked[towerId] = mergeTowerUnlocks(result.unlocked[towerId]);
  }
  result.llmCommanders = fillCommanderTimeouts(parsed.llmCommanders);
  result.baseUnlocks = mergeBaseUnlocks(parsed.baseUnlocks);
  return result;
}

// v7 made Sell Flexibility ONE purchase with two mutually exclusive modes, carried
// entirely by generalAddons.sellActive. Earlier versions tracked two independent
// purchase flags alongside it, so a save holding both (only reachable from the
// build that let the second mode be bought) collapses to the mode in effect and
// hands back the redundant purchase rather than silently voiding it. The flag keys
// are deleted, not just unused: mergeWithDefaults spreads the parsed document over
// the defaults, so they would otherwise ride along in every future save.
function mergeSellPurchases(state: PersistStateShape): void {
  const generalAddons = state.generalAddons as Record<string, unknown>;
  const savedMode = generalAddons.sellActive;
  const purchasesHeld =
    (generalAddons.sellRefundUnlocked === true ? 1 : 0) + (generalAddons.sellDiscountUnlocked === true ? 1 : 0);
  if (savedMode !== "refund" && savedMode !== "discount") {
    // Owned but with no mode recorded (or hand-edited): keep the purchase on Full Refund.
    generalAddons.sellActive = purchasesHeld > 0 ? "refund" : null;
  }
  // A gem total that is not a number is left for repairSavedState to report.
  if (typeof state.gems === "number") {
    state.gems += getGameContent().economy.sellOptionGemCost * Math.max(0, purchasesHeld - 1);
  }
  delete generalAddons.sellRefundUnlocked;
  delete generalAddons.sellDiscountUnlocked;
}

export function migrateToCurrent(parsed: Record<string, unknown>): PersistStateShape {
  const version = parsed.saveVersion ?? 1;
  const result = mergeSavedDocument(parsed);
  if (typeof version === "number" && version < currentSaveVersion) {
    mergeSellPurchases(result);
    result.saveVersion = currentSaveVersion;
  } else if (version !== currentSaveVersion) {
    console.warn(`Unknown save version ${version}, best-effort migrating to current`);
  }
  return result;
}

function keepValidFields<T extends object>(shape: Record<string, ZodType>, defaults: T, saved: unknown): T {
  const result = mergeWithDefaults(defaults, saved);
  for (const [key, schema] of Object.entries(shape)) {
    const field = key as keyof T;
    if (!schema.safeParse(result[field]).success) result[field] = defaults[field];
  }
  return result;
}

function keepValidEntries<T>(saved: unknown, isValid: (value: unknown) => value is T): Record<string, T> {
  const entries = Object.entries(asRecord(saved)).filter((entry): entry is [string, T] => isValid(entry[1]));
  return Object.fromEntries(entries);
}

const isBoolean = (value: unknown): value is boolean => typeof value === "boolean";
const isFiniteNumber = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);

// Replaces only what does not validate, at the smallest unit that still means something:
// one best wave, one add-on, one commander field. Gems and every intact section survive.
function repairSavedState(migrated: PersistStateShape): PersistStateShape {
  const themeProgress: Record<string, ThemeProgress> = {};
  for (const [themeId, saved] of Object.entries(migrated.themeProgress)) {
    themeProgress[themeId] = keepValidFields(ThemeProgressSchema.shape, blankThemeProgress(), {
      ...saved,
      bestWaves: keepValidEntries(saved.bestWaves, isFiniteNumber),
      firstTimeMilestones: keepValidEntries(saved.firstTimeMilestones, isBoolean),
      firstClears: keepValidEntries(saved.firstClears, isBoolean),
    });
  }
  const unlocked = defaultUnlocked();
  for (const towerId of Object.keys(unlocked)) unlocked[towerId] = migrated.unlocked[towerId] ?? blankTower();
  return keepValidFields(PersistStateSchema.shape, defaultState(), {
    ...migrated,
    themeProgress,
    unlocked,
    activeWaves: keepValidEntries(migrated.activeWaves, isFiniteNumber),
    generalAddons: keepValidFields(GeneralAddonsSchema.shape, defaultGeneralAddons(), migrated.generalAddons),
    llmCommanders: migrated.llmCommanders.map((commander) =>
      keepValidFields(LlmCommanderConfigSchema.shape, blankCommander(), commander),
    ),
  });
}

// The next save overwrites storageKey, so the original text is copied before anything can save.
// Shown to the player, so the sentence must not claim a copy that storage refused.
function backUpDamagedSave(rawData: string, problem: string): void {
  let outcome = "A backup copy was kept.";
  try {
    localStorage.setItem(backupStorageKey, rawData);
  } catch {
    outcome = "It could not be backed up.";
  }
  useUiStore().showNotification(`${problem} ${outcome}`, loadNoticeMs);
}

export const usePersistStore = defineStore("persist", {
  state: () => defaultState(),

  getters: {
    difficultyMultiplier: (state) => {
      const tick = state.difficulty?.multiplierTick || 0;
      return tick * 0.25 + 1;
    },
    getLatestRun: (state) =>
      state.runHistory && state.runHistory.length > 0 ? state.runHistory[state.runHistory.length - 1] : null,
  },

  actions: {
    save() {
      try {
        localStorage.setItem(storageKey, JSON.stringify(this.$state));
      } catch {
        const uiStore = useUiStore();
        uiStore.showNotification("Save failed - progress may not be persisted.");
      }
    },

    load() {
      try {
        // Both legacy keys migrate into storageKey; if both are present the
        // later entry (the more recent name) overwrites the earlier migration.
        for (const legacyKey of legacyStorageKeys) {
          const legacyRawData = localStorage.getItem(legacyKey);
          if (legacyRawData) {
            try {
              const parsed = JSON.parse(legacyRawData);
              const migrated = migrateToCurrent(parsed);
              localStorage.setItem(storageKey, JSON.stringify(migrated));
              localStorage.removeItem(legacyKey);
            } catch {
              // Corrupted legacy save - ignore, proceed with fresh load
            }
          }
        }
        const rawData = localStorage.getItem(storageKey);
        if (rawData) {
          try {
            const parsed: unknown = JSON.parse(rawData);
            if (!isRecord(parsed)) throw new Error("The save is not an object");
            const migrated = migrateToCurrent(parsed);
            const validated = PersistStateSchema.safeParse(migrated);
            if (validated.success) {
              this.$state = migrated;
              return;
            }
            console.warn("persist.load replaced damaged fields:", validated.error.message);
            backUpDamagedSave(rawData, "Part of the save was damaged and has been reset.");
            this.$state = repairSavedState(migrated);
            return;
          } catch (error) {
            // Unreadable as a whole. The state already loaded (or the defaults) stays.
            backUpDamagedSave(rawData, "The save could not be read.");
            console.warn("persist.load failed; leaving state unchanged:", error);
            return;
          }
        }
      } catch {
        // Corrupted save - reset
      }
      this.$state = defaultState();
    },

    reset() {
      this.$state = defaultState();
      // Continuing a run of the old profile would pay its gems and map progress into the new one.
      storeRunCheckpoint(null);
      this.save();
    },

    getDifficultyTick(): number {
      return this.difficulty?.multiplierTick || 0;
    },

    setDifficultyTick(tick: number) {
      this.difficulty = { multiplierTick: tick };
      this.save();
    },

    toggleSoundEnabled() {
      this.soundEnabled = !this.soundEnabled;
      this.save();
    },

    ensureThemeProgress(themeId: string): ThemeProgress {
      let progress = this.themeProgress[themeId];
      if (!progress) {
        progress = blankThemeProgress();
        this.themeProgress[themeId] = progress;
      }
      return progress;
    },

    getThemeProgress(themeId: string): ThemeProgress {
      return this.themeProgress[themeId] ?? blankThemeProgress();
    },

    setHighestUnlockedMap(themeId: string, index: number) {
      const progress = this.ensureThemeProgress(themeId);
      progress.highestUnlockedMap = Math.max(0, Math.min(index, getGameContent().maps.levels.length - 1));
      this.save();
    },

    updateBestWave(themeId: string, mapIndex: number, wave: number) {
      const progress = this.ensureThemeProgress(themeId);
      const key = `best_${mapIndex}`;
      const prev = typeof progress.bestWaves[key] === "number" ? progress.bestWaves[key] : 0;
      if (wave > prev) {
        progress.bestWaves[key] = wave;
        this.save();
      }
    },

    maybeUnlockNextMap(themeId: string, mapIndex: number) {
      if (mapIndex >= 0 && mapIndex + 1 < getGameContent().maps.levels.length) {
        const progress = this.ensureThemeProgress(themeId);
        progress.highestUnlockedMap = Math.max(progress.highestUnlockedMap, mapIndex + 1);
        this.save();
      }
    },

    saveActiveWave(themeId: string, mapIndex: number, wave: number) {
      if (!this.activeWaves) this.activeWaves = {};
      this.activeWaves[`${themeId}:${mapIndex}`] = wave;
      this.save();
    },

    clearActiveWave(themeId: string, mapIndex: number) {
      if (this.activeWaves && mapIndex !== undefined) {
        delete this.activeWaves[`${themeId}:${mapIndex}`];
        this.save();
      }
    },

    addRunToHistory(entry: unknown) {
      if (!this.runHistory) this.runHistory = [];
      this.runHistory.push(entry);
      while (this.runHistory.length > 20) this.runHistory.shift();
      this.save();
    },

    markFirstTimeMilestone(themeId: string, mapIndex: number, wave: number) {
      const progress = this.ensureThemeProgress(themeId);
      const key = `${mapIndex}_${wave}`;
      progress.firstTimeMilestones[key] = true;
      this.save();
    },

    hasClaimedMilestone(themeId: string, mapIndex: number, wave: number): boolean {
      const key = `${mapIndex}_${wave}`;
      return !!this.themeProgress[themeId]?.firstTimeMilestones[key];
    },

    markFirstClear(themeId: string, mapIndex: number) {
      const progress = this.ensureThemeProgress(themeId);
      const key = String(mapIndex);
      progress.firstClears[key] = true;
      this.save();
    },

    hasCleared(themeId: string, mapIndex: number): boolean {
      const key = String(mapIndex);
      return !!this.themeProgress[themeId]?.firstClears[key];
    },

    addLlmCommander(config: LlmCommanderConfig): void {
      this.llmCommanders.push(config);
      this.save();
    },

    updateLlmCommander(config: LlmCommanderConfig): void {
      const index = this.llmCommanders.findIndex((entry) => entry.id === config.id);
      if (index !== -1) {
        this.llmCommanders.splice(index, 1, config);
        this.save();
      }
    },

    deleteLlmCommander(id: string): void {
      this.llmCommanders = this.llmCommanders.filter((entry) => entry.id !== id);
      this.save();
    },

    generateCommanderId(): string {
      return generateCommanderId();
    },
  },
});

export type PersistStore = ReturnType<typeof usePersistStore>;
