// @ts-nocheck
import { mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { it } from "vitest";
import { type BalanceRunResult, runBalance, type UnlockProfile } from "./balanceRunner";
import { defaultVariants, greedyBots } from "./greedyBot";
import { standardBots } from "./strategyBot";

// Matrix selection comes from the environment so one config serves quick checks
// and full sweeps: BALANCE_BOTS=balanced,baseRush BALANCE_MAPS=0,12 BALANCE_PROFILES=mid
function listFromEnv(name: string, fallback: string): string[] {
  return (process.env[name] ?? fallback)
    .split(",")
    .map((entry) => entry.trim())
    .filter((entry) => entry.length > 0);
}

function median(sorted: number[]): number {
  const middle = sorted.length >> 1;
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

function cellRow(results: BalanceRunResult[]): string {
  const waves = results.map((result) => result.finalWave).sort((left, right) => left - right);
  const mean = waves.reduce((sum, wave) => sum + wave, 0) / waves.length;
  const { bot, mapIndex, profile } = results[0];
  return [
    bot.padEnd(18),
    `map ${String(mapIndex).padStart(2)}`,
    profile.padEnd(5),
    `seeds ${results.length}`,
    `mean ${mean.toFixed(1)}`,
    `median ${median(waves)}`,
    `min ${waves[0]}`,
    `max ${waves[waves.length - 1]}`,
    `wins ${results.filter((result) => result.victory).length}`,
  ].join("  ");
}

function summaryRow(result: BalanceRunResult): string {
  const lastWave = result.waves[result.waves.length - 1];
  const totals = result.waves.reduce(
    (sum, wave) => {
      sum.earned += wave.goldEarned;
      sum.base += wave.goldSpent.base;
      sum.towers += wave.goldSpent.build + wave.goldSpent.upgrade;
      return sum;
    },
    { earned: 0, base: 0, towers: 0 },
  );
  const mix = Object.entries(result.towerMix)
    .map(([type, count]) => `${type}:${count}`)
    .join(" ");
  return [
    result.bot.padEnd(18),
    `map ${String(result.mapIndex).padStart(2)}`,
    result.profile.padEnd(5),
    `wave ${String(result.finalWave).padStart(3)}${result.victory ? " WIN" : "    "}`,
    `earned ${String(Math.round(totals.earned)).padStart(7)}`,
    `towers ${String(Math.round(totals.towers)).padStart(7)}`,
    `base ${String(Math.round(totals.base)).padStart(6)}`,
    `dps t/b ${Math.round(lastWave?.towerPaperDps ?? 0)}/${Math.round(lastWave?.basePaperDps ?? 0)}`,
    `${(result.wallMs / 1000).toFixed(1)}s`,
    mix,
  ].join("  ");
}

it("runs the balance matrix", () => {
  const botNames = listFromEnv("BALANCE_BOTS", "baseRush,sniperMarksman,lightningOverload,balanced");
  const mapIndexes = listFromEnv("BALANCE_MAPS", "0").map(Number);
  const profiles = listFromEnv("BALANCE_PROFILES", "mid") as UnlockProfile[];
  const maxWave = Number(process.env.BALANCE_MAX_WAVE ?? 100);
  const difficultyTick = Number(process.env.BALANCE_DIFFICULTY_TICK ?? 0);
  // BALANCE_SEEDS=8 plays each cell with 8 different sets of waves; the first is the map's own.
  const seedCount = Math.max(1, Number(process.env.BALANCE_SEEDS ?? 1));
  // BALANCE_VARIANTS=basic:A,ice:A overrides the specialization the greedy bots take.
  const variants = { ...defaultVariants };
  for (const entry of listFromEnv("BALANCE_VARIANTS", "")) {
    const [towerType, variant] = entry.split(":");
    variants[towerType] = variant;
  }
  const variantTag = process.env.BALANCE_VARIANTS ? `-${process.env.BALANCE_VARIANTS.replace(/[:,]/g, "")}` : "";
  const outputDir = resolve(__dirname, "../../tmp/balance");
  mkdirSync(outputDir, { recursive: true });

  const rows: string[] = [];
  for (const profile of profiles) {
    for (const mapIndex of mapIndexes) {
      for (const botName of botNames) {
        const results: BalanceRunResult[] = [];
        for (let waveSeedOffset = 0; waveSeedOffset < seedCount; waveSeedOffset++) {
          const bot = [...standardBots(), ...greedyBots(variants)].find((candidate) => candidate.name === botName);
          if (!bot) throw new Error(`unknown bot ${botName}`);
          const result = runBalance({ bot, mapIndex, profile, maxWave, difficultyTick, waveSeedOffset });
          results.push(result);
          const seedTag = waveSeedOffset > 0 ? `-s${waveSeedOffset}` : "";
          writeFileSync(
            resolve(outputDir, `${botName}${variantTag}-map${mapIndex}-${profile}-d${difficultyTick}${seedTag}.json`),
            JSON.stringify(result, null, 1),
          );
          rows.push(summaryRow(result));
        }
        if (seedCount > 1) rows.push(cellRow(results));
        console.log(rows.slice(seedCount > 1 ? -seedCount - 1 : -1).join("\n"));
      }
    }
  }
  writeFileSync(resolve(outputDir, process.env.BALANCE_SUMMARY ?? "summary.txt"), `${rows.join("\n")}\n`);
});
