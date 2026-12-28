import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { RunCheckpoint } from "@/sim/runCheckpoint.js";
import { loadRunCheckpoint, storeRunCheckpoint } from "@/stores/runCheckpointStorage.js";
import { useUiStore } from "@/stores/ui.js";
import { campaignCheckpoint, progressiveCheckpoint } from "../helpers/run-checkpoints";

describe("saved run storage", () => {
  const campaign = campaignCheckpoint();
  const progressive = progressiveCheckpoint();

  beforeEach(() => {
    localStorage.clear();
    setActivePinia(createPinia());
    vi.spyOn(console, "warn").mockImplementation(() => {});
  });

  it("loads what the engine captured, unchanged", () => {
    expect(campaign.towers).toHaveLength(1);
    expect(progressive.progressive!.stamps.length).toBeGreaterThan(0);
    const generated: RunCheckpoint = {
      ...campaign,
      mapIndex: -1,
      randomMapParams: { width: 20, height: 25, level: 2, style: "open", regionId: 1, seed: 7 },
    };
    const customProgressive: RunCheckpoint = { ...progressive, mapIndex: -2 };
    // The dialogs once let a fractional level through, and those runs are saved like any other.
    const fractionalLevels: RunCheckpoint[] = [
      { ...generated, randomMapParams: { ...generated.randomMapParams, level: 1.5 } },
      {
        ...customProgressive,
        progressive: { ...progressive.progressive!, config: { ...progressive.progressive!.config, level: 1.5 } },
      },
    ];
    const discounted: RunCheckpoint = { ...campaign, sellMode: "discount", lowestDifficultyTick: 4 };
    for (const checkpoint of [campaign, progressive, generated, customProgressive, discounted, ...fractionalLevels]) {
      storeRunCheckpoint(checkpoint);
      expect(loadRunCheckpoint()).toEqual(checkpoint);
    }
    expect(useUiStore().notification).toBeNull();
  });

  it("returns null without a notice when nothing is saved", () => {
    expect(loadRunCheckpoint()).toBeNull();
    expect(useUiStore().notification).toBeNull();
  });

  function expectDropped(raw: string): void {
    localStorage.setItem("ghigs_checkpoint_1", raw);
    useUiStore().hideNotification();
    expect(loadRunCheckpoint()).toBeNull();
    expect(localStorage.getItem("ghigs_checkpoint_1")).toBeNull();
    expect(useUiStore().notification?.message).toContain("could not be read");
  }

  it("drops a run that lacks a required field, and tells the player", () => {
    for (const checkpoint of [campaign, { ...progressive, mapIndex: -2 }]) {
      // Older checkpoints lack the banked rewards and the run seed.
      const requiredFields = Object.keys(checkpoint).filter((key) => key !== "banked" && key !== "runSeed");
      for (const field of requiredFields) {
        const damaged: Record<string, unknown> = { ...checkpoint };
        delete damaged[field];
        expectDropped(JSON.stringify(damaged));
      }
    }
  });

  it.each([
    ["not json", "{"],
    ["a NaN stored as null", JSON.stringify({ ...campaign, baseHealth: null })],
    ["an unknown tower type", JSON.stringify({ ...campaign, towers: [{ ...campaign.towers[0], type: "retired" }] })],
    [
      "a tower without paid costs",
      JSON.stringify({ ...campaign, towers: [{ ...campaign.towers[0], levelCosts: [] }] }),
    ],
    ["run cards without a multiplier", JSON.stringify({ ...campaign, runBonuses: { keystones: {} } })],
    ["an unknown sell mode", JSON.stringify({ ...campaign, sellMode: "barter" })],
    ["sites without a list", JSON.stringify({ ...campaign, sites: { nextSiteId: 1 } })],
    ["a generated map without its parameters", JSON.stringify({ ...campaign, mapIndex: -1 })],
    ["an older checkpoint version", JSON.stringify({ ...campaign, version: 0 })],
  ])("drops a run with %s", (_label, raw) => {
    expectDropped(raw);
  });
});
