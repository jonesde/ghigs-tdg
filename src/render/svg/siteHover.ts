import { buildingDetailLines, buildingLabels, packageClickRadiusTiles } from "@/sim/mapSites.js";
import { cacheOpenGold } from "@/sim/runBonuses.js";
import type { MapBuildingSnapshot, MapCacheSnapshot, SupplyDropSnapshot } from "@/sim/SimulationSnapshot.js";
import { SITE_GLYPH_SIZE } from "./types.js";

// Half of the glyph box MapSiteLayer draws, plus one world unit of grace.
const BUILDING_HOVER_HALF = SITE_GLYPH_SIZE / 2 + 1;

export type SiteHoverKind = "drop" | "cache" | "building";

export interface SiteHoverRef {
  kind: SiteHoverKind;
  id: number;
}

export interface SiteHoverText {
  title: string;
  lines: string[];
}

export interface SiteHoverSites {
  drops: readonly SupplyDropSnapshot[];
  caches: readonly MapCacheSnapshot[];
  buildings: readonly MapBuildingSnapshot[];
}

// Hit test for the custom site tooltip. Packages use the same radius as the
// click test, so hover and press always agree on which site they mean; a
// building glyph is only reached when no package is under the pointer.
export function siteHoverAt(
  sites: SiteHoverSites,
  tileSize: number,
  worldX: number,
  worldY: number,
): SiteHoverRef | null {
  const radius = tileSize * packageClickRadiusTiles;
  const radiusSquared = radius * radius;
  let bestDistance = radiusSquared;
  let best: SiteHoverRef | null = null;
  const consider = (kind: SiteHoverKind, id: number, siteX: number, siteY: number): void => {
    const deltaX = siteX - worldX;
    const deltaY = siteY - worldY;
    const distance = deltaX * deltaX + deltaY * deltaY;
    if (distance > bestDistance) return;
    bestDistance = distance;
    best = { kind, id };
  };
  for (const drop of sites.drops) consider("drop", drop.id, drop.worldX, drop.worldY);
  for (const cache of sites.caches) consider("cache", cache.id, cache.worldX, cache.worldY);
  if (best) return best;
  for (const building of sites.buildings) {
    if (Math.abs(building.worldX - worldX) > BUILDING_HOVER_HALF) continue;
    if (Math.abs(building.worldY - worldY) > BUILDING_HOVER_HALF) continue;
    return { kind: "building", id: building.id };
  }
  return null;
}

// Tile-based counterpart of siteHoverAt: the highlighted build tile moves by
// keyboard without a pointer event, so the tooltip keys off the tile it sits
// on. Placement keeps at most one site per tile (buildings and caches on
// terrain, drops on path), so the first match is the answer.
export function siteHoverAtTile(sites: SiteHoverSites, tileX: number, tileY: number): SiteHoverRef | null {
  for (const building of sites.buildings) {
    if (building.tileX === tileX && building.tileY === tileY) return { kind: "building", id: building.id };
  }
  for (const cache of sites.caches) {
    if (cache.tileX === tileX && cache.tileY === tileY) return { kind: "cache", id: cache.id };
  }
  for (const drop of sites.drops) {
    if (drop.tileX === tileX && drop.tileY === tileY) return { kind: "drop", id: drop.id };
  }
  return null;
}

// Copy for the hovered site, or null when it has been claimed or consumed since
// the pointer arrived, which is how the tooltip hides without extra bookkeeping.
export function siteHoverText(ref: SiteHoverRef, sites: SiteHoverSites, currentWave: number): SiteHoverText | null {
  if (ref.kind === "drop") {
    const drop = sites.drops.find((site) => site.id === ref.id);
    if (!drop) return null;
    return { title: "Boss package", lines: ["Left by a boss on death.", "Click to claim one of three bonus cards."] };
  }
  if (ref.kind === "cache") {
    const cache = sites.caches.find((site) => site.id === ref.id);
    if (!cache) return null;
    if (cache.hp <= 0) {
      return { title: "Cache — broken open", lines: ["Click to claim a card for free."] };
    }
    if (cache.unlocked) {
      return { title: "Cache — unlocked", lines: ["Fee already paid.", "Click to claim one of three bonus cards."] };
    }
    return {
      title: `Cache ${Math.ceil(cache.hp)}/${Math.ceil(cache.maxHp)}`,
      lines: [`Unlock for ${cacheOpenGold(currentWave)} gold`, "or break it open with tower fire (free)."],
    };
  }
  const building = sites.buildings.find((site) => site.id === ref.id);
  if (!building) return null;
  return { title: buildingLabels[building.kind], lines: buildingDetailLines(building.kind, building.active) };
}
