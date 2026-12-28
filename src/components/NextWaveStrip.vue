<script setup lang="ts">
import { computed } from "vue";
import { getGameContent } from "@/content/gameContent.js";
import { dispatchCommand } from "@/sim/commandBus.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { enemyOrder } from "./enemyOrder.js";

const gameStore = useGameStore();
const themeStore = useMapThemeStore();
const persistStore = usePersistStore();

interface PreviewChip {
  type: string;
  count: number;
  name: string;
  color: string;
  traits: string[];
}

function traitsFor(type: string): string[] {
  const meta = getGameContent().enemies.types[type];
  if (!meta) return [];
  const traits: string[] = [];
  if ((meta.armor ?? 0) > 0) traits.push("armored");
  if ((meta.shield ?? 0) > 0) traits.push("shielded");
  if (meta.flyingHeight > 0) traits.push("flying");
  if ((meta.heal ?? 0) > 0) traits.push("heals");
  if (meta.spawnIntervalSeconds) traits.push("spawns");
  if (meta.speed >= 1.5) traits.push("fast");
  return traits;
}

const traitGlyph: Record<string, string> = {
  armored: "⛨",
  shielded: "◈",
  flying: "✈",
  heals: "✚",
  spawns: "⁂",
  fast: "»",
};

const chips = computed<PreviewChip[]>(() => {
  const composition = gameStore.nextWavePreview?.composition ?? {};
  const types = Object.keys(composition).filter((type) => (composition[type] ?? 0) > 0);
  types.sort((left, right) => enemyOrder.indexOf(left) - enemyOrder.indexOf(right));
  return types.map((type) => {
    const visual = themeStore.getEnemyVisual(type);
    return {
      type,
      count: composition[type] ?? 0,
      name: visual?.name ?? type,
      color: visual?.color ?? "#e85a6a",
      traits: traitsFor(type),
    };
  });
});

const difficultyMult = computed(
  () => (persistStore.difficulty?.multiplierTick ?? 0) * getGameContent().economy.difficultyMultTick + 1,
);

const bossAbilities = computed(() => gameStore.nextWavePreview?.bossAbilities ?? []);

const callLabel = computed(() => {
  const gold = gameStore.earlyCallGold;
  if (gold === null) return null;
  return gold > 0 ? `+${gold}` : "Go";
});

const lastStandLabel = computed(() => (gameStore.lastStandCooldown > 0 ? `${gameStore.lastStandCooldown}s` : "Ready"));

function lastStand(): void {
  dispatchCommand({ commandId: 0, type: "action:lastStand" });
}

function callNextWave(): void {
  dispatchCommand({ commandId: 0, type: "action:callNextWave" });
}
</script>

<template>
  <div class="next-wave-strip" aria-label="Next wave">
    <button
      type="button"
      class="last-stand-btn"
      :class="{ ready: gameStore.lastStandCooldown === 0 }"
      :disabled="gameStore.lastStandCooldown > 0"
      title="Last Stand (q): shockwave from the base — damages, stuns, and throws back every nearby enemy"
      :aria-label="`Last Stand, ${lastStandLabel}`"
      @click="lastStand"
    >
      ⚡ <span class="last-stand-state">{{ lastStandLabel }}</span>
    </button>
    <template v-if="gameStore.nextWavePreview">
    <span class="next-wave-label">
      Next {{ gameStore.nextWavePreview.wave }}
      <span v-if="difficultyMult > 1" title="Enemy health and damage at this difficulty">×{{ difficultyMult.toFixed(2) }}</span>
    </span>
    <span class="next-wave-chips">
    <span
      v-for="chip in chips"
      :key="chip.type"
      class="next-wave-chip"
      :class="{ boss: chip.type === 'boss' }"
      :title="`${chip.name}${chip.traits.length ? ` (${chip.traits.join(', ')})` : ''}${
        chip.type === 'boss' && bossAbilities.length ? ` — ${bossAbilities.join(', ')}` : ''
      }`"
    >
      <span class="chip-dot" :style="{ background: chip.color }"></span>
      <span class="chip-count">{{ chip.count }}</span>
      <span v-for="trait in chip.traits" :key="trait" class="chip-trait">{{ traitGlyph[trait] }}</span>
      <span v-if="chip.type === 'boss' && bossAbilities.length" class="chip-ability">{{ bossAbilities.join(", ") }}</span>
    </span>
    </span>
    <button
      v-if="callLabel !== null"
      type="button"
      class="call-wave-btn"
      :title="'Start the next wave now (g)'"
      :aria-label="`Call next wave early, ${callLabel} gold`"
      @click="callNextWave"
    >
      ▶▶ <span class="call-gold">{{ callLabel }}</span>
    </button>
    </template>
  </div>
</template>

<style scoped>
.next-wave-strip {
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  font-size: 12px;
  white-space: nowrap;
}

/* Late waves list more enemies than the bar has room for. The list scrolls, so the
   Last Stand and early-call buttons and the HUD buttons after it stay in place. */
.next-wave-chips {
  display: flex;
  gap: 4px;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--color-line-strong) transparent;
}

.next-wave-label {
  color: var(--color-text-dim);
  margin-right: 2px;
}

.next-wave-chip {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  gap: 2px;
  padding: 1px 5px;
  border-radius: 9px;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
}

.next-wave-chip.boss {
  border-color: var(--color-danger);
}

.chip-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.chip-count {
  font-variant-numeric: tabular-nums;
}

.chip-trait {
  color: var(--color-text-dim);
  font-size: 11px;
}

.chip-ability {
  color: var(--color-danger);
  margin-left: 2px;
}

.call-wave-btn {
  flex-shrink: 0;
  margin-left: 4px;
  padding: 2px 8px;
  border-radius: 4px;
  border: 1px solid var(--color-gold);
  background: transparent;
  color: var(--color-gold);
  cursor: pointer;
  font-size: 12px;
}

.last-stand-btn {
  flex-shrink: 0;
  margin-right: 6px;
  padding: 2px 8px;
  border-radius: 4px;
  border: 1px solid var(--color-line-strong);
  background: transparent;
  color: var(--color-text-dim);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  cursor: default;
}

.last-stand-btn.ready {
  border-color: var(--color-gold);
  color: var(--color-gold);
  cursor: pointer;
}

.last-stand-btn.ready:hover {
  background: color-mix(in srgb, var(--color-gold) 18%, transparent);
}

.call-wave-btn:hover {
  background: color-mix(in srgb, var(--color-gold) 18%, transparent);
}
</style>
