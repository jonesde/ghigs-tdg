import { getGameContent } from "@/content/gameContent.js";

// The last position of the difficulty slider.
export function maxDifficultyTick(): number {
  const { difficultyMultMin, difficultyMultMax, difficultyMultTick } = getGameContent().economy;
  return (difficultyMultMax - difficultyMultMin) / difficultyMultTick;
}

export function clampDifficultyTick(tick: number): number {
  return Math.min(maxDifficultyTick(), Math.max(0, tick));
}
