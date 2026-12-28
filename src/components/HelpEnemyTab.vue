<script setup lang="ts">
import { computed, ref } from "vue";
import { enemyOrder } from "@/components/enemyOrder.js";
import { formatEnemyLevelMult } from "@/content/formulas.js";
import { getGameContent } from "@/content/gameContent.js";
import type { EnemyMeta } from "@/content/schemas/enemies.js";
import { enemyDrawSize } from "@/render/enemyDrawSize.js";
import { computeEnemyWaveStats, regionDifficultyFactor } from "@/sim/enemies/enemyWaveStats.js";
import { getMapDisplayName } from "@/sim/grid/Map.js";
import { boardBossCount, boardUnitCount, rampedEnemyLevel, type WaveBoard } from "@/sim/waves/waveComposition.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";

const gameStore = useGameStore();
const themeStore = useMapThemeStore();
const persistStore = usePersistStore();

const victoryWave = getGameContent().economy.victoryWave;
const waveStops = [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, victoryWave];

function nearestStopIndex(wave: number): number {
  let bestIndex = 0;
  for (let stopIndex = 0; stopIndex < waveStops.length; stopIndex++) {
    if (waveStops[stopIndex]! <= wave) bestIndex = stopIndex;
  }
  return bestIndex;
}

const waveStopIndex = ref(nearestStopIndex(gameStore.currentWave));
const wave = computed(() => waveStops[waveStopIndex.value]!);
const mapLevel = computed(() => Math.max(1, gameStore.map?.level ?? 1));
const bossCadence = computed(() => gameStore.map?.bossCadence ?? getGameContent().enemies.bossCadence[0]!);
const board = computed<WaveBoard>(() => ({
  style: gameStore.map?.style,
  level: mapLevel.value,
  entryCount: gameStore.map?.entryCount,
  bossCadence: bossCadence.value,
}));
const difficultyTick = computed(() => persistStore.difficulty?.multiplierTick ?? 0);
const difficultyMult = computed(() => difficultyTick.value * getGameContent().economy.difficultyMultTick + 1);
const regionFactor = computed(() => regionDifficultyFactor(gameStore.map?.regionId ?? 0));

const firstWaveByType = new Map<string, number>();
for (const threshold of getGameContent().enemies.tierThresholds) {
  firstWaveByType.set(threshold.type, threshold.minWave);
}

function firstWaveFor(type: string): number {
  return type === "boss" ? 0 : (firstWaveByType.get(type) ?? 1);
}

function isAvailable(type: string): boolean {
  if (type === "boss") return boardBossCount(board.value, wave.value) > 0;
  return wave.value >= firstWaveFor(type);
}

function formatStat(value: number, digits = 1): string {
  return String(Number(value.toFixed(digits)));
}

function enemyNotes(type: string, meta: EnemyMeta): string {
  const parts: string[] = [];
  if (type === "boss") parts.push(`Bosses every ${bossCadence.value} waves`);
  if (meta.resist) parts.push(`${Math.round(meta.resist * 100)}% damage resist`);
  if (meta.slowResist) parts.push(`${Math.round(meta.slowResist * 100)}% slow resist`);
  if (meta.knockResist) parts.push(`${Math.round(meta.knockResist * 100)}% knockback resist`);
  if (meta.heal && meta.healRange)
    parts.push(`Heals ${formatStat(meta.heal * 100)}% HP/s within ${formatStat(meta.healRange)}t`);
  if (meta.flyingHeight) parts.push(`Flies ${meta.flyingHeight}t above the ground`);
  if (!isAvailable(type) && type !== "boss") parts.push(`First appears wave ${firstWaveFor(type)}`);
  return parts.join(" · ") || "—";
}

// One scale for all rows, so the table shows how big the enemies are beside each other.
const spritePixelsPerWorldUnit = 1.2;

interface EnemyHelpRow {
  type: string;
  name: string;
  color: string;
  sprite: string | null;
  spritePixels: number;
  available: boolean;
  hp: number;
  damage: number;
  attackSpeed: number;
  dps: number;
  moveSpeed: number;
  size: number;
  shield: number;
  armor: number;
  bounty: number;
  notes: string;
}

