import type { Router } from "vue-router";
import type { MapStyle, MapsContent } from "@/content/schemas/maps.js";
import { customProgressiveMapIndex, customRandomMapIndex } from "@/sim/GameRunState.js";
import { type GeneratedMap, generateRandomMap } from "@/sim/grid/Map.js";
import {
  generateProgressiveMap,
  isSameProgressiveConfig,
  progressiveConfigFromMap,
  resolveGeneratedMap,
} from "@/sim/grid/ProgressiveMap.js";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { dropUnusableCheckpoint } from "@/stores/runCheckpointStorage.js";
import { useUiStore } from "@/stores/ui.js";

interface RandomMapParams {
  width: number;
  height: number;
  level: number;
  style: MapStyle;
  regionId: number;
  seed: number;
}

// The seeded start for a progressive board: the worker replays the saved stamps and
// ships the grown layout back.
function checkpointMap(checkpoint: RunCheckpoint, maps: MapsContent | undefined): GeneratedMap {
  if (checkpoint.mapIndex === customRandomMapIndex) {
    const params = checkpoint.randomMapParams as unknown as RandomMapParams;
    return generateRandomMap(
      params.width,
      params.height,
      params.style,
      params.regionId,
      params.level,
      params.seed,
      maps,
    );
  }
  if (checkpoint.mapIndex === customProgressiveMapIndex) return generateProgressiveMap(checkpoint.progressive!.config);
  const mapData = resolveGeneratedMap(checkpoint.mapIndex, maps);
  const boardConfig = progressiveConfigFromMap(mapData);
  const savedConfig = checkpoint.progressive?.config ?? null;
  const sameBoard =
    boardConfig && savedConfig ? isSameProgressiveConfig(boardConfig, savedConfig) : boardConfig === savedConfig;
  // The worker would refuse the stamps and start a new run in place of the saved one.
  if (!sameBoard) throw new Error("The saved run was played on another board than this map has now");
  return mapData;
}

// Starts the game screen on a checkpoint's map in its world. The checkpoint itself
// rides the worker's init message (gameStore.pendingCheckpoint), so the map is
// generated exactly as a fresh start would generate it. Nothing is changed when it
// returns false: "worldUnavailable" keeps the save for another try, since a failed
// download says nothing about the save, and "unusable" has dropped it.
export async function resumeCheckpointRun(
  checkpoint: RunCheckpoint,
  router: Router,
): Promise<"started" | "worldUnavailable" | "unusable"> {
  const gameStore = useGameStore();
  const persistStore = usePersistStore();
  const themeStore = useMapThemeStore();
  await themeStore.loadActive(checkpoint.themeId).catch((error) => console.error("Failed to load world:", error));
  // The map and the gem buckets both come from the active world, so another world must not stand in.
  if (themeStore.activeTheme?.id !== checkpoint.themeId) {
    useUiStore().showNotification("The saved run's world could not be loaded. The run is still saved.");
    return "worldUnavailable";
  }
  let mapData: GeneratedMap;
  try {
    mapData = checkpointMap(checkpoint, themeStore.resolvedMaps);
  } catch (error) {
    console.error("The saved run's map could not be generated:", error);
    dropUnusableCheckpoint();
    return "unusable";
  }
  persistStore.lastSelectedThemeId = checkpoint.themeId;
  // Gem and enemy multipliers follow the difficulty the run was played at.
  persistStore.setDifficultyTick(checkpoint.difficultyTick);
  // Changing the sell mode is free, but not within a run: its towers were built at that mode's
  // price. A purchase refunded since then stays refunded, and the run can only buy the same again.
  const { generalAddons } = persistStore;
  if (checkpoint.sellMode && generalAddons.sellActive) generalAddons.sellActive = checkpoint.sellMode;
  gameStore.resetToMenu();
  gameStore.initMap(checkpoint.mapIndex, mapData, null);
  if (checkpoint.mapIndex === customRandomMapIndex) gameStore.randomMapParams = checkpoint.randomMapParams;
  gameStore.pendingCheckpoint = checkpoint;
  // The skill tree can open before the first snapshot brings this.
  gameStore.runSellMode = checkpoint.sellMode ?? null;
  await router.push("/game");
  return "started";
}
