<template>
  <div class="svg-wrapper" :style="{ backgroundColor: regionGround.void }">
    <!-- Ground: terrain and path only. Nothing in it animates or follows towers and sites. -->
    <svg class="ground-svg" xmlns="http://www.w3.org/2000/svg" :viewBox="mapViewBox" :style="groundStyle"
         preserveAspectRatio="none" aria-hidden="true">
      <defs v-html="groundDefsContent"></defs>
      <g class="terrain-layer" v-html="groundContent"></g>
    </svg>
    <!-- Props on the ground, a painted layer the camera moves like the terrain. In the terrain SVG
         a tower that hides a prop would repaint the textures under it. -->
    <svg class="decoration-svg" xmlns="http://www.w3.org/2000/svg" :viewBox="mapViewBox" :style="groundStyle"
         preserveAspectRatio="none" aria-hidden="true">
      <g ref="decorationLayer" class="decoration-layer"></g>
    </svg>
    <div class="ground-vignette"></div>
    <!-- Board objects: everything that stands on the ground under the WebGL world. Its own SVG,
         so the pulsing spawn and site marks never repaint the terrain. -->
    <svg ref="boardObjectsSvg" class="game-svg board-objects-svg" xmlns="http://www.w3.org/2000/svg"
         :viewBox="displayedViewBox" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
      <defs v-html="symbolDefsContent"></defs>
      <defs v-html="svgUnitsDrawn ? unitSymbolsContent : ''"></defs>
      <g class="camera-wrapper">
        <g ref="buildMarkLayer" class="build-mark-layer"></g>
        <g class="base-layer" v-html="baseContent"></g>
        <g ref="spawnLayer" class="spawn-layer"></g>
        <g ref="siteLayer" class="site-layer"></g>
        <g class="progressive-ghost" v-html="progressiveGhost"></g>
      </g>
    </svg>
    <!-- WebGL world: everything that moves (PixiWorldRenderer appends its canvas). -->
    <div ref="worldHost" class="world-host"></div>
    <!-- Overlay: pointer input plus selection, previews, and labels. It also hosts
         the SVG entity layers when WebGL is unavailable or ?renderer=svg is set. -->
    <svg ref="svgRoot" class="game-svg overlay-svg" xmlns="http://www.w3.org/2000/svg"
         :class="{ panning: panActive }" :viewBox="displayedViewBox" preserveAspectRatio="xMidYMid meet"
         @mousemove="onMouseMove" @click="onClick" @mousedown="onMouseDown" @wheel.prevent="onWheel"
          @contextmenu.prevent @mouseleave="onSvgMouseLeave">
      <g ref="worldLayer" class="camera-wrapper">
        <g ref="entityLayer" class="entity-layer"></g>
        <g ref="uiOverlayLayer" class="ui-overlay-layer"></g>
        <g ref="projectileLayer" class="projectile-layer"></g>
        <g ref="effectLayer" class="effect-layer"></g>
      </g>
    </svg>
    <div v-if="siteHoverTextValue && siteHoverStyle" class="site-hover" :style="siteHoverStyle">
      <span class="site-hover-title">{{ siteHoverTextValue.title }}</span>
      <span v-for="line in siteHoverTextValue.lines" :key="line" class="site-hover-line">{{ line }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, shallowRef, toRaw, watch } from "vue";
import { useRouter } from "vue-router";
import { forgetRelayRun } from "@/commanders/relay.js";
import { currentBuildTile } from "@/composables/buildTile.js";
import { useInput } from "@/composables/Input.js";
import { leaveGame } from "@/composables/leaveRun.js";
import { progressivePlacementCommand, rotateProgressiveBlockAt } from "@/composables/progressivePlacement.js";
import { getGameContent } from "@/content/gameContent.js";
import { type TowerId, TowerIds } from "@/content/towerIds.js";
import { perfEnabled } from "@/perfSession.js";
import { PixiWorldRenderer } from "@/render/pixi/PixiWorldRenderer.js";
import { svgRendererForced } from "@/render/rendererChoice.js";
import { RenderLoop } from "@/render/renderLoop.js";
import { fitFrame, frameFromCenter, TILE_SIZE, wheelZoomFactor } from "@/render/svg/cameraFrame.js";
import {
  baseSelectionStale,
  type ClickEffectInput,
  clickHasEffect,
  decideRightClickAction,
  rightPressIsClick,
} from "@/render/svg/clickHasEffect.js";
import { EffectManager } from "@/render/svg/EffectManager.js";
import { EnemyManager } from "@/render/svg/EnemyManager.js";
import { GroundDecorationLayer } from "@/render/svg/GroundDecorationLayer.js";
import { groundLayerStyle, groundRepaintDelayMs, needsRepaintAtOnce, viewScale } from "@/render/svg/groundPlacement.js";
import { MapSiteLayer, siteGlyphMarkup } from "@/render/svg/MapSiteLayer.js";
import { ParticleManager } from "@/render/svg/ParticleManager.js";
import { ProjectileManager } from "@/render/svg/ProjectileManager.js";
import { SpawnManager } from "@/render/svg/SpawnManager.js";
import {
  type SiteHoverRef,
  type SiteHoverSites,
  siteHoverAt,
  siteHoverAtTile,
  siteHoverText,
} from "@/render/svg/siteHover.js";
import { isNewSnapshotRendered, snapshotAnimDt } from "@/render/svg/snapshotAnimDt.js";
import { TowerManager } from "@/render/svg/TowerManager.js";
import { UiOverlayManager } from "@/render/svg/UiOverlayManager.js";
import { useSvgStaticContent } from "@/render/svg/useSvgStaticContent.js";
import {
  easeOutCubic,
  formatViewRect,
  interpolateViewRect,
  VIEW_BOX_TWEEN_MS,
  type ViewRect,
} from "@/render/svg/viewBoxTween.js";
import type { EnemyVisualMeta, TowerVisualMeta } from "@/render/themes/index.js";
import { buildSimThemeBundle, type ThemeBundle } from "@/render/themes/simThemeBundle.js";
import { setCommandDispatcher } from "@/sim/commandBus.js";
import { customProgressiveMapIndex, GameState } from "@/sim/GameRunState.js";
import { Grid } from "@/sim/grid/Grid.js";
import {
  boardToGeneratedMap,
  boardWithPlayerStamp,
  progressiveBlockWorldCorner,
  progressiveConfigFromMap,
  replayProgressiveBoard,
  sitesAtRotation,
} from "@/sim/grid/ProgressiveMap.js";
import {
  collectWorldKeys,
  packageClickRadiusTiles,
  planSitesForStampedBoard,
  playerPlacedBlockCount,
  progressiveStampIndex,
  stampWorldKeysForBlock,
} from "@/sim/mapSites.js";
import { ParticleSystem } from "@/sim/ParticleSystem.js";
import type { PersistState } from "@/sim/PersistState.js";
import {
  type GhigsPerfReadout,
  publishGhigsPerf,
  type RenderPerfSample,
  spanEnd,
  spanStart,
  type WorkerPerfSample,
} from "@/sim/perfTrace.js";
import type { BonusOffer } from "@/sim/runBonuses.js";
import type { SimulationSnapshot } from "@/sim/SimulationSnapshot.js";
import { resetSnapshotMirror, SnapshotStore } from "@/sim/SnapshotStore.js";
import { baseSelectionId } from "@/sim/towers/BaseDefense.js";
import { buildCost } from "@/sim/towers/towerEconomy.js";
import { WorkerCommandDispatcher } from "@/sim/WorkerCommandDispatcher.js";
import GameWorker from "@/sim/WorkerEntry.ts?worker";
import type { WorkerToMainMessage } from "@/sim/WorkerProtocol.js";
import { MainThreadHostBindings } from "@/sim-adapters/MainThreadHostBindings.js";
import { SoundManager } from "@/sound/SoundManager.js";
import { useGameStore } from "@/stores/game.js";
import { useMapThemeStore } from "@/stores/mapTheme.js";
import { usePersistStore } from "@/stores/persist.js";
import { useUiStore } from "@/stores/ui.js";
import { progressivePatternMarkup } from "./progressivePreview.js";

const svgRoot = ref<SVGSVGElement | null>(null);
const boardObjectsSvg = ref<SVGSVGElement | null>(null);
const worldHost = ref<HTMLDivElement | null>(null);
const decorationLayer = ref<SVGGElement | null>(null);
const buildMarkLayer = ref<SVGGElement | null>(null);
const worldLayer = ref<SVGGElement | null>(null);
const spawnLayer = ref<SVGGElement | null>(null);
const entityLayer = ref<SVGGElement | null>(null);
const siteLayer = ref<SVGGElement | null>(null);
const uiOverlayLayer = ref<SVGGElement | null>(null);
const projectileLayer = ref<SVGGElement | null>(null);
const effectLayer = ref<SVGGElement | null>(null);

