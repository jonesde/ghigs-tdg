import { describe, expect, it } from "vitest";
import { MapSiteLayer, siteGlyphMarkup } from "@/render/svg/MapSiteLayer.js";
import type { SiteArtMeta } from "@/render/themes/index.js";
import { buildingColors, buildingIcons, buildingLabels, cacheIcon } from "@/sim/mapSites.js";
import type { BonusOffer } from "@/sim/runBonuses.js";
import { cacheOpenGold } from "@/sim/runBonuses.js";
import type { MapCacheSnapshot, SupplyDropSnapshot } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { createTestEngine } from "../helpers/engine-snapshot.js";

const SVG_NS = "http://www.w3.org/2000/svg";

function siteArt(): SiteArtMeta {
  return {
    buildings: {
      armory: '<svg viewBox="0 0 36 36"><rect id="art-armory"/></svg>',
      magazine: '<svg viewBox="0 0 36 36"><rect id="art-magazine"/></svg>',
      beacon: '<svg viewBox="0 0 36 36"><rect id="art-beacon"/></svg>',
      foundry: '<svg viewBox="0 0 36 36"><rect id="art-foundry"/></svg>',
      clocktower: '<svg viewBox="0 0 36 36"><rect id="art-clocktower"/></svg>',
      aviary: '<svg viewBox="0 0 36 36"><rect id="art-aviary"/></svg>',
    },
    caches: {
      sealed: '<svg viewBox="0 0 36 36"><rect id="art-sealed"/></svg>',
      unlocked: '<svg viewBox="0 0 36 36"><rect id="art-unlocked"/></svg>',
      broken: '<svg viewBox="0 0 36 36"><rect id="art-broken"/></svg>',
    },
    supplyDrop: '<svg viewBox="0 0 36 36"><rect id="art-drop"/></svg>',
  };
}

function makeLayer(siteArtMeta: SiteArtMeta | null = null): {
  layer: MapSiteLayer;
  group: SVGGElement;
  readMarkup: () => string;
  writeCounts: () => { sites: number; overlay: number };
} {
  const layer = new MapSiteLayer();
  const group = document.createElementNS(SVG_NS, "g");
  layer.init(group, siteArtMeta);
  // The site glyphs and the moving overlay each own one child group.
  const recorders = Array.from(group.children, (child) => {
    const recorder = { markup: "", writes: 0 };
    Object.defineProperty(child, "innerHTML", {
      configurable: true,
      get: () => recorder.markup,
      set: (value: string) => {
        recorder.markup = value;
        recorder.writes++;
      },
    });
    return recorder;
  });
  return {
    layer,
    group,
    readMarkup: () => recorders.map((recorder) => recorder.markup).join(""),
    writeCounts: () => ({ sites: recorders[0]!.writes, overlay: recorders[1]!.writes }),
  };
}

function engineWithSites(): ReturnType<typeof createTestEngine> {
  const engine = createTestEngine();
  if (!engine.grid) throw new Error("no grid");
  const dropBoss = engine.enemyManager?.spawn("boss", 1, 0, 10);
  if (!dropBoss) throw new Error("no boss");
  engine.onEnemyKill(dropBoss);
  if (engine.supplyDrops.length === 0) throw new Error("no supply drop");
  if (engine.mapCaches.length === 0) throw new Error("no cache");
  if (engine.mapBuildings.length === 0) throw new Error("no building");
  return engine;
}

