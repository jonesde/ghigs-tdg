import { statSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it, vi } from "vitest";
import type { MapsContent } from "@/content/schemas/maps.js";
import { RawMapThemeSchema } from "@/content/schemas/theme.js";
import { groundMarkup } from "@/render/svg/groundMarkup.js";
import { useSvgStaticContent } from "@/render/svg/useSvgStaticContent.js";
import chrithmathTheme from "@/render/themes/data/chrithmath.json";
import defaultTheme from "@/render/themes/data/default-map-theme.json";
import aftermathTheme from "@/render/themes/data/the-aftermath.json";
import { hexChannels, mixHexColors } from "@/render/themes/hexColor.js";
import {
  DEFAULT_THEME_ID,
  MAP_THEME_LOADERS,
  MAP_THEME_MANIFEST,
  type MapThemeData,
  type RegionGroundMeta,
  TILE_KINDS,
} from "@/render/themes/index.js";
import { normalizeThemeImages } from "@/render/themes/normalize.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { createTestMapThemeStore } from "../helpers/mock-stores";
import { makeMockRegionMapLayout, mockRegionMapImage } from "../helpers/regionMap";

function rawGround(fills = ["#111111", "#666666", "#555555", "#444444", "#333333"]) {
  return {
    surfaces: Object.fromEntries(
      TILE_KINDS.map((kind, index) => [kind, { fill: fills[index]!, detail: "", decorations: [] as string[] }]),
    ) as Record<(typeof TILE_KINDS)[number], { fill: string; detail: string; decorations: string[] }>,
    tone: "",
    cliff: "#222222",
    rim: "#eeeeee",
    track: "#181818",
    void: "#050505",
  };
}

