import type { GameRunState } from "@/sim/GameRunState.js";
import type { PersistState } from "@/sim/PersistState.js";
import {
  type WaveGraphDot,
  waveGraphDotCapacity,
  waveGraphDotWidth,
  waveGraphIntervalSeconds,
} from "./SimulationSnapshot.js";

const baseHealthColorGreen = "#5ec46a";
const baseHealthColorYellow = "#ffd84d";
const baseHealthColorRed = "#e05548";

// The wave-graph base-health ramp: above half health reads green, above a quarter
// yellow, below that red.
export function baseHealthFillColor(healthRatio: number): string {
  if (healthRatio > 0.5) return baseHealthColorGreen;
  if (healthRatio > 0.25) return baseHealthColorYellow;
  return baseHealthColorRed;
}

interface TowerManagerRef {
  towers: { totalDamageDealt: number }[];
}

interface EnemyManagerRef {
  enemies: { hp: number }[];
}

export class WaveGraphTracker {
  private runState: GameRunState;
  private persistState: PersistState;
  private towerManager: TowerManagerRef;
  private enemyManager: EnemyManagerRef;
  private extraDamage: { totalDamageDealt: number } | null;

  private _gameTimeAccum: number = 0;
  private _dots: WaveGraphDot[] = [];
  private _containerWidth: number = 0;
  private _maxDots: number = 0;
  private _prevTotalDamage: number = 0;
  private _prevGems: number = 0;
  private _intervalDamage: number = 0;
  private _intervalGold: number = 0;
  private _intervalGems: number = 0;
  private _intervalMinBaseHealth: number = 0;
  private _waveStartThisInterval: boolean = false;
  private _lastKnownWave: number = 0;
  // Bumped whenever the dots array changes shape (push or front-trim) so the
  // serializer can ship the array only on the ticks where it actually changed,
  // not every posted frame. Mirrors the grid pathVersion gating.
  private _generation: number = 0;

  constructor(
    runState: GameRunState,
    persistState: PersistState,
    towerManager: TowerManagerRef,
    enemyManager: EnemyManagerRef,
    extraDamage: { totalDamageDealt: number } | null = null,
  ) {
    this.runState = runState;
    this.extraDamage = extraDamage;
    this.persistState = persistState;
    this.towerManager = towerManager;
    this.enemyManager = enemyManager;

    this._containerWidth = waveGraphDotWidth;
    this._maxDots = waveGraphDotCapacity(this._containerWidth);
    this.sampleBaseline();
  }

  // Dots report change since this sample. A restored checkpoint calls it again, or the
  // first dot would count the whole saved run's damage and the fresh map's lower health.
  sampleBaseline(): void {
    this._prevTotalDamage = this._sumTotalDamage();
    this._prevGems = this.persistState.gems;
    this._intervalMinBaseHealth = this.runState.baseHealth;
  }

  update(dt: number): void {
    this._gameTimeAccum += dt;

    const currentGems = this.persistState.gems;
    const gemDelta = currentGems - this._prevGems;
    if (gemDelta > 0) {
      this._intervalGems += gemDelta;
    }
    this._prevGems = currentGems;

    if (this.runState.baseHealth < this._intervalMinBaseHealth) {
      this._intervalMinBaseHealth = this.runState.baseHealth;
    }

    if (this._gameTimeAccum >= waveGraphIntervalSeconds) {
      this._flushInterval();
    }
  }

  onGoldBounty(amount: number): void {
    this._intervalGold += amount;
  }

  onWaveStart(wave: number): void {
    if (wave !== this._lastKnownWave) {
      this._waveStartThisInterval = true;
      this._lastKnownWave = wave;
    }
  }

  setContainerWidth(width: number): void {
    this._containerWidth = width;
    const newMaxDots = waveGraphDotCapacity(width);
    if (newMaxDots < this._maxDots) {
      this._dots.splice(0, this._dots.length - newMaxDots);
      // Trim changed the dot array shape; without a bump the delta serializer
      // would not ship the shortened window.
      this._generation++;
    }
    this._maxDots = newMaxDots;
  }

  // Read-only type-level view of the live dots array; callers must not mutate.
  getDots(): readonly WaveGraphDot[] {
    return this._dots;
  }

  getGeneration(): number {
    return this._generation;
  }

  dispose(): void {
    this._dots = [];
    this._generation++;
  }

  private _flushInterval(): void {
    const currentDamage = this._sumTotalDamage();
    this._intervalDamage = Math.max(0, currentDamage - this._prevTotalDamage);
    this._prevTotalDamage = currentDamage;

    const baseHealthColor = this._computeBaseHealthColor(this._intervalMinBaseHealth);
    // Enemy-HP sum is sampled once at flush time. A mid-interval peak that decays
    // before the flush is not recorded, which is acceptable for a 5s dot curve and
    // keeps per-tick update cost O(towers) instead of O(towers + enemies).
    const intervalPeakEnemyHp = this._sumEnemyHp();

    const dot: WaveGraphDot = {
      damage: Math.round(this._intervalDamage),
      peakEnemyHp: Math.round(intervalPeakEnemyHp),
      gold: Math.round(this._intervalGold),
      gems: Math.round(this._intervalGems),
      baseHealth: this._intervalMinBaseHealth,
      baseHealthColor,
      waveStart: this._waveStartThisInterval,
    };

    this._dots.push(dot);
    if (this._dots.length > this._maxDots) {
      this._dots.splice(0, this._dots.length - this._maxDots);
    }
    this._generation++;
    // Subtract one interval (not reset) so the leftover fraction keeps the dot
    // grid anchored to elapsed sim time instead of drifting by the flush frame.
    this._gameTimeAccum -= waveGraphIntervalSeconds;
    this._intervalDamage = 0;
    this._intervalGold = 0;
    this._intervalGems = 0;
    this._intervalMinBaseHealth = this.runState.baseHealth;
    this._waveStartThisInterval = false;
  }

  private _computeBaseHealthColor(baseHealth: number): string {
    const maxBase = this.runState.maxBaseHealth || 1;
    return baseHealthFillColor(maxBase > 0 ? baseHealth / maxBase : 0);
  }

  private _sumTotalDamage(): number {
    let total = 0;
    for (const tower of this.towerManager.towers) {
      total += tower.totalDamageDealt;
    }
    if (this.extraDamage) total += this.extraDamage.totalDamageDealt;
    return total;
  }

  private _sumEnemyHp(): number {
    let total = 0;
    for (const enemy of this.enemyManager.enemies) {
      total += enemy.hp;
    }
    return total;
  }
}