const gameStore = useGameStore();
const persistStore = usePersistStore();
const router = useRouter();
const uiStore = useUiStore();
const themeStore = useMapThemeStore();

const { symbolDefsContent, unitSymbolsContent, groundDefsContent, groundContent, baseContent, regionGround } =
  useSvgStaticContent(
    computed(() => gameStore.map),
    computed(() => gameStore.grid),
  );

// Last pointer world position while over the SVG (null after mouseleave), so a
// keyboard build-tile step can re-resolve the site tooltip at the pointer.
const mouseWorldPos = ref<{ x: number; y: number } | null>(null);

// Custom tooltip over a map site. Client offsets are relative to .svg-wrapper,
// so the tooltip sits with the pointer without reaching into the camera math.
const siteHoverState = ref<{ site: SiteHoverRef; offsetX: number; offsetY: number } | null>(null);

// The active theme's optional map site art; null when the theme ships none, in
// which case MapSiteLayer draws its procedural marks.
const activeSiteArt = computed(() => themeStore.activeTheme?.sites ?? null);

const siteHoverSites = computed<SiteHoverSites>(() => ({
  drops: gameStore.supplyDrops,
  caches: gameStore.mapCaches,
  buildings: gameStore.mapBuildings,
}));

// Resolved from the live site lists every time they or the wave change, so a
// cache broken open under the pointer refreshes its copy and a consumed site
// drops the tooltip without a separate clear path.
const siteHoverTextValue = computed(() => {
  const state = siteHoverState.value;
  if (!state || gameStore.bonusPicker || panActive.value) return null;
  return siteHoverText(state.site, siteHoverSites.value, gameStore.currentWave);
});

const siteHoverStyle = computed(() => {
  const state = siteHoverState.value;
  const text = siteHoverTextValue.value;
  if (!state || !text) return null;
  const wrapper = svgRoot.value?.parentElement;
  const boxWidth = 250;
  const boxHeight = 36 + text.lines.length * 18;
  const maxX = (wrapper?.clientWidth ?? 1200) - boxWidth - 8;
  const maxY = (wrapper?.clientHeight ?? 800) - boxHeight - 8;
  const left = Math.max(8, Math.min(state.offsetX + 14, maxX));
  const top = Math.max(8, Math.min(state.offsetY + 18, maxY));
  return { left: `${left}px`, top: `${top}px` };
});

const buildPreviewTilePos = computed(() =>
  gameStore.selectedTowerType ? currentBuildTile(gameStore.grid, gameStore.hoverTile) : null,
);

function currentBuildCost(towerType: TowerId): number {
  return buildCost(towerType, persistStore.generalAddons?.sellActive, gameStore.buildSurcharge);
}

const buildPreviewValid = computed(() => {
  const pos = buildPreviewTilePos.value;
  if (!pos || !gameStore.grid) return false;
  if (!gameStore.selectedTowerType) return false;
  return (
    gameStore.grid.canBuild(pos.tileX, pos.tileY) && gameStore.gold >= currentBuildCost(gameStore.selectedTowerType)
  );
});

const buildRangeTiles = computed((): number | null => {
  const towerType = gameStore.selectedTowerType;
  const tile = buildPreviewTilePos.value;
  if (!towerType || !tile) return null;
  const baseRange = getGameContent().towers.base[towerType]?.range ?? 3.5;
  const rangeTier = persistStore.generalAddons?.terrainHeightRangeBonus;
  if (typeof rangeTier !== "number") return baseRange;
  const terrainHeight = gameStore.grid?.getHeight(tile.tileX, tile.tileY) || 1;
  const bonusPerHeight = getGameContent().economy.terrainHeightRangeBonus[rangeTier] || 0;
  return baseRange + bonusPerHeight * terrainHeight;
});

const displayedViewBox = ref<string | undefined>(undefined);
const panActive = ref(false);

const ghostOffer: BonusOffer = ["smallPurse", "largePurse", "sharpened"];

const progressiveGhost = computed(() => {
  if (!gameStore.progressivePlacementHold || !gameStore.map) return "";
  const currentMap = gameStore.map;
  const config = progressiveConfigFromMap(currentMap);
  const templateIndex = gameStore.progressiveOffer[gameStore.progressiveSelectedOffer];
  if (!config || templateIndex === undefined) return "";
  const replayed = replayProgressiveBoard(config, gameStore.progressivePlacements);
  const sites = sitesAtRotation(replayed.board, replayed.catalog, templateIndex, gameStore.progressiveRotation);
  const selectedSite = gameStore.progressiveSelectedSite;
  const regionVisual = themeStore.getRegionVisual(currentMap.regionId ?? 0);
  const blockMarkup = sites
    .map((site) => {
      const corner = progressiveBlockWorldCorner(site.blockX, site.blockY, TILE_SIZE);
      const selected =
        selectedSite !== null && selectedSite.blockX === site.blockX && selectedSite.blockY === site.blockY;
      return progressivePatternMarkup(
        replayed.catalog,
        templateIndex,
        gameStore.progressiveRotation,
        corner.x,
        corner.y,
        TILE_SIZE,
        selected,
        regionVisual,
      );
    })
    .join("");
  return blockMarkup + previewNewSites(config, templateIndex, replayed.board, replayed.catalog);
});

function previewNewSites(
  config: NonNullable<ReturnType<typeof progressiveConfigFromMap>>,
  templateIndex: number,
  board: ReturnType<typeof replayProgressiveBoard>["board"],
  catalog: ReturnType<typeof replayProgressiveBoard>["catalog"],
): string {
  const selected = gameStore.progressiveSelectedSite;
  const currentGrid = gameStore.grid;
  if (!selected || !currentGrid) return "";
  const stamped = boardWithPlayerStamp(
    board,
    catalog,
    templateIndex,
    gameStore.progressiveRotation,
    selected.blockX,
    selected.blockY,
  );
  if (!stamped) return "";
  const nextMap = boardToGeneratedMap(config, stamped, catalog);
  const nextGrid = new Grid(nextMap);
  const previousWorldKeys = collectWorldKeys(currentGrid);
  const shiftX = Math.round((currentGrid.worldOriginX - nextGrid.worldOriginX) / currentGrid.tileSize);
  const shiftY = Math.round((currentGrid.worldOriginY - nextGrid.worldOriginY) / currentGrid.tileSize);
  const buildings = gameStore.mapBuildings.map((building) => ({
    id: building.id,
    kind: building.kind,
    tileX: building.tileX + shiftX,
    tileY: building.tileY + shiftY,
    active: building.active,
  }));
  const caches = gameStore.mapCaches.map((cache) => ({
    id: cache.id,
    tileX: cache.tileX + shiftX,
    tileY: cache.tileY + shiftY,
    hp: cache.hp,
    maxHp: cache.maxHp,
    offer: cache.offer,
    unlocked: cache.unlocked,
  }));
  const plan = planSitesForStampedBoard({
    grid: nextGrid,
    map: { seed: nextMap.seed, regionId: nextMap.regionId, level: nextMap.level, style: nextMap.style },
    buildings,
    caches,
    previousWorldKeys,
    placedBlocks: progressiveStampIndex(config.entryCount, playerPlacedBlockCount(gameStore.progressivePlacements) + 1),
    stampWorldKeys: stampWorldKeysForBlock(nextGrid, selected.blockX, selected.blockY),
    rollOffer: () => ghostOffer,
  });
  return siteGlyphMarkup([], plan.caches, plan.buildings, gameStore.currentWave, activeSiteArt.value);
}

// WebGL world renderer; null when the run renders entities through the SVG
// managers instead (no WebGL, or ?renderer=svg for comparison and debugging).
let worldRenderer: PixiWorldRenderer | null = null;
const forceSvgRenderer = svgRendererForced();
// The SVG managers are the only users of the tower and enemy symbols, which are most of a theme.
const svgUnitsDrawn = ref(forceSvgRenderer);
let enemyManager!: EnemyManager;
let towerManager!: TowerManager;
let projectileManager!: ProjectileManager;
let particleManager!: ParticleManager;
// Finding 7: particles are a render-only main-thread effect. The worker ships
// sparse spawn requests (particleSpawns); the main thread owns this ParticleSystem,
// advances it once per rendered snapshot (gated on the game clock), and feeds the
// render ParticleManager.
const mainParticleSystem = new ParticleSystem();
let effectManager!: EffectManager;
let uiOverlayManager!: UiOverlayManager;
let spawnManager!: SpawnManager;
let groundDecorationLayer: GroundDecorationLayer | null = null;
let mapSiteLayer: MapSiteLayer | null = null;
// Last (frameId, workerGeneration) pair rendered by the render loop. Animation
// dt applies only when a new snapshot renders, because the ack gate can hold
// one snapshot across multiple rAF frames (see snapshotAnimDt).
let lastRenderedFrameId: number | null = null;
let lastRenderedWorkerGeneration: number | null = null;
let lastRenderedSimSeconds: number | null = null;

