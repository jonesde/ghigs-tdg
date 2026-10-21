import type { Router } from "vue-router";
import { customProgressiveMapIndex, customRandomMapIndex } from "@/sim/GameRunState.js";
import { generateRandomMap } from "@/sim/grid/Map.js";
import { generateProgressiveMap, resolveGeneratedMap } from "@/sim/grid/ProgressiveMap.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";

interface RandomMapParams {
  width: number;
  height: number;
  level: number;
  style: string;
  regionId: number;
  seed: number;
}

// Starts the game screen on a checkpoint's map in its world. The checkpoint itself
// rides the worker's init message (gameStore.pendingCheckpoint), so the map is
// generated exactly as a fresh start would generate it.
export async function resumeCheckpointRun(checkpoint: RunCheckpoint, router: Router): Promise<boolean> {
  const gameStore = useGameStore();
  const persistStore = usePersistStore();
  const themeStore = useMapThemeStore();
  if (persistStore.lastSelectedThemeId !== checkpoint.themeId) {
    persistStore.lastSelectedThemeId = checkpoint.themeId;
    persistStore.save();
  }
  // Gem and enemy multipliers follow the difficulty the run was played at.
  persistStore.setDifficultyTick(checkpoint.difficultyTick);
  await themeStore.ensureActiveTheme();
  gameStore.resetToMenu();
  if (checkpoint.mapIndex === customRandomMapIndex) {
    const params = checkpoint.randomMapParams as RandomMapParams | null;
    if (!params) return false;
    const mapData = generateRandomMap(
      params.width,
      params.height,
      params.style,
      params.regionId,
      params.level,
      params.seed,
      themeStore.resolvedMaps,
    );
    gameStore.initMap(customRandomMapIndex, mapData, null);
    gameStore.randomMapParams = params as unknown as Record<string, unknown>;
  } else if (checkpoint.mapIndex === customProgressiveMapIndex) {
    // The seeded start: the worker replays the saved stamps and ships the grown layout back.
    if (!checkpoint.progressive) return false;
    gameStore.initMap(customProgressiveMapIndex, generateProgressiveMap(checkpoint.progressive.config), null);
  } else if (checkpoint.mapIndex >= 0) {
    gameStore.initMap(checkpoint.mapIndex, resolveGeneratedMap(checkpoint.mapIndex, themeStore.resolvedMaps), null);
  } else {
    return false;
  }
  gameStore.pendingCheckpoint = checkpoint;
  await router.push("/game");
  return true;
}