describe("map site layer", () => {
  it("builds site glyphs and boss rings once, and rewrites the layer only when they change", () => {
    const engine = engineWithSites();
    const auraBoss = engine.enemyManager?.spawn("boss", 1, 0, 10);
    if (!auraBoss) throw new Error("no boss");
    auraBoss.bossAbility = "speedAura";

    const { layer, group, readMarkup, writeCounts } = makeLayer();
    const snapshot = buildSnapshot(engine, 0);
    layer.sync(snapshot);
    expect(writeCounts()).toEqual({ sites: 1, overlay: 1 });
    const first = readMarkup();
    expect(first).toContain('aria-label="Boss package');
    expect(first).toContain('class="site-pulse"');
    expect(first).toContain('aria-label="Cache ');
    expect(first).toContain(`unlock for ${cacheOpenGold(snapshot.meta.currentWave)} gold`);
    expect(first).toContain('stroke="#c98aff"');
    expect(first.indexOf('class="site-pulse"')).toBeLessThan(first.indexOf('stroke="#c98aff"'));
    // Icon characters, so a cache and each building kind read without color.
    expect(first).toContain(`>${cacheIcon}</text>`);
    for (const building of snapshot.meta.mapBuildings ?? []) {
      expect(first).toContain(`aria-label="${buildingLabels[building.kind]}:`);
      expect(first).toContain(`>${buildingIcons[building.kind]}</text>`);
      expect(first).toContain(`fill="${buildingColors[building.kind]}"`);
    }
    expect(first).not.toContain("<title>");

    layer.sync(buildSnapshot(engine, 1));
    expect(writeCounts()).toEqual({ sites: 1, overlay: 1 });

    const changed = buildSnapshot(engine, 2);
    const cache = changed.meta.mapCaches?.[0];
    if (!cache) throw new Error("no cache");
    changed.meta.currentWave = 7;
    cache.hp = Math.max(1, cache.hp - 1);
    layer.sync(changed);
    expect(writeCounts()).toEqual({ sites: 2, overlay: 1 });
    const updated = readMarkup();
    expect(updated).toContain(`unlock for ${cacheOpenGold(7)} gold`);
    expect(updated).toContain(`Cache ${Math.ceil(cache.hp)}/`);
    expect(updated).toContain('fill="#d0d0d0"');
    expect(updated).toContain('stroke="#c98aff"');

    // Unlocking without touching hp changes the label, so it has to rewrite too.
    cache.unlocked = true;
    layer.sync(changed);
    expect(writeCounts()).toEqual({ sites: 3, overlay: 1 });
    expect(readMarkup()).toContain("Cache unlocked");

    layer.dispose();
    expect(group.childNodes).toHaveLength(0);
  });

  it("keeps the pulse node, and so its CSS animation, while a boss aura moves", () => {
    const engine = engineWithSites();
    const auraBoss = engine.enemyManager!.spawn("boss", 1, 0, 10)!;
    auraBoss.bossAbility = "speedAura";
    const layer = new MapSiteLayer();
    const group = document.createElementNS(SVG_NS, "g");
    layer.init(group, null);
    layer.sync(buildSnapshot(engine, 0));
    const pulse = group.querySelector(".site-pulse");
    const ringMarkup = () => group.querySelector('[stroke="#c98aff"]')!.outerHTML;
    const firstRing = ringMarkup();
    expect(pulse).not.toBeNull();

    auraBoss.x += 5;
    layer.sync(buildSnapshot(engine, 1));
    expect(ringMarkup()).not.toBe(firstRing);
    expect(group.querySelector(".site-pulse")).toBe(pulse);
  });

  it("draws theme site art as 30-unit symbol references instead of rects and icon text", () => {
    const engine = engineWithSites();
    const { layer, readMarkup } = makeLayer(siteArt());
    const snapshot = buildSnapshot(engine, 0);
    layer.sync(snapshot);
    const markup = readMarkup();

    const cache = snapshot.meta.mapCaches?.[0];
    if (!cache) throw new Error("no cache");
    expect(markup).toContain(
      `<use href="#site-cache-sealed" x="${cache.worldX - 15}" y="${cache.worldY - 15}" ` +
        `width="30" height="30" aria-label="Cache `,
    );
    for (const building of snapshot.meta.mapBuildings ?? []) {
      expect(markup).toContain(`<use href="#site-building-${building.kind}"`);
      expect(markup).toContain(`aria-label="${buildingLabels[building.kind]}:`);
    }
    expect(markup).toContain('<use href="#site-supply-drop"');
    // The pulse ring stays a stroked element of its own: its CSS animation
    // targets stroke paint, and it must survive the art swap.
    expect(markup).toContain('<polygon points="');
    expect(markup).toContain('class="site-pulse"');
    expect(markup).not.toContain("</text>");
    for (const building of snapshot.meta.mapBuildings ?? []) {
      expect(markup).not.toContain(`fill="${buildingColors[building.kind]}"`);
    }
  });

  it("swaps the cache symbol with the cache state", () => {
    const engine = engineWithSites();
    const { layer, readMarkup } = makeLayer(siteArt());
    const snapshot = buildSnapshot(engine, 0);
    const cache = snapshot.meta.mapCaches?.[0];
    if (!cache) throw new Error("no cache");
    layer.sync(snapshot);
    expect(readMarkup()).toContain("#site-cache-sealed");

    cache.unlocked = true;
    layer.sync(snapshot);
    expect(readMarkup()).toContain("#site-cache-unlocked");

    cache.hp = 0;
    layer.sync(snapshot);
    expect(readMarkup()).toContain("#site-cache-broken");
  });

  it("pulses a cache that tower fire has broken open, and only that cache", () => {
    const engine = engineWithSites();
    const { layer, readMarkup } = makeLayer();
    const snapshot = buildSnapshot(engine, 0);
    const cache = snapshot.meta.mapCaches?.[0];
    if (!cache) throw new Error("no cache");
    const pulseCount = () => readMarkup().split('class="site-pulse"').length - 1;

    layer.sync(snapshot);
    // One halo: the boss package. A sealed cache is not claimable yet.
    expect(pulseCount()).toBe(1);

    cache.hp = 0;
    layer.sync(snapshot);
    expect(pulseCount()).toBe(2);
    const broken = cache.worldX;
    const brokenY = cache.worldY;
    expect(readMarkup()).toContain(
      `<rect x="${broken - 18}" y="${brokenY - 18}" width="36" height="36" fill="none" class="site-pulse"`,
    );
    expect(readMarkup()).toContain("Broken cache — click to claim a card for free");
  });
});