const enemyRows = computed<EnemyHelpRow[]>(() => {
  const enemyLevel = rampedEnemyLevel(wave.value, mapLevel.value);
  return enemyOrder.map((type) => {
    const meta = getGameContent().enemies.types[type] as EnemyMeta;
    const visual = themeStore.getEnemyVisual(type);
    const waveStats = computeEnemyWaveStats(meta, enemyLevel, wave.value, difficultyTick.value, regionFactor.value);
    return {
      type,
      name: visual?.name ?? type,
      color: visual?.color ?? "",
      sprite: visual?.walking?.referenceImages[0]?.svg ?? null,
      spritePixels: Math.round(enemyDrawSize(type) * spritePixelsPerWorldUnit),
      available: isAvailable(type),
      hp: waveStats.maxHp,
      damage: waveStats.attackDamage,
      attackSpeed: meta.attackSpeed,
      dps: waveStats.attackDps,
      moveSpeed: meta.speed,
      size: meta.radius,
      shield: waveStats.shield,
      armor: waveStats.armor,
      bounty: waveStats.bounty,
      notes: enemyNotes(type, meta),
    };
  });
});

const armorFloorPercent = Math.round(getGameContent().enemies.armorMinDamageFraction * 100);
const contextLevel = computed(() => rampedEnemyLevel(wave.value, mapLevel.value));
const contextUnitCount = computed(() => boardUnitCount(board.value, wave.value));
const contextBossCount = computed(() => boardBossCount(board.value, wave.value));
const contextMapLabel = computed(() => getMapDisplayName(gameStore.map, themeStore.activeTheme));

const spawnableTypes = computed(() =>
  enemyOrder.filter((type) => isAvailable(type)).map((type) => themeStore.getEnemyVisual(type)?.name ?? type),
);

const enemies = getGameContent().enemies;
const hpFormula = `HP = base × (${formatEnemyLevelMult(enemies.levelHpMult)}) × (1 + ${
  enemies.waveHpMult
} × (wave − 1)) × late × difficulty × region`;
const damageFormula = `Damage = base × (${formatEnemyLevelMult(enemies.levelDamageMult)}) × (1 + ${
  enemies.waveDamageMult
} × (wave − 1))${enemies.lateWaveDamageGrowth > 0 ? " × late" : ""} × difficulty × region`;
const lateFormula = `Late = 1 through wave ${enemies.lateWaveStartWave}; p waves past it, HP × (1 + ${
  enemies.lateWaveHpGrowth
}p + ${enemies.lateWaveHpGrowthQuadratic}p²)${
  enemies.lateWaveDamageGrowth > 0 ? ` and damage × (1 + ${enemies.lateWaveDamageGrowth}p)` : ""
}`;
const regionFormula = computed(() =>
  regionFactor.value === 1
    ? "Region = 1 on this map"
    : `Region grows evenly to ${formatStat(regionFactor.value, 2)} on this map over the first ${
        getGameContent().economy.regionRampWaves
      } waves`,
);
</script>

