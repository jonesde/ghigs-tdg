/** @vitest-environment node */
import { beforeEach, describe, expect, it } from "vitest";
import {
  addRunToHistory,
  createDefaultPersistState,
  ensureThemeProgress,
  hasClaimedMilestone,
  hasCleared,
  markFirstClear,
  markFirstTimeMilestone,
  maybeUnlockNextMap,
  type PersistState,
  updateBestWave,
} from "@/sim/PersistState.js";

describe("run progress on the persist state", () => {
  let state: PersistState;

  beforeEach(() => {
    state = createDefaultPersistState();
  });

  describe("updateBestWave", () => {
    it("stores best wave for a map", () => {
      updateBestWave(state, "default", 0, 10);
      expect(state.themeProgress.default!.bestWaves.best_0).toBe(10);
    });

    it("only improves (does not lower) the best wave", () => {
      updateBestWave(state, "default", 0, 10);
      updateBestWave(state, "default", 0, 5);
      expect(state.themeProgress.default!.bestWaves.best_0).toBe(10);
    });

    it("updates when new wave is higher", () => {
      updateBestWave(state, "default", 0, 10);
      updateBestWave(state, "default", 0, 15);
      expect(state.themeProgress.default!.bestWaves.best_0).toBe(15);
    });

    it("handles different maps independently", () => {
      updateBestWave(state, "default", 0, 10);
      updateBestWave(state, "default", 1, 20);
      expect(state.themeProgress.default!.bestWaves.best_0).toBe(10);
      expect(state.themeProgress.default!.bestWaves.best_1).toBe(20);
    });

    it("keeps different worlds independent", () => {
      updateBestWave(state, "default", 0, 10);
      updateBestWave(state, "aftermath", 0, 30);
      expect(state.themeProgress.default!.bestWaves.best_0).toBe(10);
      expect(state.themeProgress.aftermath!.bestWaves.best_0).toBe(30);
    });
  });

  describe("maybeUnlockNextMap", () => {
    it("increments highestUnlockedMap", () => {
      maybeUnlockNextMap(state, "default", 0);
      expect(state.themeProgress.default!.highestUnlockedMap).toBe(1);
    });

    it("does not go beyond map 35", () => {
      ensureThemeProgress(state, "default").highestUnlockedMap = 35;
      maybeUnlockNextMap(state, "default", 35);
      expect(state.themeProgress.default!.highestUnlockedMap).toBe(35);
    });

    it("does not unlock for negative map index", () => {
      maybeUnlockNextMap(state, "default", -1);
      expect(state.themeProgress.default?.highestUnlockedMap ?? 0).toBe(0);
    });

    it("uses Math.max (does not go backward)", () => {
      ensureThemeProgress(state, "default").highestUnlockedMap = 5;
      maybeUnlockNextMap(state, "default", 2);
      expect(state.themeProgress.default!.highestUnlockedMap).toBe(5);
    });

    it("keeps different worlds independent", () => {
      ensureThemeProgress(state, "aftermath").highestUnlockedMap = 10;
      maybeUnlockNextMap(state, "default", 0);
      expect(state.themeProgress.default!.highestUnlockedMap).toBe(1);
      expect(state.themeProgress.aftermath!.highestUnlockedMap).toBe(10);
    });
  });

  describe("first-time milestones", () => {
    it("returns false before marking (not yet claimed)", () => {
      expect(hasClaimedMilestone(state, "default", 0, 15)).toBe(false);
    });

    it("returns true after marking", () => {
      markFirstTimeMilestone(state, "default", 0, 15);
      expect(hasClaimedMilestone(state, "default", 0, 15)).toBe(true);
    });

    it("tracks different maps independently", () => {
      markFirstTimeMilestone(state, "default", 0, 15);
      expect(hasClaimedMilestone(state, "default", 0, 15)).toBe(true);
      expect(hasClaimedMilestone(state, "default", 1, 15)).toBe(false);
    });

    it("tracks different waves independently", () => {
      markFirstTimeMilestone(state, "default", 0, 15);
      expect(hasClaimedMilestone(state, "default", 0, 15)).toBe(true);
      expect(hasClaimedMilestone(state, "default", 0, 30)).toBe(false);
    });

    it("keeps different worlds independent", () => {
      markFirstTimeMilestone(state, "default", 0, 15);
      expect(hasClaimedMilestone(state, "default", 0, 15)).toBe(true);
      expect(hasClaimedMilestone(state, "aftermath", 0, 15)).toBe(false);
    });
  });

  describe("first clears", () => {
    it("returns false before marking (not yet cleared)", () => {
      expect(hasCleared(state, "default", 0)).toBe(false);
    });

    it("returns true after marking", () => {
      markFirstClear(state, "default", 0);
      expect(hasCleared(state, "default", 0)).toBe(true);
    });

    it("tracks different maps independently", () => {
      markFirstClear(state, "default", 0);
      expect(hasCleared(state, "default", 0)).toBe(true);
      expect(hasCleared(state, "default", 1)).toBe(false);
    });

    it("keeps different worlds independent", () => {
      markFirstClear(state, "default", 0);
      expect(hasCleared(state, "default", 0)).toBe(true);
      expect(hasCleared(state, "aftermath", 0)).toBe(false);
    });
  });

  describe("addRunToHistory", () => {
    it("keeps the 20 latest runs", () => {
      for (let wave = 1; wave <= 23; wave++) addRunToHistory(state, { wave });
      expect(state.runHistory).toHaveLength(20);
      expect(state.runHistory[0]).toEqual({ wave: 4 });
      expect(state.runHistory[19]).toEqual({ wave: 23 });
    });
  });
});
