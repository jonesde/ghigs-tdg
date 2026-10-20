import { Application, Container } from "pixi.js";
import { getGameContent } from "@/content/gameContent.js";
import { GRID_TILE_SIZE } from "@/content/gridConstants.js";
import type { ViewRect } from "@/render/svg/viewBoxTween.js";
import type { EnemyVisualMeta, MapThemeData, TowerVisualMeta } from "@/render/themes/index.js";
import type { RenderParticle } from "@/sim/ParticleSystem.js";
import type { SimulationSnapshot } from "@/sim/SimulationSnapshot.js";
import { CombatEffectsLayer } from "./CombatEffectsLayer.js";
import { EnemySpriteLayer } from "./EnemySpriteLayer.js";
import { createGlowTextures, destroyGlowTextures, type GlowTextures } from "./glowTextures.js";
import { SnapshotClock } from "./interpolation.js";
import { TowerSpriteLayer } from "./TowerSpriteLayer.js";
import { buildThemeTextures, destroyThemeTextures, type ThemeTextureSet } from "./themeTextures.js";

const baseShakeSeconds = 0.18;
const baseShakeMaxPixels = 2.5;

export interface WorldThemeInput {
  theme: MapThemeData | null;
  defaultEnemyVisuals: Record<string, EnemyVisualMeta>;
  defaultTowerVisuals: Record<string, TowerVisualMeta>;
}

export interface WorldFrameInput {
  snapshot: SimulationSnapshot;
  animDt: number;
  particles: RenderParticle[];
  baseCenter: { x: number; y: number } | null;
}

// The WebGL world between the ground SVG (tiles, sites) and the overlay SVG (input,
// selection, previews). It draws everything that moves, so it alone needs
// interpolation, and it maps world units to pixels exactly the way the SVG viewBox
// does with preserveAspectRatio="xMidYMid meet", so the three layers line up.
export class PixiWorldRenderer {
  private application: Application | null = null;
  private world = new Container();
  private clock = new SnapshotClock();
  private glow: GlowTextures | null = null;
  private themeTextures: ThemeTextureSet | null = null;
  private enemies: EnemySpriteLayer | null = null;
  private towers: TowerSpriteLayer | null = null;
  private effects: CombatEffectsLayer | null = null;
  private disposed = false;
  private lastBaseHealth: number | null = null;
  private lastStandFiredAt: number | null = null;
  private shakeSeconds = 0;
  private shakeStrength = 0;
  private viewRect: ViewRect | null = null;

  async init(host: HTMLElement, themeInput: WorldThemeInput): Promise<boolean> {
    const application = new Application();
    try {
      await application.init({
        resizeTo: host,
        backgroundAlpha: 0,
        antialias: true,
        autoStart: false,
        resolution: Math.min(2, window.devicePixelRatio || 1),
        autoDensity: true,
        preference: "webgl",
      });
    } catch (error) {
      console.error("WebGL world renderer unavailable", error);
      return false;
    }
    if (this.disposed) {
      application.destroy(true);
      return false;
    }
    this.application = application;
    application.canvas.classList.add("game-world-canvas");
    host.appendChild(application.canvas);
    application.stage.addChild(this.world);

    this.glow = createGlowTextures();
    this.themeTextures = await buildThemeTextures(
      themeInput.theme,
      themeInput.defaultEnemyVisuals,
      themeInput.defaultTowerVisuals,
    );
    if (this.disposed) return false;
    this.enemies = new EnemySpriteLayer(this.themeTextures, this.glow);
    this.towers = new TowerSpriteLayer(this.themeTextures, this.glow);
    this.effects = new CombatEffectsLayer(this.glow);
    this.world.addChild(
      this.towers.bodies,
      this.enemies.shadows,
      this.enemies.ground,
      this.effects.trails,
      this.effects.projectiles,
      this.enemies.air,
      this.towers.flashes,
      this.effects.particles,
      this.effects.arcs,
      this.enemies.pops,
      this.towers.marks,
      this.enemies.bars,
      this.enemies.labels,
    );
    return true;
  }

  get ready(): boolean {
    return this.application !== null && this.enemies !== null;
  }

  // Pixi's resizeTo only listens for window resizes; the play area also changes
  // size when the HUD wraps, so the host's own ResizeObserver calls this.
  resize(): void {
    this.application?.resize();
  }