<template>
  <div class="help-tab-panel">
    <div class="help-slider-row">
      <label class="help-slider-label" for="help-enemy-wave">Wave</label>
      <input
        id="help-enemy-wave"
        class="help-slider"
        type="range"
        min="0"
        :max="waveStops.length - 1"
        step="1"
        v-model.number="waveStopIndex"
      />
      <span class="help-slider-value">Wave {{ wave }}</span>
    </div>

    <div class="wave-context">
      <span class="context-chip">{{ contextMapLabel }}</span>
      <span class="context-chip">Enemy level {{ contextLevel }}</span>
      <span class="context-chip">{{ contextUnitCount }} units</span>
      <span class="context-chip" :class="{ 'context-boss': contextBossCount > 0 }">
        {{ contextBossCount > 0 ? `Boss ×${contextBossCount}` : "No boss" }}
      </span>
      <span v-if="difficultyMult > 1" class="context-chip">Difficulty ×{{ formatStat(difficultyMult, 2) }}</span>
      <span class="context-detail">Spawns: {{ spawnableTypes.join(", ") }}</span>
    </div>

    <div class="stat-table-wrap">
      <table class="stat-table">
        <thead>
          <tr>
            <th class="sprite-col"></th>
            <th class="name-col">Enemy</th>
            <th>Health</th>
            <th>Damage</th>
            <th>Atk/s</th>
            <th>DPS</th>
            <th>Move</th>
            <th>Size</th>
            <th>Shield</th>
            <th>Armor</th>
            <th>Bounty</th>
            <th class="abilities-col">Notes</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in enemyRows" :key="row.type" :class="{ 'row-dim': !row.available }">
            <td class="sprite-cell">
              <span
                v-if="row.sprite"
                class="sprite"
                :style="{ color: row.color, width: `${row.spritePixels}px`, height: `${row.spritePixels}px` }"
                v-html="row.sprite"
              />
              <span v-else class="sprite sprite-fallback" :style="{ color: row.color }">
                {{ row.name.slice(0, 1) }}
              </span>
            </td>
            <td class="name-col"><span class="name-main">{{ row.name }}</span></td>
            <td class="num">{{ Math.round(row.hp) }}</td>
            <td class="num">{{ formatStat(row.damage) }}</td>
            <td class="num">{{ formatStat(row.attackSpeed) }}</td>
            <td class="num">{{ formatStat(row.dps) }}</td>
            <td class="num">{{ formatStat(row.moveSpeed) }}</td>
            <td class="num">{{ formatStat(row.size, 2) }}</td>
            <td class="num">{{ row.shield > 0 ? Math.round(row.shield) : "—" }}</td>
            <td class="num">{{ row.armor > 0 ? formatStat(row.armor) : "—" }}</td>
            <td class="num">{{ row.bounty }}</td>
            <td class="abilities-col">{{ row.notes }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <p class="help-footnote">
      {{ hpFormula }}. {{ damageFormula }}. {{ lateFormula }}. {{ regionFormula }}. Shield scales with health and absorbs damage first. Armor comes off every hit (down to {{ armorFloorPercent }}% of the hit) and grows with enemy level. Move is tiles per
      second, size is body diameter in tiles, and bounty is the gold dropped. Enemies attack towers and the base
      only while blocked, so Atk/s is their siege rate.
    </p>
  </div>
</template>

<style scoped>
.help-tab-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.help-slider-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.help-slider-label {
  font-size: var(--font-md);
  font-weight: bold;
  color: var(--color-text);
}

.help-slider {
  flex: 1;
  accent-color: var(--color-accent);
  cursor: pointer;
}

.help-slider-value {
  min-width: 70px;
  text-align: right;
  font-size: var(--font-md);
  color: var(--color-accent);
  font-family: var(--font-mono);
}

.wave-context {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.context-chip {
  padding: 3px 9px;
  border-radius: 6px;
  background: var(--color-surface-subtle);
  border: 1px solid var(--color-line);
  font-size: var(--font-sm);
  color: var(--color-text);
  white-space: nowrap;
}

.context-chip.context-boss {
  background: var(--color-danger-soft);
  border-color: var(--color-danger-border);
  color: var(--color-danger);
}

.context-detail {
  font-size: var(--font-xs);
  color: var(--color-text-dim);
}

.stat-table-wrap {
  overflow-x: auto;
}

.stat-table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--font-sm);
}

.stat-table th {
  text-align: left;
  font-size: var(--font-xs);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--color-text-dim);
  padding: 6px 8px;
  border-bottom: 1px solid var(--color-line-strong);
  white-space: nowrap;
}

.stat-table td {
  padding: 6px 8px;
  border-bottom: 1px solid var(--color-line);
  color: var(--color-text);
  vertical-align: middle;
}

.sprite-col {
  width: 70px;
}

.stat-table .sprite-cell {
  padding-block: 2px;
  text-align: center;
}

.sprite {
  display: inline-flex;
  vertical-align: middle;
  align-items: center;
  justify-content: center;
}

.sprite :deep(svg) {
  width: 100%;
  height: 100%;
}

.sprite-fallback {
  font-weight: bold;
}

.name-col {
  white-space: nowrap;
}

.name-main {
  color: var(--color-text);
  font-weight: 600;
}

.num {
  font-family: var(--font-mono);
  white-space: nowrap;
  text-align: right;
}

.abilities-col {
  color: var(--color-text-dim);
}

.row-dim td {
  opacity: 0.45;
}

.help-footnote {
  font-size: var(--font-xs);
  color: var(--color-text-dim);
  line-height: 1.5;
}
</style>