describe("siteGlyphMarkup", () => {
  const offer: BonusOffer = ["smallPurse", "largePurse", "sharpened"];
  const drop: SupplyDropSnapshot = { id: 1, tileX: 2, tileY: 3, worldX: 90, worldY: 126, offer };
  const cache: MapCacheSnapshot = {
    id: 4,
    tileX: 1,
    tileY: 1,
    worldX: 54,
    worldY: 54,
    hp: 40,
    maxHp: 40,
    offer,
    unlocked: false,
  };
  const building = { id: 7, tileX: 5, tileY: 6, worldX: 198, worldY: 234, kind: "beacon" as const, active: true };
  const unpoweredBuilding = { ...building, active: false };

  it("renders the same markup with or without theme site art", () => {
    const withArt = siteGlyphMarkup([drop], [cache], [building], 3, siteArt());
    const withoutArt = siteGlyphMarkup([drop], [cache], [building], 3, null);

    expect(withArt).toContain('<use href="#site-supply-drop" x="75" y="111" width="30" height="30"');
    expect(withArt).toContain('<use href="#site-building-beacon" x="183" y="219"');
    expect(withoutArt).toContain("<polygon points=");
    expect(withoutArt).toContain(`>${cacheIcon}</text>`);
    expect(withoutArt).toContain(`>${buildingIcons.beacon}</text>`);
    for (const markup of [withArt, withoutArt]) {
      expect(markup).toContain('aria-label="Boss package');
      expect(markup).toContain('aria-label="Beacon: Adjacent towers have');
      expect(markup).toContain("Cache 40/40");
      expect(markup).not.toContain("saturate(");
    }
  });

  it("draws an unpowered building pale but clearly visible on both the art and procedural paths", () => {
    const paleGroup = '<g opacity="0.75" style="filter: saturate(0.3)">';
    const withArt = siteGlyphMarkup([], [], [unpoweredBuilding], 3, siteArt());
    expect(withArt).toContain(`${paleGroup}<use href="#site-building-beacon" x="183" y="219"`);
    expect(withArt).toContain("</use></g>");

    const withoutArt = siteGlyphMarkup([], [], [unpoweredBuilding], 3, null);
    expect(withoutArt).toContain(
      `${paleGroup}<rect x="183" y="219" width="30" height="30" fill="${buildingColors.beacon}"`,
    );
    expect(withoutArt).toContain(`>${buildingIcons.beacon}</text></g>`);

    for (const markup of [withArt, withoutArt]) {
      expect(markup).toContain("Inactive — no tower beside it.");
      // Exactly one glyph, so the wrapper is not double-applied.
      expect(markup.match(/saturate\(/g)).toHaveLength(1);
    }
  });

  it("keeps the bar of a damaged cache inside its tile, above the box", () => {
    const damaged = siteGlyphMarkup([], [{ ...cache, hp: 20 }], [], 3, siteArt());
    // Half of the 30-unit width; the tile's top edge is at y 36.
    expect(damaged).toContain('<rect x="39" y="37" width="15" height="2" fill="#d0d0d0"/>');
    expect(siteGlyphMarkup([], [cache], [], 3, siteArt())).not.toContain("#d0d0d0");
  });
});