  setViewRect(rect: ViewRect | null): void {
    const application = this.application;
    if (!application || !rect || rect.width <= 0 || rect.height <= 0) return;
    const viewportWidth = application.screen.width;
    const viewportHeight = application.screen.height;
    const scale = Math.min(viewportWidth / rect.width, viewportHeight / rect.height);
    this.viewRect = rect;
    this.world.scale.set(scale);
    // A base hit nudges only the moving world, never the ground or the click
    // surface, and only by a few pixels, so aiming is unaffected.
    const shake = this.shakeSeconds > 0 ? this.shakeStrength * (this.shakeSeconds / baseShakeSeconds) : 0;
    this.world.position.set(
      (viewportWidth - rect.width * scale) / 2 - rect.originX * scale + (Math.random() * 2 - 1) * shake,
      (viewportHeight - rect.height * scale) / 2 - rect.originY * scale + (Math.random() * 2 - 1) * shake,
    );
  }

  render(frame: WorldFrameInput): void {
    const application = this.application;
    const enemies = this.enemies;
    const towers = this.towers;
    const effects = this.effects;
    if (!application || !enemies || !towers || !effects) return;
    const now = performance.now();
    const snapshot = frame.snapshot;
    if (this.clock.observe(snapshot.frameId, now)) {
      this.noteBaseHealth(snapshot.meta.baseHealth, snapshot.meta.maxBaseHealth);
      const firedAt = snapshot.meta.lastStandFiredAt ?? null;
      if (firedAt !== null && firedAt !== this.lastStandFiredAt && frame.baseCenter) {
        const settings = getGameContent().towers.baseDefense.lastStand;
        const levelSteps = (snapshot.meta.baseDefense?.level ?? 1) - 1;
        const reach = (settings.radiusTiles + settings.radiusTilesPerLevel * levelSteps) * GRID_TILE_SIZE;
        enemies.addShockwave(frame.baseCenter.x, frame.baseCenter.y, reach);
        this.shakeStrength = baseShakeMaxPixels;
        this.shakeSeconds = baseShakeSeconds;
      }
      this.lastStandFiredAt = firedAt;
      enemies.ingest(snapshot.enemies);
      const baseDefense = snapshot.meta.baseDefense;
      towers.ingest(snapshot.towers, baseDefense?.sentries ?? [], baseDefense?.level ?? 1, frame.baseCenter);
      effects.ingest(
        snapshot.projectiles,
        snapshot.lightningEffects,
        snapshot.stunEffects,
        snapshot.meta.simSeconds ?? 0,
      );
    }
    // A paused run posts no snapshots, so the blend settles at 1 and holds still.
    const blend = this.clock.blend(now);
    this.shakeSeconds = Math.max(0, this.shakeSeconds - frame.animDt);
    if (this.viewRect) this.setViewRect(this.viewRect);
    enemies.draw(blend, frame.animDt);
    towers.draw(blend, frame.animDt);
    effects.draw(blend, frame.animDt, frame.particles, (enemyId) => enemies.positionOf(enemyId, blend));
    application.render();
  }

  private noteBaseHealth(baseHealth: number, maxBaseHealth: number): void {
    const previous = this.lastBaseHealth;
    this.lastBaseHealth = baseHealth;
    if (previous === null || baseHealth >= previous || maxBaseHealth <= 0) return;
    const lostFraction = (previous - baseHealth) / maxBaseHealth;
    this.shakeStrength = Math.min(baseShakeMaxPixels, 1 + lostFraction * 40);
    this.shakeSeconds = baseShakeSeconds;
  }

  // A new run (map load) starts every entity from its own position instead of
  // easing in from wherever the previous run left it.
  resetMotion(): void {
    this.clock.reset();
    this.lastBaseHealth = null;
  }

  dispose(): void {
    this.disposed = true;
    this.enemies?.dispose();
    this.towers?.dispose();
    this.effects?.dispose();
    if (this.themeTextures) destroyThemeTextures(this.themeTextures);
    if (this.glow) destroyGlowTextures(this.glow);
    this.application?.destroy(true, { children: true });
    this.application = null;
    this.enemies = null;
    this.towers = null;
    this.effects = null;
  }
}
