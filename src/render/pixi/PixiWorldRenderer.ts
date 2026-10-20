import { Application, Container } from "pixi.js";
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
    this.world.scale.set(scale);
    this.world.position.set(
      (viewportWidth - rect.width * scale) / 2 - rect.originX * scale,
      (viewportHeight - rect.height * scale) / 2 - rect.originY * scale,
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
    enemies.draw(blend);
    towers.draw(blend, frame.animDt);
    effects.draw(blend, frame.animDt, frame.particles, (enemyId) => enemies.positionOf(enemyId, blend));
    application.render();
  }

  // A new run (map load) starts every entity from its own position instead of
  // easing in from wherever the previous run left it.
  resetMotion(): void {
    this.clock.reset();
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
