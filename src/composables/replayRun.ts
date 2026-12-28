import type { Router } from "vue-router";
import { notifyWorldUnavailable } from "@/composables/selectedWorld.js";
import type { RunHistoryEntry } from "@/content/schemas/runHistory.js";
import { DEFAULT_THEME_ID } from "@/content/themeIds.js";
import { customProgressiveMapIndex, customRandomMapIndex } from "@/sim/GameRunState.js";
import { generateRandomMap } from "@/sim/grid/Map.js";
import { generateProgressiveMap, isCatalogMapIndex, resolveGeneratedMap } from "@/sim/grid/ProgressiveMap.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { useUiStore } from "@/stores/ui.js";

// A custom board exists only as its parameters, which older versions did not all store, and a
// catalog map only while its world still has it.
export function canReplayRun(entry: RunHistoryEntry): boolean {
  if (entry.mapIndex === customRandomMapIndex) return entry.randomMapParams !== undefined;
  if (entry.mapIndex === customProgressiveMapIndex) return entry.progressiveMapParams !== undefined;
  const themeStore = useMapThemeStore();
  const theme = themeStore.loadedThemes[entry.themeId ?? DEFAULT_THEME_ID] ?? themeStore.defaultTheme;
  return isCatalogMapIndex(entry.mapIndex, theme?.maps);
}

export async function replayRun(entry: RunHistoryEntry, router: Router): Promise<void> {
  if (!canReplayRun(entry)) return;
  const gameStore = useGameStore();
  const persistStore = usePersistStore();
  const themeStore = useMapThemeStore();

  // Runs remember the world they took place in (save v5); pre-v5 entries fall
  // back to the default world. Resolve that theme before generating the map so
  // both sides of the worker boundary use the same catalog, and switch the
  // selected world so the replay's visuals match the original run.
  const themeId = entry.themeId ?? DEFAULT_THEME_ID;
  await themeStore.loadActive(themeId).catch((error) => console.error("Failed to load world:", error));
  if (themeStore.activeTheme?.id !== themeId) {
    notifyWorldUnavailable();
    return;
  }
  // The world's own catalog is known only now that it is loaded.
  if (!canReplayRun(entry)) {
    useUiStore().showNotification("This map is no longer part of its world.");
    return;
  }
  persistStore.lastSelectedThemeId = themeId;
  persistStore.save();
  gameStore.resetToMenu();
  const maps = themeStore.resolvedMaps;

  const randomParams = entry.randomMapParams;
  gameStore.mapIndex = entry.mapIndex;
  if (entry.mapIndex === customRandomMapIndex && randomParams) {
    const { width, height, style, regionId, level, seed } = randomParams;
    gameStore.map = generateRandomMap(width, height, style, regionId, level, seed, maps);
    gameStore.randomMapParams = randomParams;
  } else if (entry.mapIndex === customProgressiveMapIndex && entry.progressiveMapParams) {
    gameStore.map = generateProgressiveMap(entry.progressiveMapParams);
  } else {
    gameStore.map = resolveGeneratedMap(entry.mapIndex, maps);
  }
  router.push("/game");
}
