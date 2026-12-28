import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Router } from "vue-router";
import { resumeCheckpointRun } from "@/composables/resumeRun.js";
import { getGameContent } from "@/content/gameContent.js";
import { MAP_THEME_LOADERS } from "@/render/themes/index.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { loadRunCheckpoint, storeRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { useUiStore } from "@/stores/ui.js";
import { mockDefaultTheme } from "../../helpers/mock-stores";
import { campaignCheckpoint, progressiveCheckpoint } from "../../helpers/run-checkpoints";

describe("resumeCheckpointRun", () => {
  const checkpoint = { ...campaignCheckpoint(), difficultyTick: 3 };
  const push = vi.fn(async () => undefined);
  const router = { push } as unknown as Router;

  beforeEach(() => {
    localStorage.clear();
    push.mockClear();
    setActivePinia(createPinia());
    const themeStore = useMapThemeStore();
    themeStore.defaultTheme = mockDefaultTheme;
    themeStore.activeTheme = mockDefaultTheme;
    vi.spyOn(console, "error").mockImplementation(() => {});
  });

  it("starts the game screen with the checkpoint's map, world, and difficulty", async () => {
    expect(await resumeCheckpointRun(checkpoint, router)).toBe("started");
    expect(push).toHaveBeenCalledWith("/game");
    expect(useGameStore().mapIndex).toBe(checkpoint.mapIndex);
    expect(useGameStore().map).not.toBeNull();
    expect(usePersistStore().difficulty.multiplierTick).toBe(3);
    expect(useGameStore().takePendingCheckpoint()).toEqual(checkpoint);
  });

  it("goes on with the sell mode the run was played with, unless the purchase was refunded", async () => {
    const sellModeAfterResume = async (savedMode: "discount" | null, ownedMode: string | null) => {
      const { generalAddons } = usePersistStore();
      generalAddons.sellActive = ownedMode;
      await resumeCheckpointRun({ ...checkpoint, ...(savedMode && { sellMode: savedMode }) }, router);
      return generalAddons.sellActive;
    };
    expect(await sellModeAfterResume("discount", "refund")).toBe("discount");
    expect(await sellModeAfterResume("discount", null)).toBeNull();
    expect(await sellModeAfterResume(null, "refund")).toBe("refund");
  });

  it("keeps the save and starts nothing when the checkpoint's world does not load", async () => {
    const aftermathRun = { ...checkpoint, themeId: "the-aftermath" };
    storeRunCheckpoint(aftermathRun);
    vi.spyOn(MAP_THEME_LOADERS["the-aftermath"]!, "load").mockRejectedValue(new Error("offline"));
    expect(await resumeCheckpointRun(aftermathRun, router)).toBe("worldUnavailable");
    vi.restoreAllMocks();
    expect(push).not.toHaveBeenCalled();
    expect(useGameStore().map).toBeNull();
    expect(useGameStore().pendingCheckpoint).toBeNull();
    expect(usePersistStore().lastSelectedThemeId).toBe("default");
    expect(usePersistStore().difficulty.multiplierTick).toBe(0);
    expect(loadRunCheckpoint()).toEqual(aftermathRun);
    expect(useUiStore().notification?.message).toContain("still saved");
  });

  it("drops a checkpoint whose map no longer exists", async () => {
    const missingMap = { ...checkpoint, mapIndex: getGameContent().maps.levels.length + 1000 };
    storeRunCheckpoint(missingMap);
    expect(await resumeCheckpointRun(missingMap, router)).toBe("unusable");
    expect(push).not.toHaveBeenCalled();
    expect(loadRunCheckpoint()).toBeNull();
  });

  it("starts a progressive run whose board is still the map's, and drops one whose board changed", async () => {
    const progressiveRun = progressiveCheckpoint();
    const board = progressiveRun.progressive!;
    expect(await resumeCheckpointRun(progressiveRun, router)).toBe("started");

    push.mockClear();
    const { progressive: _progressive, ...laneRun } = progressiveRun;
    for (const changed of [
      { ...progressiveRun, progressive: { ...board, config: { ...board.config, seed: board.config.seed + 1 } } },
      { ...checkpoint, progressive: board },
      laneRun,
    ]) {
      storeRunCheckpoint(changed);
      useUiStore().hideNotification();
      expect(await resumeCheckpointRun(changed, router)).toBe("unusable");
      expect(push).not.toHaveBeenCalled();
      expect(loadRunCheckpoint()).toBeNull();
      expect(useUiStore().notification?.message).toContain("was removed");
    }
  });

  it("does not hand a checkpoint left by a refused navigation to the next run", async () => {
    const gameStore = useGameStore();
    await resumeCheckpointRun(checkpoint, router);
    const map = gameStore.map!;
    gameStore.resetToMenu();
    expect(gameStore.takePendingCheckpoint()).toBeNull();

    await resumeCheckpointRun(checkpoint, router);
    gameStore.initMap(1, map, null);
    expect(gameStore.takePendingCheckpoint()).toBeNull();
  });
});
