import type { MapsContent } from "@/content/schemas/maps.js";
import type { EnemyVisualMeta, MapThemeData, TowerVisualMeta } from "./index.js";

export interface SimTowerVisual {
  name: string;
  color: string;
  icon: string;
}

export interface SimEnemyVisual {
  name: string;
  color: string;
  shape: string;
}

// The id keys map progress and checkpoints, and maps is the catalog the engine generates from.
// Both have to match the main thread, or the worker plays another map than the one drawn.
export interface SimTheme {
  id: string;
  label: string;
  maps?: MapsContent;
  towers: Record<string, SimTowerVisual>;
  enemies: Record<string, SimEnemyVisual>;
}

// What the simulation worker receives. The art stays on the main thread, so the SVG text of a
// theme, several hundred kilobytes, is not copied to the worker for every run.
export interface SimThemeBundle {
  active: SimTheme | null;
  defaultTowerVisuals: Record<string, SimTowerVisual>;
  defaultEnemyVisuals: Record<string, SimEnemyVisual>;
}

// The same bundle with all art, as the renderers take it.
export interface ThemeBundle {
  active: MapThemeData | null;
  defaultTowerVisuals: Record<string, TowerVisualMeta>;
  defaultEnemyVisuals: Record<string, EnemyVisualMeta>;
}

function simTowerVisuals(visuals: Record<string, TowerVisualMeta>): Record<string, SimTowerVisual> {
  return Object.fromEntries(
    Object.entries(visuals).map(([type, { name, color, icon }]) => [type, { name, color, icon }]),
  );
}

function simEnemyVisuals(visuals: Record<string, EnemyVisualMeta>): Record<string, SimEnemyVisual> {
  return Object.fromEntries(
    Object.entries(visuals).map(([type, { name, color, shape }]) => [type, { name, color, shape }]),
  );
}

function simTheme({ id, label, maps, towers, enemies }: MapThemeData): SimTheme {
  return {
    id,
    label,
    // resolveThemeMaps froze the catalog, so the theme store does not wrap it in a reactive proxy,
    // which postMessage would refuse. The visuals are copied field by field for the same reason.
    ...(maps ? { maps } : {}),
    towers: simTowerVisuals(towers),
    enemies: simEnemyVisuals(enemies),
  };
}

export function buildSimThemeBundle(themeBundle: ThemeBundle): SimThemeBundle {
  return {
    active: themeBundle.active ? simTheme(themeBundle.active) : null,
    defaultTowerVisuals: simTowerVisuals(themeBundle.defaultTowerVisuals),
    defaultEnemyVisuals: simEnemyVisuals(themeBundle.defaultEnemyVisuals),
  };
}
