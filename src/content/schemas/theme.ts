import { z } from "zod";
import { ThemeMapsOverrideSchema } from "./maps.js";

const AnimationFrameSchema = z.object({ image: z.string() });

const AnimationSchema = z.object({ duration: z.number(), frames: z.array(AnimationFrameSchema) });

// `mount` is authored in 0 0 36 36, fills the tile, and never rotates. `animation` is the
// rotating turret in -16 -16 32 32, facing +X: rest, discharge, settle. `shot` shares the
// turret box. `defs` holds gradients every frame of the unit shares.
const TowerVisualSchema = z
  .object({
    name: z.string(),
    color: z.string(),
    icon: z.string(),
    defs: z.string().optional(),
    mount: z.string().optional(),
    animation: AnimationSchema.nullable(),
    shot: z.string().optional(),
  })
  .refine((visual) => visual.animation !== null || visual.mount !== undefined, {
    message: "A tower without a turret animation needs a mount",
  });

const EnemyVisualSchema = z.object({
  name: z.string(),
  color: z.string(),
  shape: z.string(),
  defs: z.string().optional(),
  walking: AnimationSchema,
  attack: AnimationSchema.nullable().optional(),
});

const RegionMapNodeRefSchema = z.object({
  kind: z.enum(["level", "progressive"]),
  level: z.number().int().min(1).max(12),
});

const RegionMapNodeSchema = RegionMapNodeRefSchema.extend({ x: z.number(), y: z.number() });

const RegionMapConnectionSchema = z.object({ from: RegionMapNodeRefSchema, to: RegionMapNodeRefSchema });

function nodeRefKey(ref: { kind: "level" | "progressive"; level: number }): string {
  return `${ref.kind}:${ref.level}`;
}

const RegionMapLayoutSchema = z
  .object({
    viewBox: z.string().regex(/^\s*-?[\d.]+(?:\s+-?[\d.]+){3}\s*$/, 'viewBox must be four numbers like "0 0 1100 700"'),
    nodes: z.array(RegionMapNodeSchema),
    connections: z.array(RegionMapConnectionSchema),
  })
  .superRefine((layout, ctx) => {
    const nodeKeys = new Set<string>();
    const levelNumbers = new Set<number>();
    let progressiveNodeCount = 0;
    for (const node of layout.nodes) {
      const key = nodeRefKey(node);
      if (nodeKeys.has(key)) {
        ctx.addIssue({ code: "custom", message: `Duplicate region map node ${key}` });
      }
      nodeKeys.add(key);
      if (node.kind === "level") {
        levelNumbers.add(node.level);
      } else {
        progressiveNodeCount += 1;
      }
    }
    for (let level = 1; level <= 12; level++) {
      if (!levelNumbers.has(level)) {
        ctx.addIssue({ code: "custom", message: `Region map layout is missing level node ${level}` });
      }
    }
    if (progressiveNodeCount !== 4) {
      ctx.addIssue({
        code: "custom",
        message: `Region map layout needs exactly 4 progressive nodes, found ${progressiveNodeCount}`,
      });
    }
    for (const connection of layout.connections) {
      for (const endpoint of [connection.from, connection.to]) {
        if (!nodeKeys.has(nodeRefKey(endpoint))) {
          ctx.addIssue({
            code: "custom",
            message: `Region map connection endpoint ${nodeRefKey(endpoint)} does not match a node`,
          });
        }
      }
    }
  });

const SpawnPointVisualSchema = z.object({ closed: z.string(), open: z.string(), transition: z.string() });

const HexColorSchema = z.string().regex(/^#[0-9a-fA-F]{6}$/, "expected a #rrggbb color");

// `detail` is a transparent 0 0 180 180 overlay and `tone` a 0 0 252 252 one, both seamless.
// An empty string draws nothing. Each decoration is one prop in 0 0 36 36.
const GroundSurfaceSchema = z.object({ fill: HexColorSchema, detail: z.string(), decorations: z.array(z.string()) });

const RegionGroundSchema = z.object({
  surfaces: z.object({
    path: GroundSurfaceSchema,
    terrain1: GroundSurfaceSchema,
    terrain2: GroundSurfaceSchema,
    terrain3: GroundSurfaceSchema,
    terrain4: GroundSurfaceSchema,
  }),
  tone: z.string(),
  cliff: HexColorSchema,
  rim: HexColorSchema,
  track: HexColorSchema,
  void: HexColorSchema,
});

const RegionVisualSchema = z.object({
  id: z.number(),
  name: z.string(),
  ground: RegionGroundSchema,
  base: z.string(),
  mapImage: z.string(),
  mapLayout: RegionMapLayoutSchema,
});

// Authored in a 0 0 36 36 box, the size of one tile.
// A theme that omits `sites` keeps the procedural marks in MapSiteLayer.
const SiteArtSchema = z.object({
  buildings: z.object({
    armory: z.string(),
    magazine: z.string(),
    beacon: z.string(),
    foundry: z.string(),
    clocktower: z.string(),
    aviary: z.string(),
  }),
  caches: z.object({ sealed: z.string(), unlocked: z.string(), broken: z.string() }),
  supplyDrop: z.string().optional(),
});

// `chips` are white -1 -1 2 2 particle shapes that take the particle's color. `death` plays
// once in the same box, scaled to the enemy that died.
const EffectArtSchema = z.object({
  defs: z.string().optional(),
  chips: z.array(z.string()).min(1),
  death: AnimationSchema,
});

export const RawMapThemeSchema = z.object({
  id: z.string(),
  label: z.string(),
  menuBackground: z.string().optional(),
  towers: z.record(z.string(), TowerVisualSchema),
  enemies: z.record(z.string(), EnemyVisualSchema),
  regions: z.array(RegionVisualSchema),
  spawns: SpawnPointVisualSchema.optional(),
  sites: SiteArtSchema.optional(),
  effects: EffectArtSchema.optional(),
  maps: ThemeMapsOverrideSchema.optional(),
});

export type RawMapTheme = z.infer<typeof RawMapThemeSchema>;