// perfEnabled is the first-load latch (see perfSession.ts). The worker hears it
// through the init message. Off means the render loop does not call performance.now().
let latestWorkerPerf: WorkerPerfSample | null = null;
let perfLogAt = 0;
let perfFrames = 0;
let lastRafAt = 0;
let lastLoggedDroppedSimSeconds = 0;

// Set when the component unmounts (route change), which also stops the render loop, so
// a late frame or worker message never touches managers that have been disposed.
let disposed = false;
let workerReady = false;
const renderLoop = new RenderLoop(renderFrame);

// Monotonic id source for click commands dispatched to the dispatcher. The
// dispatcher reassigns ids when undefined; click handlers always supply their
// own so each click carries a distinct commandId for tracing.
let nextClickCommandId = 1;
// Separate id source for sell-confirm-initiated executeSell commands (fix #7).
let nextConfirmCommandId = 1;
// One-shot latch for the build-mode base deselect: while the worker-confirmed
// snapshot still holds the base selection with the hover off the base tile, the
// render loop dispatches action:selectTower(null) exactly once. It clears when
// the worker's ack lands or the hover returns to the base, so a single deselect
// is ever in flight.
let baseDeselectQueued = false;

// Cached inverse CTM. Recomputed when the viewBox string or the element size changes.
let cachedInverseCtm: DOMMatrix | null = null;
let cachedViewBox = "";
let cachedViewW: number = 0;
let cachedViewH: number = 0;

const targetViewRect = computed((): ViewRect | null => {
  const map = gameStore.map;
  if (!map) return null;
  return {
    originX: (map.originTileX ?? 0) * TILE_SIZE,
    originY: (map.originTileY ?? 0) * TILE_SIZE,
    width: map.width * TILE_SIZE,
    height: map.height * TILE_SIZE,
  };
});

const displayedRect = shallowRef<ViewRect | null>(null);
let viewBoxFrame: number | null = null;
let tweenStartedAt = 0;
let tweenFrom: ViewRect | null = null;
let tweenTo: ViewRect | null = null;
let snappedMapIndex: number | null = null;
let lastFitMapRect: ViewRect | null = null;
let lastFitViewportWidth = 0;
let lastFitViewportHeight = 0;

function assignDisplayedRect(rect: ViewRect): void {
  displayedRect.value = rect;
  const formatted = formatViewRect(rect);
  displayedViewBox.value = formatted;
  svgRoot.value?.setAttribute("viewBox", formatted);
  boardObjectsSvg.value?.setAttribute("viewBox", formatted);
  worldRenderer?.setViewRect(rect);
  cachedInverseCtm = null;
  cachedViewBox = formatted;
}

const mapViewBox = computed(() => (targetViewRect.value ? formatViewRect(targetViewRect.value) : undefined));
const groundScale = computed(() => viewScale(displayedRect.value, gameStore.viewport.width, gameStore.viewport.height));
const paintedGroundScale = ref(0);
const groundStyle = computed(() =>
  groundLayerStyle(
    targetViewRect.value,
    displayedRect.value,
    gameStore.viewport.width,
    gameStore.viewport.height,
    paintedGroundScale.value,
  ),
);
let groundRepaintTimer: ReturnType<typeof setTimeout> | undefined;

// A zoom stretches the painted terrain first and sharpens it once the zoom rests.
watch(
  groundScale,
  (scale) => {
    clearTimeout(groundRepaintTimer);
    if (scale <= 0) return;
    if (needsRepaintAtOnce(scale, paintedGroundScale.value)) paintedGroundScale.value = scale;
    else groundRepaintTimer = setTimeout(() => (paintedGroundScale.value = scale), groundRepaintDelayMs);
  },
  { immediate: true },
);

function cameraFrameRect(): ViewRect | null {
  const viewport = gameStore.viewport;
  const camera = gameStore.camera;
  if (viewport.width <= 0 || viewport.height <= 0 || camera.viewHeight <= 0) return null;
  return frameFromCenter(camera.centerX, camera.centerY, camera.viewHeight, viewport.width, viewport.height);
}

function publishCameraFrame(): void {
  const rect = cameraFrameRect();
  if (!rect) return;
  assignDisplayedRect(rect);
}

function writeCameraFrame(rect: ViewRect): void {
  gameStore.setCameraFrame(rect.originX + rect.width / 2, rect.originY + rect.height / 2, rect.height);
  // Setup writes this frame before the publish watch exists. A later /game mount
  // keeps the previous viewport, so ResizeObserver does not change it and that
  // watch never runs. The SVG would stay at one unit per pixel until a zoom.
  publishCameraFrame();
}

function cancelViewBoxTween(): void {
  if (viewBoxFrame !== null) cancelAnimationFrame(viewBoxFrame);
  viewBoxFrame = null;
  tweenFrom = null;
  tweenTo = null;
}

function rectsEqual(left: ViewRect, right: ViewRect): boolean {
  return (
    left.originX === right.originX &&
    left.originY === right.originY &&
    left.width === right.width &&
    left.height === right.height
  );
}

function stepViewBoxTween(now: number): void {
  if (!tweenFrom || !tweenTo) return;
  if (!gameStore.camera.followsMap) {
    cancelViewBoxTween();
    return;
  }
  const progress = Math.min(1, (now - tweenStartedAt) / VIEW_BOX_TWEEN_MS);
  if (progress >= 1) {
    const settled = tweenTo;
    cancelViewBoxTween();
    writeCameraFrame(settled);
    return;
  }
  writeCameraFrame(interpolateViewRect(tweenFrom, tweenTo, easeOutCubic(progress)));
  viewBoxFrame = requestAnimationFrame(stepViewBoxTween);
}

function startViewBoxTween(from: ViewRect, to: ViewRect): void {
  cancelViewBoxTween();
  tweenFrom = from;
  tweenTo = to;
  tweenStartedAt = performance.now();
  viewBoxFrame = requestAnimationFrame(stepViewBoxTween);
}

watch(
  () => ({
    rect: targetViewRect.value,
    mapIndex: gameStore.mapIndex,
    style: gameStore.map?.style ?? null,
    viewportWidth: gameStore.viewport.width,
    viewportHeight: gameStore.viewport.height,
    followsMap: gameStore.camera.followsMap,
  }),
  (next) => {
    if (!next.rect) {
      cancelViewBoxTween();
      displayedRect.value = null;
      displayedViewBox.value = undefined;
      snappedMapIndex = null;
      lastFitMapRect = null;
      lastFitViewportWidth = 0;
      lastFitViewportHeight = 0;
      cachedInverseCtm = null;
      return;
    }
    if (next.viewportWidth <= 0 || next.viewportHeight <= 0) {
      if (next.followsMap) {
        cancelViewBoxTween();
        assignDisplayedRect(next.rect);
      }
      return;
    }
    const fit = fitFrame(next.rect, next.viewportWidth, next.viewportHeight);
    if (!next.followsMap) {
      cancelViewBoxTween();
      return;
    }
    const mapChanged = snappedMapIndex !== next.mapIndex;
    const mapRectChanged = lastFitMapRect === null || !rectsEqual(lastFitMapRect, next.rect);
    const viewportChanged =
      lastFitViewportWidth !== next.viewportWidth || lastFitViewportHeight !== next.viewportHeight;
    const currentRect = cameraFrameRect();
    // A frame write during the growth tween can retrigger this watch. The map rect
    // is unchanged, so keep interpolating instead of snapping to the fit frame.
    if (!mapChanged && !mapRectChanged && !viewportChanged && viewBoxFrame !== null) return;
    snappedMapIndex = next.mapIndex;
    lastFitMapRect = next.rect;
    lastFitViewportWidth = next.viewportWidth;
    lastFitViewportHeight = next.viewportHeight;
    // Ease when a progressive frame is not the fit and the viewport did not change.
    // That covers board growth and a placement hold handing a zoomed frame back.
    // A viewport change or a new map snaps, and an already-fit frame is left as it is.
    if (
      currentRect !== null &&
      !mapChanged &&
      next.style === "progressive" &&
      !viewportChanged &&
      !rectsEqual(currentRect, fit)
    ) {
      startViewBoxTween(currentRect, fit);
      return;
    }
    cancelViewBoxTween();
    writeCameraFrame(fit);
  },
  { immediate: true },
);