describe("Map Theme System", () => {
  describe("Theme Manifest", () => {
    it("should have a default theme in the manifest", () => {
      const theme = MAP_THEME_MANIFEST.find((e) => e.id === DEFAULT_THEME_ID);
      expect(theme).toBeDefined();
      expect(theme!.id).toBe(DEFAULT_THEME_ID);
      expect(theme!.label).toBe("Polymath");
    });

    it("should have a file path for the default theme", () => {
      const defaultTheme = MAP_THEME_MANIFEST.find((e) => e.id === DEFAULT_THEME_ID);
      expect(defaultTheme).toBeDefined();
      expect(defaultTheme!.file).toContain("default-map-theme.json");
    });
  });

  describe("Theme Normalization", () => {
    it("should normalize tower visuals", async () => {
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        towers: {
          archer: {
            name: "Archer Tower",
            color: "#ff0000",
            icon: "🏹",
            animation: { duration: 1000, frames: [{ image: "<svg></svg>" }] },
          },
        },
        enemies: {
          goblin: {
            name: "Goblin",
            color: "#00ff00",
            shape: "circle",
            walking: { duration: 300, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [
          {
            id: 0,
            name: "Forest",
            ground: rawGround(),
            base: "<svg></svg>",
            mapImage: mockRegionMapImage,
            mapLayout: makeMockRegionMapLayout(),
          },
        ],
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      expect(normalized.id).toBe("test");
      expect(normalized.label).toBe("Test Theme");
      const archer = normalized.towers.archer!;
      expect(archer).toBeDefined();
      expect(archer.name).toBe("Archer Tower");
      expect(archer.animation).toBeDefined();
      expect(archer.animation!.duration).toBe(1000);
      const goblin = normalized.enemies.goblin!;
      expect(goblin).toBeDefined();
      expect(goblin.name).toBe("Goblin");
      expect(normalized.regions).toHaveLength(1);
      expect(normalized.regions[0]!.name).toBe("Forest");
      expect(normalized.regions[0]!.mapImage).toContain("<svg");
      expect(normalized.regions[0]!.mapLayout.viewBox).toBe("0 0 400 300");
      expect(normalized.regions[0]!.mapLayout.nodes).toHaveLength(16);
    });

    it("should normalize spawn visuals", async () => {
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        towers: { basic: { name: "Basic Tower", color: "#ffffff", icon: "🔧", animation: null } },
        enemies: {
          skeleton: {
            name: "Skeleton",
            color: "#cccccc",
            shape: "circle",
            walking: { duration: 400, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [],
        spawns: {
          closed: "<svg viewBox='0 0 36 36'><rect width='36' height='36' fill='red'/></svg>",
          open: "<svg viewBox='0 0 36 36'><rect width='36' height='36' fill='green'/></svg>",
          transition: "<svg viewBox='0 0 36 36'><rect width='36' height='36' fill='blue'/></svg>",
        },
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      expect(normalized.spawns).toBeDefined();
      expect(normalized.spawns!.closed).toContain("fill='red'");
      expect(normalized.spawns!.open).toContain("fill='green'");
      expect(normalized.spawns!.transition).toContain("fill='blue'");
    });

    it("should normalize ground surfaces and site art", async () => {
      const ground = rawGround();
      ground.surfaces.terrain1.detail = "\n<!-- ripples --><svg viewBox='0 0 180 180'><path d='M0 0h9'/></svg>\n";
      ground.surfaces.terrain1.decorations = [" <svg viewBox='0 0 36 36'><circle r='3'/></svg>", "<svg></svg>"];
      ground.tone = "<!-- clouds --><svg viewBox='0 0 252 252'><circle r='9'/></svg>";
      const siteTile = (id: string): string => `<svg viewBox="0 0 36 36"><rect id="${id}"/></svg>`;
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        towers: { basic: { name: "Basic Tower", color: "#ffffff", icon: "\u{1F527}", animation: null } },
        enemies: {
          skeleton: {
            name: "Skeleton",
            color: "#cccccc",
            shape: "circle",
            walking: { duration: 400, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [
          {
            id: 0,
            name: "Test Region",
            ground,
            base: "",
            mapImage: "<svg></svg>",
            mapLayout: makeMockRegionMapLayout(),
          },
        ],
        sites: {
          buildings: {
            armory: siteTile("armory"),
            magazine: siteTile("magazine"),
            beacon: siteTile("beacon"),
            foundry: siteTile("foundry"),
            clocktower: siteTile("clocktower"),
            aviary: siteTile("aviary"),
          },
          caches: { sealed: siteTile("sealed"), unlocked: siteTile("unlocked"), broken: siteTile("broken") },
          supplyDrop: siteTile("drop"),
        },
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      const normalizedGround = normalized.regions[0]!.ground;
      expect(normalizedGround.surfaces.path).toEqual({ fill: "#111111", detail: "", decorations: [] });
      expect(normalizedGround.surfaces.terrain1).toEqual({
        fill: "#666666",
        detail: "<svg viewBox='0 0 180 180'><path d='M0 0h9'/></svg>",
        decorations: ["<svg viewBox='0 0 36 36'><circle r='3'/></svg>", "<svg></svg>"],
      });
      expect(normalizedGround.tone).toBe("<svg viewBox='0 0 252 252'><circle r='9'/></svg>");
      expect(normalizedGround).toMatchObject({ cliff: "#222222", rim: "#eeeeee", track: "#181818", void: "#050505" });
      expect(normalized.sites?.buildings.armory).toBe(siteTile("armory"));
      expect(normalized.sites?.buildings.clocktower).toBe(siteTile("clocktower"));
      expect(normalized.sites?.buildings.aviary).toBe(siteTile("aviary"));
      expect(normalized.sites?.caches.broken).toBe(siteTile("broken"));
      expect(normalized.sites?.supplyDrop).toBe(siteTile("drop"));
    });

    it("should leave sites undefined when the theme ships none", async () => {
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        towers: { basic: { name: "Basic Tower", color: "#ffffff", icon: "\u{1F527}", animation: null } },
        enemies: {
          skeleton: {
            name: "Skeleton",
            color: "#cccccc",
            shape: "circle",
            walking: { duration: 400, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [],
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      expect(normalized.sites).toBeUndefined();
    });

    it("should handle missing spawns gracefully", async () => {
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        towers: { basic: { name: "Basic Tower", color: "#ffffff", icon: "🔧", animation: null } },
        enemies: {
          skeleton: {
            name: "Skeleton",
            color: "#cccccc",
            shape: "circle",
            walking: { duration: 400, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [],
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      expect(normalized.spawns).toBeUndefined();
    });

    it("should handle null animations", async () => {
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        towers: { basic: { name: "Basic Tower", color: "#ffffff", icon: "🔧", animation: null } },
        enemies: {
          skeleton: {
            name: "Skeleton",
            color: "#cccccc",
            shape: "circle",
            walking: { duration: 400, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [],
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      const basic = normalized.towers.basic!;
      expect(basic).toBeDefined();
      expect(basic.animation).toBeNull();
    });

    it("normalizes menuBackground when present", async () => {
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        menuBackground: "<svg viewBox='0 0 100 100'><rect width='100' height='100' fill='purple'/></svg>",
        towers: { basic: { name: "Basic Tower", color: "#ffffff", icon: "🔧", animation: null } },
        enemies: {
          skeleton: {
            name: "Skeleton",
            color: "#cccccc",
            shape: "circle",
            walking: { duration: 400, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [],
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      expect(normalized.menuBackground).toBeDefined();
      expect(normalized.menuBackground!.startsWith("<svg")).toBe(true);
      expect(normalized.menuBackground).toContain("fill='purple'");
    });

    it("leaves menuBackground undefined when absent", async () => {
      const rawTheme = {
        id: "test",
        label: "Test Theme",
        towers: { basic: { name: "Basic Tower", color: "#ffffff", icon: "🔧", animation: null } },
        enemies: {
          skeleton: {
            name: "Skeleton",
            color: "#cccccc",
            shape: "circle",
            walking: { duration: 400, frames: [{ image: "<svg></svg>" }] },
          },
        },
        regions: [],
      };

      const normalized = await normalizeThemeImages(rawTheme as never);
      expect(normalized.menuBackground).toBeUndefined();
    });
  });

  describe("Theme Store", () => {
    it("should initialize with default theme", () => {
      const store = createTestMapThemeStore();
      expect(store.activeThemeId).toBe(DEFAULT_THEME_ID);
    });

    it("should have manifest available", () => {
      const store = createTestMapThemeStore();
      expect(store.availableThemes).toBeDefined();
      expect(store.availableThemes.length).toBeGreaterThan(0);
    });

    it("should provide getters for tower/enemy/region visuals", () => {
      const store = createTestMapThemeStore();
      expect(store.getDefaultTowerVisual).toBeInstanceOf(Function);
      expect(store.getDefaultEnemyVisual).toBeInstanceOf(Function);
      expect(store.getRegionVisual).toBeInstanceOf(Function);
    });

    it("should provide loadActive function", () => {
      const store = createTestMapThemeStore();
      expect(store.loadActive).toBeInstanceOf(Function);
    });

    it("should provide preloadDefault and reset functions", () => {
      const store = createTestMapThemeStore();
      expect(store.preloadDefault).toBeInstanceOf(Function);
      expect(store.reset).toBeInstanceOf(Function);
    });

    it("keeps the default world active when the saved world fails to load", async () => {
      const store = useMapThemeStore();
      usePersistStore().lastSelectedThemeId = "the-aftermath";
      const errorSpy = vi.spyOn(console, "error").mockImplementation(() => {});
      const loaderSpy = vi.spyOn(MAP_THEME_LOADERS["the-aftermath"]!, "load").mockRejectedValue(new Error("offline"));
      await store.preloadDefault();
      expect(loaderSpy).toHaveBeenCalled();
      loaderSpy.mockRestore();
      errorSpy.mockRestore();
      expect(store.defaultTheme?.id).toBe(DEFAULT_THEME_ID);
      expect(store.activeTheme?.id).toBe(DEFAULT_THEME_ID);
      expect(store.activeThemeId).toBe(DEFAULT_THEME_ID);
    });

    it("selects the default world when the save names one that no longer exists", async () => {
      const store = useMapThemeStore();
      const persistStore = usePersistStore();
      persistStore.lastSelectedThemeId = "removed-world";
      await store.preloadDefault();
      expect(persistStore.lastSelectedThemeId).toBe(DEFAULT_THEME_ID);
      expect(store.activeThemeId).toBe(DEFAULT_THEME_ID);
    });

    it("ignores a world that finishes loading after another one was picked", async () => {
      const store = createTestMapThemeStore();
      const slowLoad = store.loadActive("the-aftermath");
      await store.loadActive(DEFAULT_THEME_ID);
      await slowLoad;
      expect(store.activeThemeId).toBe(DEFAULT_THEME_ID);
      expect(store.activeTheme?.id).toBe(DEFAULT_THEME_ID);
      expect(store.loadedThemes["the-aftermath"]).toBeDefined();
    });

    it("reuses the loadedThemes cache when switching the active theme", async () => {
      const store = createTestMapThemeStore();
      const loaded = await store.loadActive("the-aftermath");
      await store.loadActive(DEFAULT_THEME_ID);
      const active = await store.loadActive("the-aftermath");
      expect(active).toBe(loaded);
      expect(store.activeTheme).toBe(loaded);
    });

    it("regionNames resolves from the active theme with per-region fallbacks", () => {
      const store = createTestMapThemeStore();
      expect(store.regionNames).toEqual(["Verdant Marches", "Sunscorch Coast", "Thornpeak Wilds"]);
      store.activeTheme = null;
      expect(store.regionNames).toEqual(["Verdant Marches", "Sunscorch Coast", "Thornpeak Wilds"]);
      store.defaultTheme = null;
      expect(store.regionNames).toEqual(["Region 1", "Region 2", "Region 3"]);
    });

    it("resolvedMaps exposes the active world's maps catalog or undefined", () => {
      const store = createTestMapThemeStore();
      expect(store.resolvedMaps).toBeUndefined();
      const catalog = { marker: true } as unknown as MapsContent;
      store.activeTheme = { ...store.defaultTheme!, maps: catalog };
      expect(store.resolvedMaps).toStrictEqual(catalog);
      store.activeTheme = null;
      expect(store.resolvedMaps).toBeUndefined();
    });

    it("ensureActiveTheme is a no-op when the active theme already matches the selected world", async () => {
      const store = createTestMapThemeStore();
      const activeBefore = store.activeTheme;
      await store.ensureActiveTheme();
      expect(store.activeTheme).toBe(activeBefore);
    });

    it("ensureActiveTheme falls back to the preloaded default theme for the default world", async () => {
      const store = createTestMapThemeStore();
      store.activeTheme = null;
      await store.ensureActiveTheme();
      expect(store.activeTheme).toBe(store.defaultTheme);
    });

    it("ensureActiveTheme loads the active theme for a selected non-default world", async () => {
      const store = createTestMapThemeStore();
      const persistStore = usePersistStore();
      persistStore.lastSelectedThemeId = "the-aftermath";
      store.activeTheme = null;
      await store.ensureActiveTheme();
      const activeThemeAfter = store.activeTheme as MapThemeData | null;
      expect(activeThemeAfter?.id).toBe("the-aftermath");
    });

    it("ensureMenuBackgroundLoaded reads the theme sidecar without loading the theme", async () => {
      const store = createTestMapThemeStore();
      const loadedBefore = store.loadedThemes["the-aftermath"];
      const preview = await store.ensureMenuBackgroundLoaded("the-aftermath");
      expect(preview?.startsWith("<svg")).toBe(true);
      expect(store.menuBackgrounds["the-aftermath"]).toBe(preview);
      // The point of the sidecar: the card preview never pulls the theme itself.
      expect(store.loadedThemes["the-aftermath"]).toBe(loadedBefore);
    });

    it("ensureMenuBackgroundLoaded matches the theme's own menuBackground", async () => {
      const store = createTestMapThemeStore();
      const loaded = await store.loadActive("the-aftermath");
      const preview = await store.ensureMenuBackgroundLoaded("the-aftermath");
      expect(preview).toBe(loaded.menuBackground);
    });

    it("ensureMenuBackgroundLoaded caches so a card preview costs one fetch", async () => {
      const store = createTestMapThemeStore();
      const first = await store.ensureMenuBackgroundLoaded("the-aftermath");
      const second = await store.ensureMenuBackgroundLoaded("the-aftermath");
      expect(second).toBe(first);
    });

    it("ensureMenuBackgroundLoaded warns and returns undefined for an unregistered world", async () => {
      const store = createTestMapThemeStore();
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
      const preview = await store.ensureMenuBackgroundLoaded("not-a-theme");
      expect(preview).toBeUndefined();
      expect(store.menuBackgrounds["not-a-theme"]).toBeUndefined();
      expect(warn).toHaveBeenCalled();
      warn.mockRestore();
    });

    it("every manifest theme ships a menu background sidecar that paints", async () => {
      const store = createTestMapThemeStore();
      const knownIds = new Set<string>();
      for (const theme of store.availableThemes) {
        const preview = await store.ensureMenuBackgroundLoaded(theme.id);
        expect(preview, `${theme.id} sidecar`).toBeDefined();
        expect(preview!.startsWith("<svg")).toBe(true);
        // The menu inlines every world's background at once, so a shared id would paint one
        // world with the gradients of another.
        const ownIds = new Set([...preview!.matchAll(/\sid=["']([^"']+)["']/g)].map((match) => match[1]!));
        for (const id of ownIds) expect(knownIds.has(id), `${theme.id} shares the id ${id}`).toBe(false);
        for (const id of ownIds) knownIds.add(id);
        const references = [...preview!.matchAll(/url\(#([^)]+)\)|href=["']#([^"']+)["']/g)];
        for (const match of references) expect(ownIds).toContain(match[1] ?? match[2]);
      }
    });

    it("preloadDefault seeds the default world's card preview without a fetch", async () => {
      const store = useMapThemeStore();
      await store.preloadDefault();
      expect(store.menuBackgrounds[DEFAULT_THEME_ID]).toBe(store.defaultTheme?.menuBackground);
    });
  });
});

describe("Aftermath theme", () => {
  const theme = RawMapThemeSchema.parse(aftermathTheme);

  const towerContract: Record<string, { name: string; color: string; icon: string; duration: number }> = {
    basic: { name: "Ten-Miss Blaster", color: "#b87333", icon: "▪", duration: 0.3 },
    ice: { name: "Cryo-ME A-River", color: "#55ccff", icon: "◆", duration: 0.4 },
    sniper: { name: "Longshot Silver", color: "#888", icon: "◎", duration: 0.35 },
    cannon: { name: "Junk Cannon", color: "#d4a24c", icon: "◉", duration: 0.5 },
    lightning: { name: "Tesla-Foil Hat", color: "#ff0", icon: "⚡", duration: 0.25 },
    railgun: { name: "Railroad Line-Driver", color: "#44ddaa", icon: "▲", duration: 0.45 },
    sturdyWall: { name: "Bastion Wall", color: "#b08968", icon: "◧", duration: 0.3 },
    shotgunTank: { name: "Shotgun Tank", color: "#c08552", icon: "◳", duration: 0.3 },
  };

  const enemyContract: Record<string, { name: string; color: string; shape: string; walk: number }> = {
    minion: { name: "Bad Bug", color: "#a9bf45", shape: "●", walk: 0.8 },
    runner: { name: "Manic Mantis", color: "#45b56a", shape: "◆", walk: 0.6 },
    tank: { name: "Yow Guy", color: "#a9794c", shape: "■", walk: 1.0 },
    shielded: { name: "Shell Shocked", color: "#99aabb", shape: "◇", walk: 0.7 },
    healer: { name: "Mole Mender", color: "#c98ab8", shape: "▲", walk: 0.9 },
    boss: { name: "Death Draw", color: "#cc6600", shape: "★", walk: 1.2 },
    flyer: { name: "Ash Moth", color: "#c4b45a", shape: "◆", walk: 0.7 },
    jet: { name: "Bottle Rocket", color: "#e8604a", shape: "▸", walk: 0.45 },
    aegis: { name: "Tin Canopy", color: "#6fd0e6", shape: "◈", walk: 0.9 },
    mender: { name: "Cairn Mender", color: "#cdbba4", shape: "⬢", walk: 1.0 },
    skyhold: { name: "Sky Hold", color: "#6fc2a6", shape: "▾", walk: 0.8 },
    broodwing: { name: "Cinder Brood", color: "#ee9a3a", shape: "⬣", walk: 0.9 },
  };

  it("keeps the Aftermath identity and the frame contract", () => {
    expect(theme.id).toBe("the-aftermath");
    expect(theme.label).toBe("Aftermath");
    expect(Object.keys(theme.towers)).toEqual(Object.keys(towerContract));
    expect(Object.keys(theme.enemies)).toEqual(Object.keys(enemyContract));

    for (const [towerId, expected] of Object.entries(towerContract)) {
      const tower = theme.towers[towerId];
      expect(tower).toBeDefined();
      expect(tower?.name).toBe(expected.name);
      expect(tower?.color).toBe(expected.color);
      expect(tower?.icon).toBe(expected.icon);
      expect(tower?.mount?.startsWith("<svg")).toBe(true);
      // The wall never aims, so it is a mount without a turret.
      if (towerId === "sturdyWall") {
        expect(tower?.animation).toBeNull();
        continue;
      }
      expect(tower?.animation?.duration).toBe(expected.duration);
      expect(tower?.animation?.frames).toHaveLength(3);
    }

    for (const [enemyId, expected] of Object.entries(enemyContract)) {
      const enemy = theme.enemies[enemyId];
      expect(enemy).toBeDefined();
      expect(enemy?.name).toBe(expected.name);
      expect(enemy?.color).toBe(expected.color);
      expect(enemy?.shape).toBe(expected.shape);
      expect(enemy?.walking.duration).toBe(expected.walk);
      expect(enemy?.walking.frames).toHaveLength(8);
      expect(enemy?.attack?.duration).toBe(0.2);
      expect(enemy?.attack?.frames).toHaveLength(3);
    }

    expect(theme.regions.map((region) => region.name)).toEqual(["Rustbloom Wastes", "Sand and Regret", "Ashen Highs"]);
    expect(theme.spawns?.closed.startsWith("<svg")).toBe(true);
    expect(theme.spawns?.open.startsWith("<svg")).toBe(true);
    expect(theme.spawns?.transition.startsWith("<svg")).toBe(true);
  });

  it("exposes the airborne types plus mender, skyhold, and broodwing on the Polymath theme", () => {
    const polymath = RawMapThemeSchema.parse(defaultTheme);
    expect(Object.keys(polymath.enemies)).toEqual([
      "minion",
      "runner",
      "tank",
      "shielded",
      "healer",
      "boss",
      "flyer",
      "jet",
      "aegis",
      "mender",
      "skyhold",
      "broodwing",
    ]);
    expect(polymath.enemies.flyer).toMatchObject({ name: "Flyer", color: "#b8e0f0", shape: "diamond" });
    expect(polymath.enemies.jet).toMatchObject({ name: "Jet", color: "#ff7a3c", shape: "chevron" });
    expect(polymath.enemies.aegis).toMatchObject({ name: "Aegis", color: "#8ea2ff", shape: "kite" });
    expect(polymath.enemies.mender).toMatchObject({ name: "Mender", color: "#66d9a5", shape: "hexagon" });
    expect(polymath.enemies.skyhold).toMatchObject({ name: "Skyhold", color: "#4d9be8", shape: "diamond" });
    expect(polymath.enemies.broodwing).toMatchObject({ name: "Broodwing", color: "#e8a13c", shape: "triangle" });
    const walkDurations = { flyer: 0.7, jet: 0.45, aegis: 0.9, mender: 1.1, skyhold: 0.8, broodwing: 0.9 } as const;
    for (const enemyId of ["flyer", "jet", "aegis", "mender", "skyhold", "broodwing"] as const) {
      const enemy = polymath.enemies[enemyId];
      expect(enemy?.walking.duration).toBe(walkDurations[enemyId]);
      expect(enemy?.walking.frames).toHaveLength(8);
      expect(enemy?.attack?.frames).toHaveLength(3);
      expect(enemy?.attack?.duration).toBe(0.2);
    }
  });

  // The paint rules (gradients inside the drawing, no filters) are asserted for all
  // shipped themes by "Theme art" below.
});

describe("Chrithmath theme", () => {
  const theme = RawMapThemeSchema.parse(chrithmathTheme);

  const towerContract: Record<string, { name: string; color: string; icon: string; duration: number }> = {
    basic: { name: "Gingerbread Barrage", color: "#c8804a", icon: "▪", duration: 0.3 },
    ice: { name: "Candy Cane Coil", color: "#e87a7a", icon: "◆", duration: 0.4 },
    sniper: { name: "The Nutcracker", color: "#b0a08c", icon: "◎", duration: 0.35 },
    cannon: { name: "Marzipan Mortar", color: "#d8c8a8", icon: "◉", duration: 0.5 },
    lightning: { name: "Cotton Candy Cloud", color: "#f0c0d0", icon: "⚡", duration: 0.25 },
    railgun: { name: "Peppermint Railgun", color: "#e8e8f0", icon: "▲", duration: 0.45 },
    sturdyWall: { name: "Stollen Bastion", color: "#a08050", icon: "◧", duration: 0.3 },
    shotgunTank: { name: "Jimmie Blaster", color: "#e0a040", icon: "◳", duration: 0.3 },
  };

  const enemyContract: Record<string, { name: string; color: string; shape: string; walk: number }> = {
    minion: { name: "Tin Soldier", color: "#a9bccb", shape: "■", walk: 0.8 },
    runner: { name: "All Aboard", color: "#f0bc48", shape: "▸", walk: 0.6 },
    tank: { name: "Grizzly Ted", color: "#b8875a", shape: "⬢", walk: 1.0 },
    shielded: { name: "Marble's the Man", color: "#8fd0e8", shape: "●", walk: 0.7 },
    healer: { name: "Music Box Mender", color: "#f0a0c4", shape: "♪", walk: 0.9 },
    boss: { name: "Jack in the Box", color: "#e05a4e", shape: "★", walk: 1.2 },
    flyer: { name: "Paper Kite", color: "#efe6c8", shape: "◈", walk: 0.7 },
    jet: { name: "Yo-Yo", color: "#c08ae0", shape: "◆", walk: 0.45 },
    aegis: { name: "Roly-Poly", color: "#b6cf62", shape: "✚", walk: 0.9 },
    mender: { name: "Mince Pie Medic", color: "#7ec8a8", shape: "✛", walk: 1.0 },
    skyhold: { name: "Frost Star", color: "#88a6ee", shape: "▾", walk: 0.8 },
    broodwing: { name: "Ginger Brood", color: "#d8924a", shape: "❖", walk: 0.9 },
  };

  it("keeps the Chrithmath identity and the frame contract", () => {
    expect(theme.id).toBe("chrithmath");
    expect(theme.label).toBe("Chrithmath");
    expect(Object.keys(theme.towers)).toEqual(Object.keys(towerContract));
    expect(Object.keys(theme.enemies)).toEqual(Object.keys(enemyContract));

    for (const [towerId, expected] of Object.entries(towerContract)) {
      const tower = theme.towers[towerId];
      expect(tower).toBeDefined();
      expect(tower?.name).toBe(expected.name);
      expect(tower?.color).toBe(expected.color);
      expect(tower?.icon).toBe(expected.icon);
      expect(tower?.mount?.startsWith("<svg")).toBe(true);
      // The wall never aims, so it is a mount without a turret.
      if (towerId === "sturdyWall") {
        expect(tower?.animation).toBeNull();
        continue;
      }
      expect(tower?.animation?.duration).toBe(expected.duration);
      expect(tower?.animation?.frames).toHaveLength(3);
    }

    for (const [enemyId, expected] of Object.entries(enemyContract)) {
      const enemy = theme.enemies[enemyId];
      expect(enemy).toBeDefined();
      expect(enemy?.name).toBe(expected.name);
      expect(enemy?.color).toBe(expected.color);
      expect(enemy?.shape).toBe(expected.shape);
      expect(enemy?.walking.duration).toBe(expected.walk);
      expect(enemy?.walking.frames).toHaveLength(8);
      expect(enemy?.attack?.duration).toBe(0.2);
      expect(enemy?.attack?.frames).toHaveLength(3);
    }

    expect(theme.regions.map((region) => region.name)).toEqual([
      "The Yule Vale",
      "The Sunspice Coast",
      "The Icon Snows",
    ]);
    expect(theme.spawns?.closed.startsWith("<svg")).toBe(true);
    expect(theme.spawns?.open.startsWith("<svg")).toBe(true);
    expect(theme.spawns?.transition.startsWith("<svg")).toBe(true);
  });
});

describe("Menu background", () => {
  const shippedThemes = [
    { label: "Polymath", raw: defaultTheme },
    { label: "Aftermath", raw: aftermathTheme },
    { label: "Chrithmath", raw: chrithmathTheme },
  ];

  for (const { label, raw } of shippedThemes) {
    it(`${label} ships a main menu background`, () => {
      const theme = RawMapThemeSchema.parse(raw);
      expect(theme.menuBackground).toBeDefined();
      expect(theme.menuBackground!.startsWith("<svg")).toBe(true);
    });
  }

  it("parses a theme without menuBackground (field is optional)", () => {
    const raw = structuredClone(defaultTheme) as Record<string, unknown>;
    delete raw.menuBackground;
    expect(() => RawMapThemeSchema.parse(raw)).not.toThrow();
  });
});

describe("Region map layouts", () => {
  const shippedThemes = [
    { label: "Polymath", raw: defaultTheme },
    { label: "Aftermath", raw: aftermathTheme },
    { label: "Chrithmath", raw: chrithmathTheme },
  ];

  for (const { label, raw } of shippedThemes) {
    describe(label, () => {
      const theme = RawMapThemeSchema.parse(raw);

      it("ships a region map image and level layout for every region", () => {
        expect(theme.regions).toHaveLength(3);
        for (const region of theme.regions) {
          expect(region.mapImage.startsWith("<svg")).toBe(true);
          expect(region.mapImage).toContain(`viewBox="${region.mapLayout.viewBox}"`);
          expect(region.mapLayout.nodes).toHaveLength(16);
          expect(region.mapLayout.connections).toHaveLength(15);
        }
      });

      it("places 12 level nodes and 4 progressive branch nodes", () => {
        for (const region of theme.regions) {
          const levels = region.mapLayout.nodes
            .filter((node) => node.kind === "level")
            .map((node) => node.level)
            .sort((a, b) => a - b);
          expect(levels).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
          const progressiveLevels = region.mapLayout.nodes
            .filter((node) => node.kind === "progressive")
            .map((node) => node.level)
            .sort((a, b) => a - b);
          expect(progressiveLevels).toEqual([1, 5, 9, 12]);
        }
      });

      it("connects the level chain and branches progressive nodes off levels 1, 5, 9, and 12", () => {
        for (const region of theme.regions) {
          const nodeKeys = new Set(region.mapLayout.nodes.map((node) => `${node.kind}:${node.level}`));
          for (const connection of region.mapLayout.connections) {
            expect(nodeKeys.has(`${connection.from.kind}:${connection.from.level}`)).toBe(true);
            expect(nodeKeys.has(`${connection.to.kind}:${connection.to.level}`)).toBe(true);
          }
          const chain = region.mapLayout.connections.filter(
            (connection) => connection.from.kind === "level" && connection.to.kind === "level",
          );
          expect(chain).toHaveLength(11);
          const branches = region.mapLayout.connections.filter((connection) => connection.to.kind === "progressive");
          expect(branches.map((connection) => connection.from.level)).toEqual([1, 5, 9, 12]);
        }
      });
    });
  }

  it("rejects duplicate region map nodes", () => {
    const raw = structuredClone(defaultTheme);
    raw.regions[0]!.mapLayout.nodes.push({ kind: "level", level: 1, x: 0, y: 0 });
    expect(() => RawMapThemeSchema.parse(raw)).toThrow();
  });

  it("rejects region map connections that do not resolve to a node", () => {
    const raw = structuredClone(defaultTheme);
    raw.regions[0]!.mapLayout.connections.push({
      from: { kind: "level", level: 1 },
      to: { kind: "progressive", level: 2 },
    });
    expect(() => RawMapThemeSchema.parse(raw)).toThrow();
  });
});

function buildCustomTheme(overrides?: { regionBase?: string; fills?: string[] }): MapThemeData {
  return {
    id: "custom",
    label: "Custom Theme",
    spawns: {
      closed: "<svg viewBox='0 0 36 36'><rect width='36' height='36' fill='red'/></svg>",
      open: "<svg viewBox='0 0 36 36'><rect width='36' height='36' fill='green'/></svg>",
      transition: "<svg viewBox='0 0 36 36'><rect width='36' height='36' fill='blue'/></svg>",
    },
    towers: {
      basic: {
        name: "Basic Tower",
        color: "#8fbc8f",
        icon: "\u2500",
        animation: {
          duration: 0.3,
          referenceImages: [
            { svg: "<svg viewBox='-16 -16 32 32'><rect/></svg>" },
            { svg: "<svg viewBox='-16 -16 32 32'><circle/></svg>" },
            { svg: "<svg viewBox='-16 -16 32 32'><path/></svg>" },
          ],
        },
      },
    },
    enemies: {
      minion: {
        name: "Minion",
        color: "#e85a6a",
        shape: "circle",
        walking: {
          duration: 0.5,
          referenceImages: [
            { svg: "<svg viewBox='-1 -1 2 2'><rect/></svg>" },
            { svg: "<svg viewBox='-1 -1 2 2'><circle/></svg>" },
          ],
        },
        attack: { duration: 0.2, referenceImages: [{ svg: "<svg viewBox='-1 -1 2 2'><path/></svg>" }] },
      },
    },
    regions: [
      {
        id: 0,
        name: "Test Region",
        ground: rawGround(overrides?.fills),
        base: overrides?.regionBase ?? "",
        mapImage: mockRegionMapImage,
        mapLayout: makeMockRegionMapLayout(),
      },
    ],
  };
}

function makeMinimalMap(baseX: number, baseY: number, spawnCount: number = 0) {
  const spawns = Array.from({ length: spawnCount }, (_, i) => ({ x: i, y: 0 }));
  return {
    width: 2,
    height: 1,
    tiles: [
      [
        { type: "terrain" as const, height: 2 },
        { type: "path" as const, height: 0 },
      ],
    ],
    spawns,
    base: { x: baseX, y: baseY },
    regionId: 0,
    seed: 42,
  };
}

function useTheme(theme: MapThemeData): MapThemeData {
  const store = createTestMapThemeStore();
  store.activeTheme = theme;
  store.defaultTheme = theme;
  return theme;
}

function staticContent(map: unknown = null, grid: unknown = null) {
  return useSvgStaticContent({ value: map } as never, { value: grid } as never);
}

describe("SVG Static Content Render Placement", () => {
  describe("Symbols", () => {
    it("emits the spawn symbols and one picture per tower for both renderers", () => {
      useTheme(buildCustomTheme());
      const defs = staticContent().symbolDefsContent.value;
      for (const state of ["closed", "open", "transition"]) {
        expect(defs).toContain(`<symbol id="spawn-${state}" viewBox="0 0 36 36">`);
      }
      expect(defs).toContain('<symbol id="tower-basic-portrait" viewBox="0 0 36 36">');
      // A run on the WebGL renderer never draws these, and they are most of a theme.
      expect(defs).not.toMatch(/id="(?:tower|enemy)-[a-zA-Z]+-(?:f\d|attack|mount)/);
    });

    it("emits one unit symbol per frame for the SVG renderer, and no hit frames", () => {
      const theme = buildCustomTheme();
      theme.towers.basic!.mount = "<svg viewBox='0 0 36 36'><ellipse/></svg>";
      theme.towers.sturdyWall = { name: "Wall", color: "#888888", icon: "w", mount: "<svg></svg>", animation: null };
      useTheme(theme);
      const symbols = [
        ...staticContent().unitSymbolsContent.value.matchAll(/<symbol id="([^"]+)" viewBox="([^"]+)">/g),
      ];
      expect(Object.fromEntries(symbols.map((match) => [match[1]!, match[2]!]))).toEqual({
        "enemy-minion-f0": "-1 -1 2 2",
        "enemy-minion-f1": "-1 -1 2 2",
        "enemy-minion-attack-f0": "-1 -1 2 2",
        "tower-basic-mount": "0 0 36 36",
        "tower-basic-f0": "-16 -16 32 32",
        "tower-basic-f1": "-16 -16 32 32",
        "tower-basic-f2": "-16 -16 32 32",
        "tower-sturdyWall-mount": "0 0 36 36",
      });
    });
  });

  describe("Ground", () => {
    it("paints the region's path and terrain fills", () => {
      const fills = ["#0abcde", "#aabbcc", "#bbccdd", "#ccddee", "#ddeeff"];
      useTheme(buildCustomTheme({ fills }));
      const content = staticContent(makeMinimalMap(1, 1));
      expect(content.groundContent.value).toContain(`fill="${fills[0]}"`);
      expect(content.groundContent.value).toContain(`fill="${fills[2]}"`);
      // The board has no terrain of height 3 or 4.
      expect(content.groundContent.value).not.toContain(fills[4]!);
      expect(content.regionGround.value.void).toBe("#050505");
    });

    it("falls back to a neutral ground for a region the theme does not have", () => {
      useTheme(buildCustomTheme());
      const content = staticContent({ ...makeMinimalMap(1, 1), regionId: 7 });
      expect(content.groundContent.value).toContain("<path");
      expect(content.regionGround.value.void).not.toBe("#050505");
    });

    it("emits the patterns of the map's own region", () => {
      const theme = buildCustomTheme();
      const texture = "<svg viewBox='0 0 180 180'><path d='M0 0h9'/></svg>";
      const secondRegion = structuredClone(theme.regions[0]!);
      secondRegion.id = 1;
      for (const region of [theme.regions[0]!, secondRegion]) region.ground.surfaces.path.detail = texture;
      theme.regions.push(secondRegion);
      useTheme(theme);
      const content = staticContent({ ...makeMinimalMap(1, 1), regionId: 1 });
      expect(content.groundDefsContent.value).toContain('id="ground-r1-path"');
      expect(content.groundDefsContent.value).not.toContain("ground-r0");
      expect(content.groundContent.value).toContain("url(#ground-r1-path)");
    });

    it("keeps spawn markers and the base out of the ground, which v-html replaces as a whole", () => {
      useTheme(buildCustomTheme({ regionBase: "<svg viewBox='0 0 108 108'><rect/></svg>" }));
      const content = staticContent(makeMinimalMap(1, 1, 3));
      // SpawnManager holds on to its nodes to flip their href per snapshot. In a string that
      // changes with the map or the theme they would be replaced and stop showing.
      for (const markup of [content.groundContent.value, content.baseContent.value]) {
        expect(markup).not.toContain("spawn-marker");
        expect(markup).not.toContain('id="spawn-');
      }
      expect(content.groundContent.value).not.toContain("base-structure");
    });
  });

  describe("Base placement", () => {
    it("places themed base SVG inside base-structure group when region.base is non-empty", () => {
      const regionBase = '<svg viewBox="0 0 10 10"><rect width="10" height="10" fill="#f0f"/></svg>';
      useTheme(buildCustomTheme({ regionBase }));
      const svg = staticContent({ ...makeMinimalMap(1, 1), originTileX: -4 }).baseContent.value;
      expect(svg).toContain('<g id="base-structure" transform="translate(-144, 0)"');
      expect(svg).toContain('<rect width="10" height="10" fill="#f0f"/>');
      expect(svg).not.toContain("url(#base-gradient)");
    });

    it("uses procedural fallback when region.base is empty", () => {
      useTheme(buildCustomTheme({ regionBase: "" }));
      const content = staticContent(makeMinimalMap(1, 1));
      expect(content.baseContent.value).toContain('<g id="base-structure"');
      expect(content.baseContent.value).toContain("url(#base-gradient)");
      expect(content.symbolDefsContent.value).toContain('<linearGradient id="base-gradient"');
    });

    it("draws the red line on every base edge the grid reports, and none without a grid", () => {
      useTheme(buildCustomTheme());
      const grid = { getBaseEdgeSegments: () => [{ x1: 0, y1: 36, x2: 36, y2: 36 }] };
      expect(staticContent(makeMinimalMap(1, 1), grid).baseContent.value).toContain(
        '<line x1="0" y1="36" x2="36" y2="36"',
      );
      expect(staticContent(makeMinimalMap(1, 1)).baseContent.value).not.toContain("<line");
    });
  });
});

function relativeLuminance(color: string): number {
  const channels = hexChannels(color);
  if (!channels) throw new Error(`${color} is not a 3- or 6-digit hex`);
  const [red, green, blue] = channels.map((channel) => {
    const srgb = channel / 255;
    return srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

// Every picture of a theme, with the shared defs of its unit in place.
function themeDrawings(theme: MapThemeData): string[] {
  const clips = [
    ...Object.values(theme.towers).map((tower) => tower.animation),
    ...Object.values(theme.enemies).flatMap((enemy) => [enemy.walking, enemy.attack]),
    theme.effects?.death,
  ];
  const images = [
    theme.menuBackground,
    ...clips.flatMap((clip) => clip?.referenceImages.map(({ svg }) => svg) ?? []),
    ...Object.values(theme.towers).flatMap((tower) => [tower.mount, tower.shot]),
    ...theme.regions.flatMap(({ base, mapImage, ground }) => [
      base,
      mapImage,
      ground.tone,
      ...TILE_KINDS.flatMap((kind) => [ground.surfaces[kind].detail, ...ground.surfaces[kind].decorations]),
    ]),
    ...Object.values(theme.spawns ?? {}),
    ...Object.values(theme.sites?.buildings ?? {}),
    ...Object.values(theme.sites?.caches ?? {}),
    theme.sites?.supplyDrop,
    ...(theme.effects?.chips ?? []),
  ];
  return images.filter((image): image is string => Boolean(image));
}

describe("Theme art", () => {
  const shippedThemes = [
    { label: "Polymath", raw: defaultTheme, file: "default-map-theme.json" },
    { label: "Aftermath", raw: aftermathTheme, file: "the-aftermath.json" },
    { label: "Chrithmath", raw: chrithmathTheme, file: "chrithmath.json" },
  ];
  const TERRAIN_KINDS = ["terrain1", "terrain2", "terrain3", "terrain4"] as const;

  for (const { label, raw, file } of shippedThemes) {
    const theme = RawMapThemeSchema.parse(raw);

    it(`${label} has the path as its darkest surface and terrain that never gets lighter with height`, () => {
      expect(theme.regions).toHaveLength(3);
      for (const { name, ground } of theme.regions) {
        const luminances = TERRAIN_KINDS.map((kind) => relativeLuminance(ground.surfaces[kind].fill));
        for (let step = 1; step < luminances.length; step++) {
          expect(luminances[step], `${name} terrain${step + 1}`).toBeLessThanOrEqual(luminances[step - 1]!);
        }
        const pathLuminance = relativeLuminance(ground.surfaces.path.fill);
        expect(pathLuminance, `${name} path`).toBeLessThan(Math.min(...luminances));
        // The worn track is part of the path, so it may not reach the darkest terrain either.
        expect(relativeLuminance(ground.track), `${name} track`).toBeGreaterThan(pathLuminance);
        expect(relativeLuminance(ground.track), `${name} track`).toBeLessThan(luminances[3]!);
        expect(relativeLuminance(ground.void), `${name} void`).toBeLessThan(pathLuminance);
      }
    });

    it(`${label} has banks that stand out from the terrain on both sides of every height step`, () => {
      const contrast = (first: string, second: string): number => {
        const luminances = [relativeLuminance(first), relativeLuminance(second)];
        return (Math.max(...luminances) + 0.05) / (Math.min(...luminances) + 0.05);
      };
      const bankColor = (ground: RegionGroundMeta, levels: [number, number]): string => {
        const tiles = [
          levels.map((level) => ({ type: level === 0 ? ("path" as const) : ("terrain" as const), height: level })),
        ];
        const markup = groundMarkup({ width: 2, height: 1, tiles }, ground);
        const colors = [...markup.matchAll(/data-ground="bank"[^>]* stroke="([^"]+)"/g)].map((match) => match[1]!);
        // Lower levels of a tall wall have a bank as well. The highest is the widest and covers them.
        return colors[colors.length - 1]!;
      };
      for (const { name, ground } of theme.regions) {
        for (let lower = 0; lower < 4; lower++) {
          for (let upper = lower + 1; upper <= 4; upper++) {
            const step = `${name} ${lower} to ${upper}`;
            const lit = bankColor(ground, [lower, upper]);
            const shaded = bankColor(ground, [upper, lower]);
            const upperFill = ground.surfaces[TILE_KINDS[upper]!].fill;
            expect(contrast(lit, ground.surfaces[TILE_KINDS[lower]!].fill), `${step}, lower`).toBeGreaterThan(1.29);
            expect(contrast(lit, upperFill), `${step}, upper`).toBeGreaterThan(1.29);
            expect(relativeLuminance(lit), `${step}, lit`).toBeGreaterThan(relativeLuminance(shaded));
            // On its lower side a shaded bank lies in the shadow of its wall and lengthens it.
            expect(contrast(shaded, upperFill), `${step}, shaded`).toBeGreaterThan(1.29);
          }
        }
      }
    });

    it(`${label} ships no tile stamps and no unused clips`, () => {
      const rawTheme = raw as unknown as {
        towers: Record<string, object>;
        enemies: Record<string, object>;
        regions: object[];
      };
      for (const tower of Object.values(rawTheme.towers)) expect(tower).not.toHaveProperty("walking");
      for (const enemy of Object.values(rawTheme.enemies)) expect(enemy).not.toHaveProperty("hitReaction");
      for (const region of rawTheme.regions) expect(region).not.toHaveProperty("tiles");
    });

    it(`${label} stays below the size Biome still checks`, () => {
      const { size } = statSync(resolve(process.cwd(), "src/render/themes/data", file));
      expect(size).toBeLessThan(1024 * 1024);
    });

    it(`${label} art uses no filters, and every gradient it paints with is in the same drawing`, async () => {
      const images = themeDrawings(await normalizeThemeImages(raw as never));
      expect(images.length).toBeGreaterThan(100);
      for (const image of images) {
        expect(image.includes("<filter")).toBe(false);
        for (const [, id] of image.matchAll(/url\(#([^)]+)\)/g)) expect(image, id).toContain(`id="${id}"`);
      }
    });

    it(`${label} ships 36x36 art for every map site`, () => {
      const sites = theme.sites;
      expect(new Set(Object.keys(sites?.buildings ?? {}))).toEqual(
        new Set(["armory", "magazine", "beacon", "foundry", "clocktower", "aviary"]),
      );
      expect(new Set(Object.keys(sites?.caches ?? {}))).toEqual(new Set(["sealed", "unlocked", "broken"]));
      // The 36x36 viewBox is what scales the glyph: art authored in any other box clips.
      const images = [...Object.values(sites?.buildings ?? {}), ...Object.values(sites?.caches ?? {})];
      if (sites?.supplyDrop) images.push(sites.supplyDrop);
      expect(images).toHaveLength(10);
      for (const image of images) {
        expect(image).toContain('<svg viewBox="0 0 36 36">');
      }
    });
  }

  // The page holds every unit of a theme at once, and the world cards show the menu art of all
  // worlds side by side. A second definition of an id would lose to the first one.
  it("gives an art id one definition in its world, and none in another world", async () => {
    const definitions = new Map<string, { label: string; markup: string }>();
    for (const { label, raw } of shippedThemes) {
      for (const image of themeDrawings(await normalizeThemeImages(raw as never))) {
        if (!image.includes(" id=")) continue;
        const holder = document.createElement("div");
        holder.innerHTML = image;
        for (const element of holder.querySelectorAll("[id]")) {
          const known = definitions.get(element.id);
          definitions.set(element.id, { label, markup: element.outerHTML });
          if (known) expect(known, element.id).toEqual({ label, markup: element.outerHTML });
        }
      }
    }
  });

  it("rejects a region without ground, and a ground color that is not a full hex", () => {
    const withoutGround = structuredClone(defaultTheme) as { regions: { ground?: unknown }[] };
    delete withoutGround.regions[0]!.ground;
    expect(RawMapThemeSchema.safeParse(withoutGround).success).toBe(false);
    const withShortColor = structuredClone(defaultTheme);
    withShortColor.regions[0]!.ground.void = "#000";
    expect(RawMapThemeSchema.safeParse(withShortColor).success).toBe(false);
  });

  it("rejects a theme without effect art, and a tower without a mount", () => {
    const withoutEffects = structuredClone(defaultTheme) as { effects?: unknown };
    delete withoutEffects.effects;
    expect(RawMapThemeSchema.safeParse(withoutEffects).success).toBe(false);
    const withoutMount = structuredClone(defaultTheme) as { towers: { basic: { mount?: string } } };
    delete withoutMount.towers.basic.mount;
    expect(RawMapThemeSchema.safeParse(withoutMount).success).toBe(false);
  });

  it("ships a shot for every tower that fires a projectile", () => {
    for (const rawTheme of [defaultTheme, aftermathTheme, chrithmathTheme]) {
      const { towers } = RawMapThemeSchema.parse(rawTheme);
      const withoutShot = Object.keys(towers).filter((towerType) => !towers[towerType]!.shot);
      expect(withoutShot.sort(), rawTheme.label).toEqual(["lightning", "sturdyWall"]);
    }
  });
});

describe("Entity symbol frames carry no injected ground shadow", () => {
  it("starts unit symbols directly with the theme frame content", () => {
    useTheme(buildCustomTheme());
    const symbols = staticContent().unitSymbolsContent.value;
    expect(symbols).toContain('<symbol id="tower-basic-f0" viewBox="-16 -16 32 32"><rect/></symbol>');
    expect(symbols).toContain('<symbol id="enemy-minion-f0" viewBox="-1 -1 2 2"><rect/></symbol>');
    expect(symbols).toContain('<symbol id="enemy-minion-attack-f0" viewBox="-1 -1 2 2"><path/></symbol>');
    expect(symbols).not.toContain("<ellipse");
  });

  const GROUND_SHADOW_FILL = "#120e0c";

  function frameImages(
    record: { frames: { image: string }[] } | null | undefined,
    unit: string,
  ): { unit: string; frame: string }[] {
    return (record?.frames ?? []).map((entry) => ({ unit, frame: entry.image }));
  }

  it("ships no theme painting a ground shadow into a rotated sprite", () => {
    for (const [label, rawTheme] of [
      ["Polymath", defaultTheme],
      ["Aftermath", aftermathTheme],
      ["Chrithmath", chrithmathTheme],
    ] as const) {
      const theme = RawMapThemeSchema.parse(rawTheme);
      const frames = [
        ...Object.entries(theme.towers).flatMap(([towerId, tower]) =>
          frameImages(tower.animation, `${label} ${towerId} animation`),
        ),
        ...Object.entries(theme.enemies).flatMap(([enemyId, enemy]) => [
          ...frameImages(enemy.walking, `${label} ${enemyId} walking`),
          ...frameImages(enemy.attack, `${label} ${enemyId} attack`),
        ]),
      ];
      expect(
        frames.filter((entry) => entry.frame.includes(GROUND_SHADOW_FILL)).map((entry) => entry.unit),
        `${label} bakes ${GROUND_SHADOW_FILL} into a sprite frame the renderer rotates`,
      ).toEqual([]);
    }
  });
});

describe("Map site art symbols", () => {
  function defsForTheme(theme: MapThemeData): string {
    useTheme(theme);
    return staticContent().symbolDefsContent.value;
  }

  it("emits one symbol per building kind, cache state, and boss package", () => {
    const theme = structuredClone(buildCustomTheme());
    theme.sites = {
      buildings: {
        armory: "<svg viewBox='0 0 36 36'><rect/></svg>",
        magazine: "<svg viewBox='0 0 36 36'><rect/></svg>",
        beacon: "<svg viewBox='0 0 36 36'><rect/></svg>",
        foundry: "<svg viewBox='0 0 36 36'><rect/></svg>",
        clocktower: "<svg viewBox='0 0 36 36'><rect/></svg>",
        aviary: "<svg viewBox='0 0 36 36'><rect/></svg>",
      },
      caches: {
        sealed: "<svg viewBox='0 0 36 36'><rect/></svg>",
        unlocked: "<svg viewBox='0 0 36 36'><rect/></svg>",
        broken: "<svg viewBox='0 0 36 36'><rect/></svg>",
      },
      supplyDrop: "<svg viewBox='0 0 36 36'><rect/></svg>",
    };
    const defs = defsForTheme(theme);
    for (const kind of ["armory", "magazine", "beacon", "foundry", "clocktower", "aviary"]) {
      expect(defs).toContain(`<symbol id="site-building-${kind}" viewBox="0 0 36 36">`);
    }
    for (const state of ["sealed", "unlocked", "broken"]) {
      expect(defs).toContain(`<symbol id="site-cache-${state}" viewBox="0 0 36 36">`);
    }
    expect(defs).toContain('<symbol id="site-supply-drop" viewBox="0 0 36 36">');
  });

  it("emits nothing for a theme with no sites block", () => {
    const defs = defsForTheme(buildCustomTheme());
    expect(defs).not.toContain("site-building-");
    expect(defs).not.toContain("site-cache-");
    expect(defs).not.toContain("site-supply-drop");
  });
});

describe("hexChannels", () => {
  it("expands a 3-digit hex and parses a 6-digit hex", () => {
    expect(hexChannels("#abc")).toEqual([170, 187, 204]);
    expect(hexChannels("#427542")).toEqual([66, 117, 66]);
  });

  it("returns null for alpha forms and non-hex strings so callers can fall back", () => {
    expect(hexChannels("#abcd")).toBeNull();
    expect(hexChannels("#42754280")).toBeNull();
    expect(hexChannels("rgb(1,2,3)")).toBeNull();
    expect(hexChannels("")).toBeNull();
  });
});

describe("mixHexColors", () => {
  it("mixes channel by channel and keeps the first color when one cannot be read", () => {
    expect(mixHexColors("#000000", "#ff8000", 0.5)).toBe("#804000");
    expect(mixHexColors("#102030", "#ffffff", 0)).toBe("#102030");
    expect(mixHexColors("#102030", "currentColor", 0.5)).toBe("#102030");
  });
});
