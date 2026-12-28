import { z } from "zod";
import { ProgressiveConfigSchema, RandomMapParamsSchema } from "@/content/schemas/runCheckpoint.js";

// The save keeps up to 20 finished runs, written by every version of the game since the
// first, so what a version added later is optional and a damaged part is left out rather
// than costing the run its line in the history.
const BreakdownSectionSchema = z.object({
  base: z.number().catch(0),
  afterDiff: z.number().catch(0),
  afterRegion: z.number().catch(0),
  afterFirstTime: z.number().catch(0),
});

const HistoryGemBreakdownSchema = z.object({
  bossKills: BreakdownSectionSchema.optional().catch(undefined),
  milestones: BreakdownSectionSchema.optional().catch(undefined),
  // Paid by one older version only.
  waveClears: BreakdownSectionSchema.optional().catch(undefined),
  waveCompletion: BreakdownSectionSchema.optional().catch(undefined),
  firstClearBonus: z.number().catch(0),
});

const RunHistoryEntrySchema = z.object({
  mapIndex: z.number().int(),
  victory: z.boolean(),
  wave: z.number(),
  gems: z.number(),
  date: z.number().catch(0),
  themeId: z.string().optional().catch(undefined),
  bossesKilled: z.number().catch(0),
  bossesReachedBase: z.number().catch(0),
  gemBreakdown: HistoryGemBreakdownSchema.optional().catch(undefined),
  randomMapParams: RandomMapParamsSchema.optional().catch(undefined),
  progressiveMapParams: ProgressiveConfigSchema.optional().catch(undefined),
});

export type RunHistoryEntry = z.infer<typeof RunHistoryEntrySchema>;
export type BreakdownSection = z.infer<typeof BreakdownSectionSchema>;

export function parseRunHistoryEntry(entry: unknown): RunHistoryEntry | null {
  return RunHistoryEntrySchema.safeParse(entry).data ?? null;
}