// Choosing a block needs every legal site on screen. followMap flags the current
// frame; the fit watch above eases it out to the whole board. A zoom during the
// hold clears the flag again and cancels that ease.
watch(
  () => gameStore.progressivePlacementHold,
  (holding) => {
    if (holding) gameStore.followMap();
  },
);

watch(
  () => ({
    centerX: gameStore.camera.centerX,
    centerY: gameStore.camera.centerY,
    viewHeight: gameStore.camera.viewHeight,
    viewportWidth: gameStore.viewport.width,
    viewportHeight: gameStore.viewport.height,
  }),
  () => {
    publishCameraFrame();
  },
);

watch(
  () => [gameStore.viewport.width, gameStore.viewport.height],
  () => {
    cachedInverseCtm = null;
  },
);

// Mousedown/click deduplication — mousedown fires on button press (less likely to be dropped),
// click fires on button release (can be dropped when the main thread is blocked at high speed).
// A physical press emits BOTH events; dispatch exactly one click command per gesture by
// remembering that mousedown already handled this press. A human click usually holds the
// button longer than a fixed time window, so a time-based dedup wrongly let the paired click
// through and double-processed the same tile (placing a tower, then selecting it — which
// exits build mode). The gesture flag is timing-independent.
let mouseDownHandledGesture: boolean = false;

// Worker-owned simulation: the worker owns the engine; the main thread owns a
// SnapshotStore projection and a WorkerCommandDispatcher that posts commands.
let worker: Worker | null = null;
let dispatcher: WorkerCommandDispatcher | null = null;
const snapshotStore = new SnapshotStore(gameStore);

const updateCachedCtm = (): void => {
  if (!worldLayer.value || !svgRoot.value) return;
  const viewBox = displayedViewBox.value ?? "";
  const viewWidth = svgRoot.value.clientWidth;
  const viewHeight = svgRoot.value.clientHeight;
  if (
    cachedInverseCtm !== null &&
    viewBox === cachedViewBox &&
    viewWidth === cachedViewW &&
    viewHeight === cachedViewH
  ) {
    return;
  }
  cachedViewBox = viewBox;
  cachedViewW = viewWidth;
  cachedViewH = viewHeight;
  cachedInverseCtm = worldLayer.value.getScreenCTM()?.inverse() ?? null;
};

// rAF-throttled hover coordinates
let pendingHoverX: number = 0;
let pendingHoverY: number = 0;
let pendingHoverScheduled: boolean = false;
let lastPointerClientX = Number.NaN;
let lastPointerClientY = Number.NaN;

const scheduleHover = (clientX: number, clientY: number): void => {
  pendingHoverX = clientX;
  pendingHoverY = clientY;
  if (!pendingHoverScheduled) {
    pendingHoverScheduled = true;
    requestAnimationFrame(flushHover);
  }
};

// Hover is main-thread-only in Phase 7 — compute the hovered tile here and
// write it directly to gameStore (the worker echoes it back unchanged).
const flushHover = (): void => {
  pendingHoverScheduled = false;
  // selectBuildType sets buildHoverHeld so a flush queued before the key does not
  // replace the selected tower's tile. onMouseMove clears the flag once the pointer moves.
  if (gameStore.buildHoverHeld) return;
  if (!svgRoot.value) return;
  if (!cachedInverseCtm) updateCachedCtm();
  if (!cachedInverseCtm) return;

  const pt = svgRoot.value.createSVGPoint();
  pt.x = pendingHoverX;
  pt.y = pendingHoverY;
  const worldPos = pt.matrixTransform(cachedInverseCtm);

  mouseWorldPos.value = worldPos;

  updateSiteHover(worldPos.x, worldPos.y);

  const grid = gameStore.grid;
  const tile = grid
    ? grid.worldToTile(worldPos.x, worldPos.y)
    : { x: Math.floor(worldPos.x / TILE_SIZE), y: Math.floor(worldPos.y / TILE_SIZE) };
  const tileX = tile.x;
  const tileY = tile.y;
  if (grid?.inBounds(tileX, tileY)) {
    gameStore.setHoverTile({ tileX, tileY });
  } else {
    gameStore.setHoverTile(null);
  }

  gameStore.setHoverUpgradeBtn(computeHoverUpgradeBtn(worldPos.x, worldPos.y));
};

// Wrapper-pixel anchor for the tile-driven tooltip: the tile center in world
// space through the live world-to-screen matrix. A fresh CTM read is fine
// here; this runs on tile and pointer changes, not per frame.
const tileCenterAnchor = (tileX: number, tileY: number): { x: number; y: number } | null => {
  const grid = gameStore.grid;
  const matrix = worldLayer.value?.getScreenCTM();
  const svg = svgRoot.value;
  const wrapper = svg?.parentElement;
  if (!grid || !matrix || !svg || !wrapper) return null;
  const world = grid.tileToWorld(tileX, tileY);
  const point = svg.createSVGPoint();
  point.x = world.x;
  point.y = world.y;
  const screen = point.matrixTransform(matrix);
  const rect = wrapper.getBoundingClientRect();
  return { x: screen.x - rect.left, y: screen.y - rect.top };
};

// The site the highlighted build tile carries, with its tile-center anchor, or
// null outside build mode or when the tile holds no site: then the pointer's
// own hit test decides, as before.
const buildTileSiteHover = (): { site: SiteHoverRef; anchor: { x: number; y: number } } | null => {
  if (!gameStore.selectedTowerType) return null;
  const tile = currentBuildTile(gameStore.grid, gameStore.hoverTile);
  if (!tile) return null;
  const site = siteHoverAtTile(siteHoverSites.value, tile.tileX, tile.tileY);
  if (!site) return null;
  const anchor = tileCenterAnchor(tile.tileX, tile.tileY);
  return anchor ? { site, anchor } : null;
};

// The site tooltip shares the pointer's world position but renders in wrapper
// pixels, so it stays under the cursor at every zoom level. In build mode the
// highlighted build tile takes precedence: the arrow keys move it without a
// pointer event, so it anchors at the tile center instead of the pointer.
const updateSiteHover = (worldX: number, worldY: number): void => {
  const tileHover = buildTileSiteHover();
  if (tileHover) {
    siteHoverState.value = { site: tileHover.site, offsetX: tileHover.anchor.x, offsetY: tileHover.anchor.y };
    return;
  }
  const wrapper = svgRoot.value?.parentElement;
  const rect = wrapper?.getBoundingClientRect();
  const tileSize = gameStore.grid?.tileSize || TILE_SIZE;
  const site = siteHoverAt(siteHoverSites.value, tileSize, worldX, worldY);
  if (!site || !rect) {
    siteHoverState.value = null;
    return;
  }
  siteHoverState.value = { site, offsetX: pendingHoverX - rect.left, offsetY: pendingHoverY - rect.top };
};

// The arrow keys move the build tile without a pointer event, so the rAF hover
// flush never runs for them: re-resolve the tooltip when the tile, the build
// selection, or a site list changes. A pointer-driven tile change re-resolves
// to the state its flush just wrote, so the extra pass is a no-op.
const syncSiteHoverForTile = (): void => {
  const pointer = mouseWorldPos.value;
  if (pointer) {
    updateSiteHover(pointer.x, pointer.y);
    return;
  }
  const tileHover = buildTileSiteHover();
  siteHoverState.value = tileHover
    ? { site: tileHover.site, offsetX: tileHover.anchor.x, offsetY: tileHover.anchor.y }
    : null;
};

watch(
  () => [
    gameStore.selectedTowerType,
    gameStore.hoverTile,
    gameStore.mapBuildings,
    gameStore.mapCaches,
    gameStore.supplyDrops,
  ],
  syncSiteHoverForTile,
);

// The pointer owns the tooltip only while it is over the SVG. Clearing
// mouseWorldPos with it keeps a later keyboard tile step from re-resolving
// against a stale pointer position.
const onSvgMouseLeave = (): void => {
  siteHoverState.value = null;
  mouseWorldPos.value = null;
};

// The upgrade button hit-test that used to live on GameEngine.setHover. It
// depends only on the selected tower's tile + the grid tile size, both of which
// are available from the snapshot/grid on the main thread.
const computeHoverUpgradeBtn = (worldX: number, worldY: number): boolean => {
  if (gameStore.selectedTowerType) return false;
  const grid = gameStore.grid;
  if (!grid) return false;
  let tileX: number;
  let tileY: number;
  if (gameStore.selectedTowerId === baseSelectionId) {
    const base = grid.getBase();
    tileX = base.x;
    tileY = base.y;
  } else {
    const selectedTower = snapshotStore.resolveSelectedTower();
    if (!selectedTower) return false;
    tileX = selectedTower.tileX;
    tileY = selectedTower.tileY;
  }
  const tileSize = grid.tileSize || TILE_SIZE;
  const buildX = grid.worldOriginX + (tileX + 1) * tileSize - 12;
  const buildY = grid.worldOriginY + tileY * tileSize + 2;
  return worldX >= buildX && worldX <= buildX + 10 && worldY >= buildY && worldY <= buildY + 10;
};

