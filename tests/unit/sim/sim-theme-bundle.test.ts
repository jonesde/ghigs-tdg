/** @vitest-environment node */
import { describe, expect, it } from "vitest";
import { reactive } from "vue";
import { resolveThemeMaps } from "@/content/themeMaps.js";
import aftermathRaw from "@/render/themes/data/the-aftermath.json";
import type { MapThemeData } from "@/render/themes/index.js";
import { buildSimThemeBundle, type SimThemeBundle, type ThemeBundle } from "@/render/themes/simThemeBundle.js";
import { GameEngine } from "@/sim/GameEngine.js";
import { getMap } from "@/sim/grid/Map.js";
import { createTestPersistState, MockHostBindings } from "../../helpers/mock-stores";
import { buildBasic } from "../../helpers/simFixtures";

const progressiveMapIndex = 36;

// The names, colors, and map catalog of the full theme do not depend on how its art is normalized.
const theme = { ...aftermathRaw, maps: resolveThemeMaps(aftermathRaw.maps as never) } as unknown as MapThemeData;
const fullBundle: ThemeBundle = {
  active: theme,
  defaultTowerVisuals: theme.towers,
  defaultEnemyVisuals: theme.enemies,
};
// The theme store hands out reactive proxies, and postMessage clones what it sends.
const workerBundle: SimThemeBundle = structuredClone(buildSimThemeBundle(reactive(fullBundle)));

function engineWith(themeBundle: SimThemeBundle, mapIndex: number): GameEngine {
  const engine = new GameEngine(createTestPersistState(), themeBundle, new MockHostBindings(), mapIndex);
  engine.loadMap(mapIndex);
  return engine;
}

describe("the theme bundle of the simulation worker", () => {
  it.each([0, 17, 35, progressiveMapIndex])("builds the same Aftermath map %i as the full theme", (mapIndex) => {
    const fromFullTheme = engineWith(fullBundle, mapIndex);
    const fromWorkerBundle = engineWith(workerBundle, mapIndex);
    const withoutTheme = engineWith({ active: null, defaultTowerVisuals: {}, defaultEnemyVisuals: {} }, mapIndex);
    expect(fromWorkerBundle.runState.map).toEqual(fromFullTheme.runState.map);
    expect(fromWorkerBundle.mapBuildings).toEqual(fromFullTheme.mapBuildings);
    expect(fromWorkerBundle.mapCaches).toEqual(fromFullTheme.mapCaches);
    expect(fromWorkerBundle.themeId).toBe("the-aftermath");
    expect(fromWorkerBundle.runState.map!.seed).not.toBe(withoutTheme.runState.map!.seed);
    if (mapIndex < progressiveMapIndex) {
      expect(fromWorkerBundle.runState.map).toEqual(getMap(mapIndex, theme.maps));
    }
    for (const engine of [fromFullTheme, fromWorkerBundle, withoutTheme]) engine.dispose();
  });

  it("builds the same custom map as the full theme", () => {
    const customMaps = [fullBundle, workerBundle].map((themeBundle) => {
      const engine = engineWith(themeBundle, 0);
      engine.loadRandomMap(24, 16, 5, "canyon", 1, 987);
      const { map } = engine.runState;
      engine.dispose();
      return map;
    });
    expect(customMaps[1]).toEqual(customMaps[0]);
  });

  it("names and colors towers and enemies as the full theme does", () => {
    const engine = engineWith(workerBundle, 0);
    const tower = buildBasic(engine);
    const enemy = engine.enemyManager!.spawn("jet", 1, 0, 1)!;
    const { name, color, icon } = theme.towers.basic!;
    expect(tower).toMatchObject({ name, color, icon });
    expect(enemy).toMatchObject({ color: theme.enemies.jet!.color, shape: theme.enemies.jet!.shape });
    engine.dispose();
  });

  it("carries no art", () => {
    expect(JSON.stringify(fullBundle)).toContain("<svg");
    expect(JSON.stringify(workerBundle)).not.toContain("<");
    expect(Object.keys(workerBundle.active!).sort()).toEqual(["enemies", "id", "label", "maps", "towers"]);
  });
});
