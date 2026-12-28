import { enableAutoUnmount, mount } from "@vue/test-utils";
import { createPinia, type Pinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import WaveGraph from "@/components/WaveGraph.vue";
import type { GameEngine } from "@/sim/GameEngine.js";
import { waveGraphDotSpacing, waveGraphIntervalSeconds } from "@/sim/SimulationSnapshot.js";
import { buildSnapshot } from "@/sim/SnapshotSerializer.js";
import { getLatestSnapshot, resetSnapshotMirror, SnapshotStore } from "@/sim/SnapshotStore.js";
import { useGameStore } from "@/stores/game.js";
import { createTestEngine } from "../../helpers/engine-snapshot.js";

enableAutoUnmount(afterEach);

describe("WaveGraph", () => {
  let pinia: Pinia;
  let engine: GameEngine;
  let snapshotStore: SnapshotStore;

  beforeEach(() => {
    vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(800);
    pinia = createPinia();
    setActivePinia(pinia);
    resetSnapshotMirror();
    engine = createTestEngine();
    snapshotStore = new SnapshotStore(useGameStore() as never);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    resetSnapshotMirror();
  });

  function postSnapshot(): void {
    snapshotStore.apply(buildSnapshot(engine, 0));
  }

  function addDot(gold: number): void {
    engine.waveGraphTracker!.onGoldBounty(gold);
    engine.waveGraphTracker!.update(waveGraphIntervalSeconds);
    postSnapshot();
  }

  it("rebuilds the paths when a dot arrives, and not on the snapshots between", async () => {
    addDot(10);
    const wrapper = mount(WaveGraph, { global: { plugins: [pinia] } });
    const goldPath = () => wrapper.findAll("path")[2]!.attributes("d");
    await wrapper.vm.$nextTick();
    expect(goldPath()).toBe("M 0 0");

    let goldReads = 0;
    Object.defineProperty(getLatestSnapshot()!.waveGraphDots![0]!, "gold", {
      configurable: true,
      enumerable: true,
      get: () => {
        goldReads++;
        return 10;
      },
    });
    for (let count = 0; count < 5; count++) {
      postSnapshot();
      await wrapper.vm.$nextTick();
    }
    expect(goldReads).toBe(0);

    addDot(20);
    await wrapper.vm.$nextTick();
    expect(goldPath()).toBe(`M 0 30 L ${waveGraphDotSpacing} 0`);
  });

  it("rounds the base health in the tooltip", async () => {
    engine.runState.baseHealth = 71.33333333333333;
    addDot(1);
    const wrapper = mount(WaveGraph, { global: { plugins: [pinia] } });
    await wrapper.find(".wave-graph-overlay").trigger("mousemove", { clientX: 0 });
    const values = wrapper.findAll(".wg-value").map((element) => element.text());
    expect(values[4]).toBe("71");
  });
});