function towerOnTileAt(tileX: number, tileY: number): boolean {
  const snapshot = snapshotStore.get();
  if (!snapshot) return false;
  return snapshot.towers.some((tower) => tower.tileX === tileX && tower.tileY === tileY);
}

// Decides whether a primary-button press is a click or a pan. Mirrors the
// worker's handleClick (through clickHasEffect) so a press that would place or
// select something never turns into a drag, and an inert one never dispatches.
function clickHasEffectAt(worldX: number, worldY: number): boolean {
  const towerType = gameStore.selectedTowerType;
  const input: ClickEffectInput = {
    progressivePlacementHold: gameStore.progressivePlacementHold,
    placementSiteHit: progressivePlacementCommand(gameStore, worldX, worldY) !== null,
    upgradeButtonHit: computeHoverUpgradeBtn(worldX, worldY),
    inBounds: false,
    towerOnTile: false,
    baseTile: false,
    selectedTowerType: towerType,
    buildable: false,
    gold: gameStore.gold,
    buildCost: towerType ? currentBuildCost(towerType) : Number.POSITIVE_INFINITY,
  };
  const grid = gameStore.grid;
  if (!grid) return clickHasEffect(input);
  const tile = grid.worldToTile(worldX, worldY);
  input.inBounds = grid.inBounds(tile.x, tile.y);
  input.towerOnTile = input.inBounds && towerOnTileAt(tile.x, tile.y);
  input.baseTile = input.inBounds && grid.isBase(tile.x, tile.y);
  input.buildable = input.inBounds && grid.canBuild(tile.x, tile.y);
  input.packageHit = packageHitAt(worldX, worldY, grid.tileSize);
  return clickHasEffect(input);
}

function packageHitAt(worldX: number, worldY: number, tileSize: number): boolean {
  const snapshot = snapshotStore.get();
  if (!snapshot) return false;
  const radius = (snapshot.meta.tileSize ?? tileSize) * packageClickRadiusTiles;
  const radiusSquared = radius * radius;
  const sites = [...(snapshot.meta.supplyDrops ?? []), ...(snapshot.meta.mapCaches ?? [])];
  for (const site of sites) {
    const deltaX = site.worldX - worldX;
    const deltaY = site.worldY - worldY;
    if (deltaX * deltaX + deltaY * deltaY <= radiusSquared) return true;
  }
  return false;
}

const onMouseMove = (e: MouseEvent): void => {
  updateCachedCtm();
  const pointerMoved = e.clientX !== lastPointerClientX || e.clientY !== lastPointerClientY;
  lastPointerClientX = e.clientX;
  lastPointerClientY = e.clientY;
  // gameStore.selectBuildType sets buildHoverHeld. A repeat of the last pointer point
  // must not release the snapped tile; only a real move hands hover back to the pointer.
  if (gameStore.buildHoverHeld && pointerMoved) gameStore.buildHoverHeld = false;
  scheduleHover(e.clientX, e.clientY);
};

const dispatchClick = (worldX: number, worldY: number): void => {
  if (!dispatcher) return;
  const placement = progressivePlacementCommand(gameStore, worldX, worldY);
  if (placement) {
    dispatcher.dispatch({ commandId: nextClickCommandId++, ...placement });
    return;
  }
  dispatcher.dispatch({ commandId: nextClickCommandId++, type: "input:click", worldX, worldY });
};

let panLastClientX = 0;
let panLastClientY = 0;

// Right-press candidate for the drag-aware right-click: a right press that
// releases in place exits build mode (or deselects), while a right press that
// moves pans the camera. The candidate records the press origin; onPanMove
// drops pre-threshold motion and stopPan fires the action on a clean release.
let rightPressStart: { x: number; y: number } | null = null;

function worldPerPixel(): { x: number; y: number } | null {
  const viewport = gameStore.viewport;
  const viewRect = displayedRect.value;
  if (!viewRect || viewport.width <= 0 || viewport.height <= 0) return null;
  return { x: viewRect.width / viewport.width, y: viewRect.height / viewport.height };
}

function clientToWorld(clientX: number, clientY: number): { x: number; y: number } | null {
  if (!svgRoot.value) return null;
  updateCachedCtm();
  if (!cachedInverseCtm) return null;
  const point = svgRoot.value.createSVGPoint();
  point.x = clientX;
  point.y = clientY;
  const world = point.matrixTransform(cachedInverseCtm);
  return { x: world.x, y: world.y };
}

function isPanButton(event: MouseEvent): boolean {
  return event.button === 2 || (event.button === 0 && event.altKey);
}

// Pan listens on window so the drag continues after the pointer leaves the svg.
// The listeners are removed on mouseup, on blur, and when the component unmounts.
function stopPan(event?: MouseEvent | FocusEvent): void {
  panActive.value = false;
  window.removeEventListener("mousemove", onPanMove);
  window.removeEventListener("mouseup", stopPan);
  window.removeEventListener("blur", stopPan);
  // A clean right release fires the right-click action. A drag already dropped
  // the candidate in onPanMove; any other release or a blur drops it here.
  // Every stop clears the candidate because the window listeners are removed
  // with it — keeping it on a non-right release would leak a stale origin into
  // the next pan's threshold check.
  const pressStart = rightPressStart;
  rightPressStart = null;
  if (event instanceof MouseEvent && event.button === 2 && pressStart) {
    if (rightPressIsClick(pressStart.x, pressStart.y, event.clientX, event.clientY)) handleRightClick();
  }
}

function onPanMove(event: MouseEvent): void {
  if (!panActive.value) return;
  // A pending right press is not a pan until it travels past the click
  // threshold. Pre-threshold motion is dropped without advancing the pan
  // anchor so a clean release neither pans nor starts from a moved anchor.
  if (rightPressStart && !rightPressIsClick(rightPressStart.x, rightPressStart.y, event.clientX, event.clientY)) {
    rightPressStart = null;
  }
  if (rightPressStart) return;
  const scale = worldPerPixel();
  if (!scale) return;
  const worldDx = -(event.clientX - panLastClientX) * scale.x;
  const worldDy = -(event.clientY - panLastClientY) * scale.y;
  panLastClientX = event.clientX;
  panLastClientY = event.clientY;
  gameStore.panCamera(worldDx, worldDy);
  publishCameraFrame();
  updateCachedCtm();
  scheduleHover(event.clientX, event.clientY);
}

function startPan(event: MouseEvent): void {
  panActive.value = true;
  panLastClientX = event.clientX;
  panLastClientY = event.clientY;
  // The primary-button gesture latch pairs mousedown with click for placement
  // dedup. Right pans ride this same starter but must never arm the latch, or
  // a stale latch can swallow a later lone left click as a duplicate. Alt+left
  // keeps the latch so its paired click is still swallowed as a pan gesture.
  if (event.button === 0) mouseDownHandledGesture = true;
  window.addEventListener("mousemove", onPanMove);
  window.addEventListener("mouseup", stopPan);
  window.addEventListener("blur", stopPan);
  event.preventDefault();
}

// Right-click anywhere on the canvas exits build mode (keeping any tower
// selection); otherwise it deselects the selected tower or the base. Mirrors
// the Escape/X priority in Input.ts without ever opening the pause menu.
function handleRightClick(): void {
  if (!dispatcher) return;
  const action = decideRightClickAction(
    gameStore.selectedTowerType !== null,
    gameStore.selectedTower !== null || gameStore.selectedTowerId !== null,
  );
  if (action === "cancelBuild") {
    gameStore.selectBuildType(null);
    gameStore.buildHoverHeld = false;
    dispatcher.dispatch({ commandId: nextClickCommandId++, type: "action:cancelBuildMode" });
  } else if (action === "deselect") {
    dispatcher.dispatch({ commandId: nextClickCommandId++, type: "action:selectTower", towerId: null });
  }
}

const onWheel = (event: WheelEvent): void => {
  const world = clientToWorld(event.clientX, event.clientY);
  if (!world) return;
  gameStore.zoomCamera(wheelZoomFactor(event.deltaY, event.deltaMode), world.x, world.y);
  publishCameraFrame();
  cachedInverseCtm = null;
};

const onMouseDown = (e: MouseEvent): void => {
  if (e.button === 2 && gameStore.progressivePlacementHold) {
    const world = clientToWorld(e.clientX, e.clientY);
    if (world && rotateProgressiveBlockAt(gameStore, world.x, world.y)) return;
  }
  if (e.button === 2 && !gameStore.progressivePlacementHold && !gameStore.bonusPicker) {
    rightPressStart = { x: e.clientX, y: e.clientY };
    startPan(e);
    return;
  }
  if (isPanButton(e)) {
    startPan(e);
    return;
  }
  if (e.button !== 0) return;
  const world = clientToWorld(e.clientX, e.clientY);
  if (!world) return;
  if (clickHasEffectAt(world.x, world.y)) {
    dispatchClick(world.x, world.y);
  } else {
    startPan(e);
  }
  mouseDownHandledGesture = true;
};

const onClick = (e: MouseEvent): void => {
  // Only the primary button pairs with the mousedown gesture latch; a non-primary
  // click must never dispatch a placement.
  if (e.button !== 0) return;
  // mousedown already handled this press (as a click or a pan start) — skip the
  // paired click so we don't process the same tile twice. If mousedown was
  // somehow missed, fall through and dispatch here so the click is never dropped.
  if (mouseDownHandledGesture) {
    mouseDownHandledGesture = false;
    return;
  }
  const world = clientToWorld(e.clientX, e.clientY);
  if (!world) return;
  dispatchClick(world.x, world.y);
};

const resizeObserver = ref<ResizeObserver | null>(null);
const soundManager = ref<SoundManager | null>(null);

function buildThemeBundle(): ThemeBundle {
  const defaultTowerVisuals: Record<string, TowerVisualMeta> = {};
  for (const id of Object.values(TowerIds)) {
    const visual = themeStore.getDefaultTowerVisual(id);
    if (visual) defaultTowerVisuals[id] = toRaw(visual);
  }
  const defaultEnemyVisuals: Record<string, EnemyVisualMeta> = {};
  for (const type of Object.keys(getGameContent().enemies.types)) {
    const visual = themeStore.getDefaultEnemyVisual(type);
    if (visual) defaultEnemyVisuals[type] = toRaw(visual);
  }
  return { active: toRaw(themeStore.activeTheme), defaultTowerVisuals, defaultEnemyVisuals };
}

// Wire worker → main messages. Snapshots are projected into the gameStore by
// SnapshotStore; sound/UI/persist/confirm are handled by the main-thread host.
function handleWorkerMessage(event: MessageEvent): void {
  const msg = event.data as WorkerToMainMessage;
  switch (msg.type) {
    case "snapshot":
      // A post already in flight at unmount would refill the mirror just cleared there.
      if (disposed) break;
      snapshotStore.apply(msg.snapshot);
      // Finding 7: drain sparse particle spawn requests into the main-thread
      // ParticleSystem. Each request bundles up to ~14 particles; the system
      // owns ongoing simulation + render from here on.
      if (msg.snapshot.particleSpawns) {
        for (const request of msg.snapshot.particleSpawns) {
          mainParticleSystem.spawn(request.x, request.y, request.color, request.count, {
            speed: request.speed,
            life: request.life,
            opacity: request.opacity,
          });
        }
      }
      break;
    case "playSound":
      host.playSound(msg.name);
      break;
    case "notifyUi":
      host.notifyUi(msg.event);
      break;
    case "schedulePersistSave":
      host.schedulePersistSave(msg.state);
      break;
    case "requestConfirm": {
      // The main-thread host shows the dialog. On confirm we dispatch an
      // action:executeSell command (the worker re-validates and performs the
      // sell through the command seam — fix #7). We always post the result back
      // so the worker can clear its pending-confirm entry.
      host.requestConfirm(msg.payload).then((confirmed) => {
        if (confirmed && dispatcher) {
          dispatcher.dispatch({
            commandId: nextConfirmCommandId++,
            type: "action:executeSell",
            towerId: msg.payload.towerId,
            creditAmount: msg.payload.sellValue,
          });
        }
        worker?.postMessage({ type: "confirmResult", requestId: msg.requestId, confirmed });
      });
      break;
    }
    case "checkpoint":
      host.saveCheckpoint(msg.checkpoint);
      break;
    case "workerReady":
      // Worker initialized; the simulation loop is running.
      workerReady = true;
      break;
    case "initFailed":
      console.error("The simulation could not start:", msg.message, msg.stack);
      offerMenuAfterFailedStart();
      break;
    case "gridTowerSync": {
      const grid = gameStore.grid;
      if (grid) {
        if (msg.placed) grid.registerTower(msg.x, msg.y);
        else grid.unregisterTower(msg.x, msg.y);
      }
      break;
    }
    case "workerError":
      console.error("Worker error:", msg.message, msg.stack);
      break;
    case "perfSample":
      latestWorkerPerf = msg.sample;
      break;
  }
}

// The board is drawn from the map alone, so without this it looks like a run that ignores
// every click.
function offerMenuAfterFailedStart(): void {
  if (disposed) return;
  uiStore.showConfirm({
    title: "The Game Could Not Start",
    message: "The simulation failed to start, so this run cannot be played. Any saved run is kept.",
    confirmLabel: "Main Menu",
    cancelLabel: "Close",
    onConfirm() {
      // Ends the run state first, or the leave guard of the game screen would ask again.
      gameStore.resetToMenu();
      // A worker that starts after all would otherwise end the resumed run and drop its save.
      leaveGame(router, "/", "keep");
    },
  });
}

function notePerfFrame(frame: RenderPerfSample, snapshot: NonNullable<ReturnType<typeof snapshotStore.get>>): void {
  if (!perfEnabled) return;
  // A paused tick would print over the sample being copied, and would mix idle
  // steps into the next window. Drop the open second so unpause starts clean.
  if (snapshot.meta.state === GameState.PAUSED) {
    perfLogAt = 0;
    perfFrames = 0;
    return;
  }
  perfFrames += 1;
  const now = performance.now();
  if (perfLogAt === 0) {
    perfLogAt = now;
    lastLoggedDroppedSimSeconds = snapshot.meta.droppedSimSeconds ?? 0;
  }
  if (now - perfLogAt < 1000) return;
  const droppedSimSeconds = snapshot.meta.droppedSimSeconds ?? 0;
  const readout: GhigsPerfReadout = {
    atMs: now,
    worker: latestWorkerPerf,
    render: frame,
    counts: {
      enemies: snapshot.enemies.length,
      towers: snapshot.towers.length,
      projectiles: snapshot.projectiles.length,
      lightningEffects: snapshot.lightningEffects?.length ?? 0,
      stunEffects: snapshot.stunEffects?.length ?? 0,
      droppedSimSeconds,
      droppedSecondsDelta: droppedSimSeconds - lastLoggedDroppedSimSeconds,
      frames: perfFrames,
    },
  };
  publishGhigsPerf(readout);
  lastLoggedDroppedSimSeconds = droppedSimSeconds;
  perfFrames = 0;
  perfLogAt = now;
}

function renderFrame(): void {
  const frameStartedAt = spanStart(perfEnabled);
  let frameIntervalMs = 0;
  if (perfEnabled) {
    const rafAt = performance.now();
    frameIntervalMs = lastRafAt === 0 ? 0 : rafAt - lastRafAt;
    lastRafAt = rafAt;
  }
  const snapshot = snapshotStore.get();
  if (!snapshot) return;
  try {
    drawSnapshot(snapshot, frameStartedAt, frameIntervalMs);
  } finally {
    // Backpressure handshake (P2-1): the main thread acks each rendered snapshot
    // (by frameId) so the worker may build+post the next one. The early return above
    // (no snapshot available yet) naturally defers acking until the worker's baseline
    // snapshot arrives. A frame that throws still acks, or the run would freeze on
    // the snapshot that made it throw.
    worker?.postMessage({ type: "snapshotAck", frameId: snapshot.frameId });
  }
}

function drawSnapshot(snapshot: SimulationSnapshot, frameStartedAt: number, frameIntervalMs: number): void {
  const isNewSnapshot = isNewSnapshotRendered(snapshot, lastRenderedFrameId, lastRenderedWorkerGeneration);
  const animDt = snapshotAnimDt(snapshot, lastRenderedFrameId, lastRenderedWorkerGeneration, lastRenderedSimSeconds);
  lastRenderedFrameId = snapshot.frameId;
  lastRenderedWorkerGeneration = snapshot.meta.workerGeneration ?? null;
  lastRenderedSimSeconds = snapshot.meta.simSeconds ?? null;

  mapSiteLayer?.sync(snapshot);
  const grid = gameStore.grid;
  const baseTile = grid?.getBase() ?? null;
  const baseCenter = grid && baseTile ? grid.tileToWorld(baseTile.x, baseTile.y) : null;
  const webglWorld = worldRenderer?.ready === true;
  let enemiesMs = 0;
  let towersMs = 0;
  let projectilesMs = 0;
  let particlesMs = 0;
  if (webglWorld) {
    const worldStartedAt = spanStart(perfEnabled);
    worldRenderer!.setViewRect(displayedRect.value);
    worldRenderer!.render({ snapshot, animDt, particles: mainParticleSystem.getRenderData(), baseCenter });
    // Aged after the draw: a burst this snapshot delivered would otherwise lose the
    // whole step before its first frame.
    mainParticleSystem.update(animDt);
    enemiesMs = spanEnd(perfEnabled, "render.world", worldStartedAt);
  } else {
    const enemiesStartedAt = spanStart(perfEnabled);
    enemyManager.syncFromGameEngine(snapshot.enemies);
    enemiesMs = spanEnd(perfEnabled, "render.enemies", enemiesStartedAt);
  }
  const towersStartedAt = spanStart(perfEnabled);
  if (!webglWorld) towerManager.syncFromGameEngine(snapshot.towers, animDt);
  // Build mode binds the base selection to the hover tile. The pointer (or the
  // arrow keys) moving off the base tile leaves the worker-confirmed selection
  // stale, so one deselect is queued. Deciding on snapshot.meta rather than the
  // local mirror keeps an in-flight selection command from being clobbered.
  if (
    baseSelectionStale(snapshot.meta.selectedTowerId, snapshot.meta.selectedTowerType, gameStore.hoverTile, baseTile)
  ) {
    if (!baseDeselectQueued && dispatcher) {
      baseDeselectQueued = true;
      dispatcher.dispatch({ commandId: nextClickCommandId++, type: "action:selectTower", towerId: null });
    }
  } else {
    baseDeselectQueued = false;
  }
  const baseDefense = snapshot.meta.baseDefense;
  if (!webglWorld) {
    const basicVisual = themeStore.getTowerVisual("basic");
    const sniperVisual = themeStore.getTowerVisual("sniper");
    towerManager.syncBaseSentries(
      baseDefense?.sentries ?? [],
      baseDefense?.level ?? 1,
      baseCenter,
      { animation: basicVisual?.animation ?? null, color: basicVisual?.color ?? "#c8c8c8" },
      { animation: sniperVisual?.animation ?? null, color: sniperVisual?.color ?? "#c8c8c8" },
      animDt,
    );
    towersMs = spanEnd(perfEnabled, "render.towers", towersStartedAt);
    const projectilesStartedAt = spanStart(perfEnabled);
    projectileManager.syncFromGameEngine(snapshot.projectiles);
    projectilesMs = spanEnd(perfEnabled, "render.projectiles", projectilesStartedAt);
    // Particles are simulated on the main thread: the worker ships sparse spawn
    // requests, and the main-thread ParticleSystem advances once per rendered
    // snapshot on the game clock (frozen while paused, scaled by timeScale).
    const particlesStartedAt = spanStart(perfEnabled);
    particleManager.syncFromGameEngine(mainParticleSystem.getRenderData());
    mainParticleSystem.update(animDt);
    particlesMs = spanEnd(perfEnabled, "render.particles", particlesStartedAt);
  }

  // addLightningEffect re-adds with a fresh seed per call, so the spawn is gated
  // on the new-snapshot signal — not animDt, which is also 0 for a new paused
  // post whose arming tick generated bolts that must still appear. simSeconds lets
  // the manager age each effect by the time it spent in the worker buffer, so a
  // held snapshot drops its spent bolts instead of replaying them stale.
  const effectsStartedAt = spanStart(perfEnabled);
  if (isNewSnapshot && !webglWorld) {
    effectManager.syncVisualEffectsFromSnapshot(
      snapshot.lightningEffects,
      snapshot.stunEffects,
      snapshot.meta.simSeconds ?? 0,
      snapshot.enemies,
    );
  }

  const selectedTower = snapshotStore.resolveSelectedTower();

  effectManager.syncFromGameEngine(
    buildPreviewTilePos.value,
    gameStore.selectedTowerType || null,
    selectedTower,
    buildPreviewValid.value,
    animDt,
    gameStore.grid,
    buildRangeTiles.value,
  );
  effectManager.syncBaseSelection(
    baseDefense,
    snapshot.meta.selectedTowerId === baseSelectionId,
    baseCenter && baseTile
      ? {
          x: baseCenter.x,
          y: baseCenter.y,
          tileX: baseTile.x,
          tileY: baseTile.y,
          originX: grid?.worldOriginX ?? 0,
          originY: grid?.worldOriginY ?? 0,
        }
      : null,
    snapshot.meta.selectedTowerType === null,
  );
  const effectsMs = spanEnd(perfEnabled, "render.effects", effectsStartedAt);
  const overlayStartedAt = spanStart(perfEnabled);
  if (!webglWorld) uiOverlayManager.syncFromGameEngine(snapshot.enemies, snapshot.towers);
  uiOverlayManager.syncWaveTopTowers(
    snapshot.towers,
    snapshot.meta.waveTopTowers,
    snapshot.meta.simSeconds ?? 0,
    baseCenter,
  );
  if (gameStore.grid) {
    uiOverlayManager.syncPendingQueueOverlays(gameStore.grid, snapshot.spawnStates);
    uiOverlayManager.syncBaseHealthBar(gameStore.grid, snapshot.meta.baseHealth, snapshot.meta.maxBaseHealth);
  }
  spawnManager.sync(snapshot.spawnStates);
  const overlayMs = spanEnd(perfEnabled, "render.overlay", overlayStartedAt);

  const frameMs = spanEnd(perfEnabled, "render.frame", frameStartedAt, { frameAdvanced: isNewSnapshot });
  notePerfFrame(
    {
      frameMs,
      frameIntervalMs,
      frameAdvanced: isNewSnapshot,
      enemiesMs,
      towersMs,
      projectilesMs,
      particlesMs,
      effectsMs,
      overlayMs,
    },
    snapshot,
  );
}

let host: MainThreadHostBindings;

onMounted(async () => {
  const sound = new SoundManager();
  soundManager.value = sound;
  // A fresh manager defaults to enabled; apply the persisted preference so a
  // muted player stays muted across runs.
  sound.enabled = persistStore.soundEnabled;
  host = new MainThreadHostBindings(sound);

  resetSnapshotMirror();
  forgetRelayRun();
  // Before the worker loads, so an overlay the player opens meanwhile stays open.
  uiStore.initForRun(null);
  worker = new GameWorker();
  gameStore.setWorker(worker);
  worker.addEventListener("message", handleWorkerMessage);
  // The worker's script did not load. Later uncaught errors leave the loop running.
  worker.addEventListener("error", () => {
    if (!workerReady) offerMenuAfterFailedStart();
  });

  dispatcher = new WorkerCommandDispatcher(worker);
  setCommandDispatcher(dispatcher);

  // Register input listeners (and their onUnmounted cleanup) before any await
  // so the lifecycle hook binds to the active component instance.
  useInput(gameStore, dispatcher, uiStore);

  const themeBundle = buildThemeBundle();
  // A Continue from the menus parks the checkpoint here; it is consumed by this run only.
  const resumeCheckpoint = gameStore.takePendingCheckpoint();
  // The simulation has no use for the commander configs, which hold API keys. Its flushes
  // name the fields they replace, so leaving them out here does not clear them in the store.
  const { llmCommanders: _withheld, ...simulationState } = persistStore.$state;
  const persistState = JSON.parse(JSON.stringify(simulationState)) as PersistState;

  // Texture rasterizing runs while the worker builds the map; the render loop
  // waits for it so a run never switches renderers after its first frame.
  const worldReady =
    !forceSvgRenderer && worldHost.value ? startWorldRenderer(worldHost.value, themeBundle) : Promise.resolve(false);

  const el = entityLayer.value;
  const uol = uiOverlayLayer.value;
  const pl = projectileLayer.value;
  const ef = effectLayer.value;
  if (!el || !uol || !pl || !ef) return;

  // The serializer no longer ships per-enemy animation payloads; the render
  // EnemyManager resolves frame timing from the same active theme + default
  // visual fallback the worker used at spawn.
  enemyManager = new EnemyManager(themeBundle.active, themeBundle.defaultEnemyVisuals);
  towerManager = new TowerManager(themeBundle.active);
  projectileManager = new ProjectileManager();
  particleManager = new ParticleManager();
  effectManager = new EffectManager(themeBundle.active);
  uiOverlayManager = new UiOverlayManager();
  spawnManager = new SpawnManager();
  mapSiteLayer = new MapSiteLayer();
  groundDecorationLayer = new GroundDecorationLayer();

  enemyManager.init(el);
  if (siteLayer.value) mapSiteLayer.init(siteLayer.value, activeSiteArt.value);
  if (decorationLayer.value && buildMarkLayer.value) {
    groundDecorationLayer.init(decorationLayer.value, buildMarkLayer.value);
    syncGroundDecorations();
  }
  towerManager.init(el);
  uiOverlayManager.init(uol);
  projectileManager.init(pl);
  particleManager.init(ef);
  effectManager.init(ef);

  if (svgRoot.value) {
    resizeObserver.value = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        worldRenderer?.resize();
        gameStore.setViewport(width, height);
      }
    });
    resizeObserver.value.observe(svgRoot.value);
  }

  // The viewBox is the camera. worldLayer stays at identity so a transform here
  // is not applied on top of that frame. The grid and the entities share this group.
  worldLayer.value?.setAttribute("transform", "translate(0,0) scale(1)");

  // The main thread builds its own static Grid from the same map data so that
  // click-coordinate conversion and path highlights work without the engine.
  if (gameStore.map) gameStore.grid = new Grid(gameStore.map);

  worker.postMessage({
    type: "init",
    persistState,
    themeBundle: buildSimThemeBundle(themeBundle),
    mapIndex: gameStore.mapIndex,
    // Drawn here because the simulation must not use Math.random: its runs replay from their seeds.
    runSeed: Math.floor(Math.random() * 2 ** 32),
    // Like the other copies here: the store's object is a proxy, which postMessage refuses.
    randomMapParams: gameStore.randomMapParams
      ? (JSON.parse(JSON.stringify(gameStore.randomMapParams)) as Record<string, unknown>)
      : undefined,
    perf: perfEnabled,
    // Custom progressive runs carry no catalog index; the worker rebuilds the
    // start board from these params, so they must ride the init message.
    progressiveMapParams:
      gameStore.mapIndex === customProgressiveMapIndex
        ? (progressiveConfigFromMap(gameStore.map) ?? undefined)
        : undefined,
    ...(resumeCheckpoint ? { checkpoint: resumeCheckpoint } : {}),
  });

  if (gameStore.map && spawnLayer.value) {
    const map = gameStore.map;
    spawnManager.init(
      spawnLayer.value,
      map.spawns,
      (map.originTileX ?? 0) * TILE_SIZE,
      (map.originTileY ?? 0) * TILE_SIZE,
    );
  }

  await worldReady;
  if (disposed) return;
  renderLoop.start();
});

async function startWorldRenderer(host: HTMLElement, themeBundle: ThemeBundle): Promise<boolean> {
  const renderer = new PixiWorldRenderer();
  worldRenderer = renderer;
  const ready = await renderer
    .init(host, {
      theme: themeBundle.active,
      defaultEnemyVisuals: themeBundle.defaultEnemyVisuals,
      defaultTowerVisuals: themeBundle.defaultTowerVisuals,
    })
    .catch((error) => {
      console.error("The WebGL world could not be set up, so the SVG managers draw it:", error);
      return false;
    });
  if (!ready) {
    renderer.dispose();
    if (worldRenderer === renderer) worldRenderer = null;
    svgUnitsDrawn.value = true;
    return false;
  }
  if (displayedRect.value) renderer.setViewRect(displayedRect.value);
  return true;
}

watch(
  () => gameStore.map,
  (map) => {
    if (!map || !spawnLayer.value || disposed || !spawnManager) return;
    spawnManager.init(
      spawnLayer.value,
      map.spawns,
      (map.originTileX ?? 0) * TILE_SIZE,
      (map.originTileY ?? 0) * TILE_SIZE,
    );
  },
);

// Building, selling, and losing a tower bump pathVersion, and a changed set of buildings,
// caches, or drops replaces reservedTerrain. The layer reads the cells from the raw grid.
function syncGroundDecorations(): void {
  groundDecorationLayer?.sync({
    map: toRaw(gameStore.map),
    grid: toRaw(gameStore.grid),
    ground: regionGround.value,
    buildMode: gameStore.selectedTowerType !== null,
  });
}

watch(
  () => [
    gameStore.map,
    gameStore.grid,
    gameStore.grid?.pathVersion,
    gameStore.grid?.reservedTerrain,
    gameStore.selectedTowerType !== null,
    regionGround.value,
  ],
  syncGroundDecorations,
);

// The HUD sound button flips the persisted preference mid-run; mirror it onto
// the live manager so the next playSound respects the toggle.
watch(
  () => persistStore.soundEnabled,
  (soundEnabled) => {
    if (soundManager.value) soundManager.value.enabled = soundEnabled;
  },
);

onUnmounted(() => {
  pendingHoverScheduled = false;
  stopPan();
  cancelViewBoxTween();
  clearTimeout(groundRepaintTimer);
  disposed = true;
  renderLoop.stop();
  // Ask the worker to flush any dirty persist state and dispose, then wait for
  // the "disposed" ack before terminating so the final flush is not dropped
  // (fix #3). A short safety timeout prevents a hung worker from blocking unmount.
  // On a route change the router guard's awaitDisposeWorker runs before this
  // unmount and leaves gameStore.worker null after terminating, so dispose is
  // skipped here to avoid a dead postMessage and a dead 500ms fallback against
  // an already-terminated worker. This path owns disposal only when the guard
  // did not run (unmount without a navigation away from /game).
  const workerRef = worker;
  if (workerRef && gameStore.worker === workerRef) {
    const disposeDone = new Promise<void>((resolve) => {
      const onDisposed = (event: MessageEvent): void => {
        const data = event.data as { type?: string } | null;
        if (data && data.type === "disposed") {
          workerRef.removeEventListener("message", onDisposed);
          resolve();
        }
      };
      workerRef.addEventListener("message", onDisposed);
      workerRef.postMessage({ type: "dispose" });
      setTimeout(resolve, 500);
    });
    void disposeDone.then(() => {
      workerRef.terminate();
    });
  }
  gameStore.clearWorker();
  // Reset the commander selection so the pause-menu dropdown reflects reality on
  // the next /game entry (the worker is stopped as a side effect of this call). It
  // releases the commander's orders, so it goes before the dispatcher does.
  uiStore.setEnemyCommander("none");
  setCommandDispatcher(null);
  // An overlay still open here would show up on the next screen that reads its flag. No
  // command goes out, because the worker is gone.
  uiStore.initForRun(null);
  // After the commander: stopping it reads the live enemy ids from the last snapshot.
  resetSnapshotMirror();
  worker = null;
  dispatcher = null;
  soundManager.value?.dispose();
  resizeObserver.value?.disconnect();
  resizeObserver.value = null;

  mapSiteLayer?.dispose();
  groundDecorationLayer?.dispose();
  groundDecorationLayer = null;
  worldRenderer?.dispose();
  worldRenderer = null;
  enemyManager.dispose();
  towerManager.dispose();
  projectileManager.dispose();
  particleManager.dispose();
  effectManager.dispose();
  uiOverlayManager.dispose();
  spawnManager.dispose();
  mainParticleSystem.clear();
});
</script>

<style scoped>
.svg-wrapper {
  position: absolute;
  top: var(--hud-height);
  bottom: var(--build-bar-footer-height);
  left: 0;
  right: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.game-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  cursor: crosshair;
  display: block;
  user-select: none;
}

/* A compositor layer each, so a pan moves the painted ground instead of painting it again. */
.ground-svg,
.decoration-svg {
  position: absolute;
  top: 0;
  left: 0;
  display: block;
  pointer-events: none;
  transform-origin: 0 0;
  will-change: transform;
}

.board-objects-svg {
  pointer-events: none;
}

.ground-vignette {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: radial-gradient(ellipse 75% 75% at center, rgba(0, 0, 0, 0) 55%, rgba(0, 0, 0, 0.26) 100%);
}

.world-host {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.world-host :deep(canvas) {
  display: block;
  width: 100%;
  height: 100%;
}

.game-svg.panning {
  cursor: grabbing;
}

.site-hover {
  position: absolute;
  pointer-events: none;
  z-index: 30;
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-width: 260px;
  padding: 8px 10px;
  border: 1px solid var(--color-border);
  border-radius: 6px;
  background: var(--color-panel);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
  color: var(--color-text);
  font-size: var(--font-md);
  line-height: 1.35;
}

.site-hover-title {
  display: block;
  font-weight: 700;
}

.site-hover-line {
  display: block;
  color: var(--color-text-dim);
}
</style>
