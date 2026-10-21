# Technical Details

Everything a developer (human or LLM) needs to orient to, navigate, and modify the codebase.

## Rendering Architecture

The play area is three stacked layers that share one view rect (the camera):

1. **Ground SVG** (`.ground-svg`): static map art and low-count sites — tiles, contours, vignette, the base,
   spawns, buildings/caches/drops, the progressive block ghost. Built once per map from `<symbol>`s.
2. **WebGL world** (`src/render/pixi/`, a PixiJS 8 canvas): everything that moves — enemies, towers and
   sentries, projectiles, particles, chain lightning, stun marks, health/shield bars, boss labels, death pops,
   the Last Stand shockwave. Positions are interpolated between worker snapshots.
3. **Overlay SVG** (`.overlay-svg`): pointer input plus selection and previews — build tile, range circles,
   upgrade button, base selection, wave medals, pending-queue counts, the base bar.

A single `requestAnimationFrame` loop in `SvgGameRoot.vue` reads the latest `SimulationSnapshot` (produced by
the simulation in a Web Worker), hands it to `PixiWorldRenderer.render`, syncs the SVG overlay managers, and
acks the snapshot. When WebGL is unavailable, or after `?renderer=svg` on any URL (kept for the browser session,
`src/render/rendererChoice.ts`), the SVG entity managers in `src/render/svg/` draw the moving world inside the
overlay SVG instead. See "Layered Renderer" and "Simulation Worker, Snapshots, and Commands" below.

## Directory Structure

```
src/
├── App.vue                      # Root component: <router-view> + global ConfirmDialog
├── main.ts                      # Entry point: createApp, Pinia, Router, persistStore.load()
├── shims-vue.d.ts               # Vue module declarations (*.vue as DefineComponent)
├── content/                     # Zod-validated game content packs (balance tables, skill copy)
│   ├── data/                    # JSON packs: towers, enemies, economy, maps, skill-tree
│   ├── schemas/                 # Zod schemas (game content, theme, LLM response, persist)
│   ├── loadGameContent.ts       # Parse + freeze all packs into GameContent
│   ├── gameContent.ts           # Singleton getGameContent() — the only way to read a pack value
│   ├── towerIds.ts              # TowerIds / TowerId vocabulary + towerTypeLabels (non-theme display names)
│   ├── themeMaps.ts             # resolveThemeMaps: the active world's maps catalog (default pack + theme override), plus its re-roll price and placement interval
│   ├── applyVariantOps.ts       # Declarative tower variant stat-op interpreter
│   └── formulas.ts              # Enemy HP mult etc. from pack coeffs
├── router/
│   └── index.ts                 # Route definitions + navigation guards (dispose engine on route change)
├── stores/
│   ├── game.ts                  # Volatile per-run state: base health, gold, wave, game state, selection, time scale (mirror only), camera, tower/base-panel/minimap/shop positions, hover state, frame id, run gem/boss counters, milestone breakdown, end-screen data, random-map params, worker reference
│   ├── persist.ts               # Persistent meta-progression: gems, unlocks, difficulty, map progress, random-map and progressive-map preferences, last-selected theme and map, sound preference (localStorage)
│   ├── ui.ts                    # UI overlay state: confirm dialogs, notifications, menu/skill-tree/stats/help/minimap context, debug panel, enemy commander selection, random-map panel, single overlayPausedSim flag for the pause an overlay takes
│   └── mapTheme.ts              # Map theme state: activeTheme, defaultTheme, availableThemes, preload/load actions, loadedThemes + menuBackgrounds caches (ensureThemeLoaded / ensureMenuBackgroundLoaded from the theme sidecars), resolvedMaps (active world's maps catalog), regionNames, ensureActiveTheme
├── composables/
│   ├── Input.ts                 # Keyboard input composable: dispatches to Pinia stores + engine via the command seam
│   ├── bonusPicker.ts           # The picker's option list (3 cards + Leave, or Unlock + Leave while sealed), the Tab wrap, and one command per option
│   ├── buildTile.ts             # currentBuildTile: the highlighted build tile — hover tile, else the map center the preview snaps to first
│   ├── usePanelDrag.ts          # Header-drag composable shared by every floating panel (mouse + touch, optional viewport clamp)
│   └── progressivePlacement.ts  # Offer selection / rotation / site probing helpers shared by the keyboard and the SVG click path
├── components/
│   ├── GameScreen.vue           # Root game layout: SvgGameRoot + HUD + shop + tower/base panels + wave countdown + debug + wave graph + overlays
│   ├── BasePanel.vue            # Base detail panel: health, both sentry gun stat blocks, upgrade/downgrade, targeting
│   ├── SvgGameRoot.vue          # Game root: ground SVG + PixiJS world + overlay SVG; creates the simulation Web Worker, owns SnapshotStore (render loop reads snapshots) and WorkerCommandDispatcher, imperative DOM rendering, SpawnManager
│   ├── TextGameRoot.vue         # Second passive renderer: monospaced <pre> static base grid + canvas overlay; own rAF loop reads getLatestSnapshot() (no worker, no ack, no input)
│   ├── MinimapPanel.vue         # Movable hovering panel (copy of TowerPanel drag pattern) hosting TextGameRoot; toggled by uiStore.showMinimap
│   ├── GameHud.vue              # Top HUD bar: lives, gold, gems, wave, speed/sound/pause/menu buttons
│   ├── GameShop.vue             # Tower shop bar: build selection with cost display and discount support
│   ├── TowerPanel.vue           # Tower detail panel: stats, targeting, upgrade/sell, specialization
│   ├── WaveCountdown.vue        # Inter-wave countdown overlay shown before each wave spawns (the wave-top medals are up for its duration)
│   ├── WaveGraph.vue            # Per-wave graph overlay: damage, gold, gems, max enemy HP
│   ├── PauseMenu.vue            # Pause menu overlay: resume, skill tree, options, quit
│   ├── ProgressivePlacement.vue # Block-offer cards (5×5 previews shaded by tile height with the active theme's region tiles, rotation, site hint) plus the paused post-placement undo button
│   ├── BonusPicker.vue          # Three-card reward picker for a supply drop or map cache: locked cache shows unlock-fee + Leave it, card copy, wave-scaled fee or Free, keyboard cursor highlight, dismiss
│   ├── HelpDialog.vue           # Help/controls overlay: How to Play / Towers / Enemies tabs (WAI-ARIA tablist) + shortcut table
│   ├── HelpTowerTab.vue         # Towers tab: per-tower stat table at a chosen level, variant rows from level 5
│   ├── HelpEnemyTab.vue         # Enemies tab: per-enemy stat table at a chosen wave
│   ├── enemyOrder.ts            # Display roster order (ground, then airborne, then boss) shared by the help enemy table and the stats composition
│   ├── progressivePreview.ts    # Shared block-preview markup: 5x5 cell rects + the on-map ghost wrapper
│   ├── detailPanel.css          # Panel chrome shared by TowerPanel and BasePanel, namespaced under .detail-panel
│   ├── MainMenu.vue             # Main menu: large theme buttons (faded menuBackground preview per theme, persisted select), meta action bar (Upgrades / Commanders / Run History) below the title, New Game section (Select Map / Progressive Run / Generate Map buttons), difficulty slider, CC0 + GitHub link footer
│   ├── MapSelect.vue            # Map selection: region tabs + themed region map with level/progressive markers (last map index persisted, region tab derived from it, first level pre-selected when none) + header buttons opening the shared GeneratedMapDialog / ProgressiveMapDialog custom-run dialogs
│   ├── GeneratedMapDialog.vue   # Generated-map custom-run dialog (teleported to body): region/level/style/width/height/seed form on persistStore, validates, resolves the active theme, starts the run via gameStore + /game
│   ├── ProgressiveMapDialog.vue # Progressive-map custom-run dialog (teleported to body): region/level/base-entries/seed form on persistStore, validates, starts the run via gameStore + /game
│   ├── RegionMap.vue            # Region map SVG renderer: mapImage background, connection lines, level/progressive markers with tooltips, best-wave readout inside the circle, earned milestone medal row above it (side glyphs lowered on 3- and 4-glyph rows so they curve around the circle top), brighter-gold circle stroke + crown on a cleared map, select/start events
    ├── regionMapProgress.ts     # Region marker progress rules: milestone medal glyphs per best wave, cleared-at-victory-wave test (the crown itself keys off persist firstClears)
│   ├── SkillTree.vue            # Skill tree: tower levels, specializations, add-ons, general upgrades
│   ├── EndScreen.vue            # Game over / victory screen: gem breakdown, navigation, and the campaign-only "Play Next" button
│   ├── ConfirmDialog.vue        # Reusable modal dialog (teleported to body)
│   ├── DebugPanel.vue           # Debug buttons: gold/gems/lives injection, wave skip, map unlock, time scale
│   ├── StatsPanel.vue           # Wave composition, enemy list, and run statistics
│   ├── HistoryScreen.vue        # Run history entries with gem breakdown formatting
│   ├── CommandersScreen.vue     # LLM commander management UI: create/edit/delete custom commanders, activate built-in or LLM commanders
│   └── EnemyChat.vue            # Draggable in-game chat panel for interacting with active LLM enemy commander
├── sim/
│   ├── Command.ts               # Command discriminated-union types (input/action/lifecycle/llm) for simulation intent
│   ├── CommandDispatcher.ts     # CommandDispatcher interface — the dispatch seam every intent flows through
│   ├── GameRunState.ts          # Per-run plain simulation state interface + pure helper functions (formerly gameStore logic)
│   ├── HostBindings.ts          # HostBindings interface — the only way the sim reaches the outside world (sound/UI/persist/confirm/gridTowerSync)
│   ├── PersistState.ts          # Plain persist state interface + pure mutation helpers (formerly persistStore logic)
│   ├── SimulationSnapshot.ts    # SimulationSnapshot + entity/meta snapshot types
│   ├── SnapshotSerializer.ts    # buildSnapshot(): serializes the engine into a plain SimulationSnapshot
│   ├── SnapshotStore.ts         # Main-thread store: holds latest snapshot and mirrors meta into gameStore
│   ├── WorkerCommandDispatcher.ts # Main-thread dispatcher: forwards commands to the worker via postMessage
│   ├── WorkerEntry.ts           # Web Worker entry: owns GameEngine, fixed-timestep loop, command-queue drain, snapshot post
│   ├── WorkerHostBindings.ts    # Worker-side HostBindings: posts sound/UI/persist/confirm messages to main thread
│   ├── WorkerProtocol.ts        # Worker↔main thread message protocol types (snapshot, playSound, notifyUi, schedulePersistSave, gridTowerSync, requestConfirm, workerReady, workerError, setTheme, dispose, snapshotAck, init, command, confirmResult)
│   ├── applyCommand.ts          # Maps a Command → GameEngine method (shared by worker and main-thread dispatcher)
│   ├── commandBus.ts            # Module-level dispatch seam (setCommandDispatcher / dispatchCommand)
│   ├── GameEngine.ts            # Core simulation: update(dt), state transitions, rewards (no RAF, no rendering; loop lives in WorkerEntry)
│   ├── ProjectileManager.ts     # Game-side projectile simulation: travel, hits, splash, chain, burn, knockback, per-hit flying damage
│   ├── ParticleSystem.ts        # Game-side particle simulation: spawn, motion, life/expiry
│   ├── WaveGraphTracker.ts      # Per-wave graph data tracking: damage, gold, gems, peak enemy HP + baseHealthFillColor (the one base-health ramp)
│   ├── MapSiteManager.ts        # Claimable site lists (buildings, caches, supply drops), tile reservations, package placement
│   ├── bossAbilities.ts         # Boss ability pool, per-wave roll without replacement, ability ticks, Mend source suppression
│   ├── mapSites.ts              # Site placement rules: per-board-kind clearance profiles, cache clearance ladders, rank hash, progressive stamp reconcile; site icons, cache unlocked flag; the buildingEffects table, building active flag, whole-board and adjacent bonus helpers, site copy
│   ├── runBonuses.ts            # Bonus cards: offer rolls, typed and specialist draws, 1.2x typed mults, wave-scaled purses and cache fee, run bonus and building effect summary parts
│   ├── stepBudget.ts            # Fixed-timestep budget: fixedDeltaSeconds, maxStepsPerUpdate, dropped-seconds accounting
│   ├── grid/
│   │   ├── Grid.ts              # Grid data structure: path, base, spawn queries, build validation
│   │   ├── Map.ts               # Procedural map generation: 36 maps, 3 regions, 6 layout styles
│   │   └── ProgressiveMap.ts    # Progressive board, stamp log replay, placement legality, generated map; progressiveBlockSize and the progressive index-space helpers
│   ├── towers/
│   │   ├── Tower.ts             # Tower stats, behavior, targeting, upgrades, variants, sell value, site bonus factors, per-shot flying damage
│   │   ├── TowerManager.ts      # Tower placement, upgrade, sell, sell-value refund/discount
│   │   ├── BaseDefense.ts       # Base health pool + base turrets: 4 corner short-range and 4 edge long-range turrets (level 4), each targeting independently; takes the whole-board half of the powered buildings
│   │   ├── towerEconomy.ts      # cashOutAmount / applyUpgradeCostReduction: the sell refund and upgrade discount rules
│   │   ├── towerFlyingDamage.ts # damageAgainstFlying(): the one place an aviary's multiplier is applied
│   │   ├── towerTargeting.ts    # towerGroundOnly / targetsLabel: the ground-only targeting rule and its label
│   │   └── SkillTree.ts         # Gem upgrade costs, unlock logic, variant definitions, general add-ons
│   ├── enemies/
│   │   ├── Enemy.ts             # Enemy types, stats, behavior, pathfinding, status effects
│   │   ├── enemyWaveStats.ts    # The one HP/damage/shield/bounty scaling curve (level, wave, late-wave, difficulty) + enemyLevelBounty
│   │   └── EnemyManager.ts      # Enemy spawning, lifecycle, death handling; owns gameplayEnemyCap and maxPendingPerSpawn
│   ├── waves/
│   │   ├── WaveManager.ts       # Wave composition, boss cadence, inter-wave timer, pre-emptive expiry (notifies the wave end at the pack's victoryWave too, so best wave records 100)
│   │   └── waveComposition.ts   # Wave-composition formulas: enemy level, unit/boss counts, progressive ramp, tier band mass
│   ├── navmesh/
│   │   ├── CrowdManager.ts      # DetourCrowd agents: path follow + avoidance → Rapier linvel
│   │   ├── NavMeshBuilder.ts    # Tiled navmesh + TileCache tower obstacles + findPath
│   │   ├── NavDistanceField.ts  # Tower-aware distance-to-base + path metrics
│   │   ├── recastContext.ts     # Lazy WASM loader for recast-navigation
│   │   ├── navmeshConfig.ts     # Clearance / corridor chamfer tuning
│   │   └── coords.ts            # Game (x,y) ↔ Recast (x,0,z) mapping
│   └── physics/
│       ├── PhysicsWorld.ts      # Rapier2d: static geometry, enemies, projectiles, EventQueue step
│       ├── ForceFieldSystem.ts  # Continuous push/pull fields (future towers)
│       ├── ContactProcessor.ts  # Collision event drain → base/tower/projectile hits
│       ├── ColliderUserData.ts  # Body tags (base/tower/enemy/projectile/sensor)
│       └── rapierContext.ts     # Lazy WASM loader for Rapier2d
├── sim-adapters/
│   └── MainThreadHostBindings.ts      # Main-thread HostBindings adapter: SoundManager/uiStore/persistStore
├── render/
│   ├── themes/
│   │   ├── index.ts             # Theme registry: MAP_THEME_MANIFEST, lazy loaders, visual meta types (SiteArtMeta.buildings keys one per mapSites buildingKinds entry)
│   │   ├── normalize.ts         # normalizeThemeImages: fetches external SVG refs, inlines them
│   │   ├── MapThemeHowTo.md     # Guide for creating new map themes
│   │   ├── scripts/             # Theme asset generators (Python): gen_polymath_art.py (patches tile variants, bases, spawns and site art into the default pack, so it owns no sprite frames; it box-checks the art it writes), gen_aftermath_theme.py, gen_chrithmath_theme.py (all three theme generators load the theme file and rewrite only the generated fields — menuBackground, towers, enemies, regions, sites, spawns — leaving the file's id/label and `maps` override untouched, and validate the `sites.buildings` key set against their own Python list of the six kinds, which has to agree with the module-local `buildingKinds` in `src/sim/mapSites.ts` rather than importing it; the two sprite generators additionally refuse to write a tower or enemy frame whose ink leaves its clip box (±16 towers, ±1 enemies) or that carries the ground-shadow color #120e0c; only gen_chrithmath_theme.py also requires every walk frame to be a byte-distinct drawing and each declared `color` to appear as a fill in its own art), gen_theme_images.py (splices mapImage/menuBackground and writes the menu sidecars), theme_field_patch.py (the raw-text value splicer the generators share), region_map_art.py / menu_background_art.py (the region-map and menu compositions the generators share)
│   │   └── data/
│   │       ├── default-map-theme.json   # Default theme data: tower/enemy sprites, tile images, base art
│   │       ├── the-aftermath.json       # Alternate "Aftermath" theme data, ships a `maps` catalog override
│   │       ├── chrithmath.json          # Alternate "Chrithmath" theme data, ships a `maps` catalog override
│   │       ├── default-menu.json        # Main-menu sidecar: only the default theme's menuBackground
│   │       ├── the-aftermath-menu.json  # Main-menu sidecar: only the Aftermath theme's menuBackground
│   │       └── chrithmath-menu.json     # Main-menu sidecar: only the Chrithmath theme's menuBackground
│   ├── rendererChoice.ts        # ?renderer=svg|webgl captured at app start into sessionStorage
│   ├── pixi/                    # WebGL world (PixiJS 8): everything that moves
│   │   ├── PixiWorldRenderer.ts # Application + layer order, view-rect mapping (viewBox meet), snapshot ingest, base-hit shake, Last Stand ring
│   │   ├── interpolation.ts     # SnapshotClock (measured snapshot interval) + MotionTrack (previous → latest position/angle)
│   │   ├── themeTextures.ts     # Rasterizes theme SVG frames to textures (currentColor and CSS vars resolved first)
│   │   ├── glowTextures.ts      # Procedural glow/dot/shadow textures; color parsing and mixing
│   │   ├── EnemySpriteLayer.ts  # Enemy sprites, flyer lift + shadow, slow tint, Mend overlay, health/shield bars, boss labels, death pops
│   │   ├── TowerSpriteLayer.ts  # Tower and sentry sprites, fire frames, muzzle flashes, level pips, damage bars
│   │   └── CombatEffectsLayer.ts # Projectile glows and trails, particles, chain lightning, stun marks
│   └── svg/
│       ├── EnemyManager.ts      # Enemy rendering pool: <use> elements, hit flash, slow filters
│       ├── TowerManager.ts      # Tower rendering pool: <use> elements, barrel rotation, level pips
│       ├── ProjectileManager.ts # Projectile rendering pool: <circle> bullets, <line> beams
│       ├── ParticleManager.ts   # Particle rendering pool: <circle> elements
│       ├── EffectManager.ts     # Lightning, stun aura, build preview, range circle, upgrade button
│       ├── UiOverlayManager.ts  # Composite enemy bar (health fill with the shield fill in front), boss HP text, wave-top medals
│       ├── SpawnManager.ts      # Spawn point rendering pool: <use> elements for spawn indicators
│       ├── MapSiteLayer.ts      # Site glyph markup (pulsing drop ring, icon glyphs, caches with HP bars and a pulsing box ring once broken, dimmed buildings) keyed by a signature cache
│   ├── siteHover.ts         # Site hover hit test (package radius, building box, nearest wins) plus siteHoverAtTile for the highlighted build tile, and tooltip copy per site state
│       ├── useSvgStaticContent.ts # Composable: builds <defs> symbols/filters + grid layer from active theme
│       ├── cameraFrame.ts       # View frame: fit, zoom, pan, reveal, wheel factor. The SVG viewBox is this frame
│       └── types.ts             # Shared types for render proxies and managers
│   └── text/
│       ├── TextGridBuilder.ts   # Static char buffer (3×3 per tile) for the <pre> monochrome base layer
│       ├── TextTowerManager.ts  # Draws tower theme icon at tile center on the canvas overlay
│       ├── TextEnemyManager.ts  # Draws enemy theme glyph at scaled enemy.x/enemy.y on the canvas overlay
│       ├── TextPathRenderer.ts  # Draws worker-authoritative enemy paths as polylines on the canvas overlay
│       ├── TextOverlayRenderer.ts # Canvas: projectile dots, HP bars, lightning lines, stun marks, building letters
│       └── types.ts             # TextRenderScale + TextThemeAccess shared interfaces
├── commanders/
│   │   ├── index.ts                 # Lifecycle: setEnemyCommander(start/stop) + stopEnemyCommander (releases held enemies via llm:routeGroup)
│   │   ├── CommanderWorker.ts       # Web Worker entry: owns CommanderBrain + memory, dispatches decide() per observation, posts commands back
│   │   ├── relay.ts                 # Main-thread relay: ~4 Hz poll of SnapshotStore, builds throttled slice, posts to worker, forwards commands via dispatchCommand
│   │   ├── protocol.ts              # Main↔worker message protocol: CommanderSnapshotSlice, MainToCommanderMessage, CommanderToMainMessage
│   │   ├── observation.ts           # Pure projection from CommanderSnapshotSlice → CommanderObservation (enemy world→tile, tower hp rename)
│   │   ├── brain.ts                 # CommanderBrain interface + CommanderMemory state + createBrain() factory
│   │   ├── stubby/brain.ts          # Sergeant Stubby: hold-then-rush (holds emerging enemies, rushes wave to base when wave completes)
│   │   └── stubbs/brain.ts          # Commander Stubbs: aggressive routing to highest-HP live tower ahead of the group; re-routes on tower-set change
│   └── llm/
│       ├── types.ts                 # LlmCommanderConfig interface + DEFAULT_LLM_SYSTEM_PROMPT constant
│       ├── schema.ts                # Message schemas for LLM API communication
│       ├── apiClient.ts             # HTTP client for posting observations and receiving commands from LLM endpoint
│       ├── systemPrompt.ts          # System prompt template for enemy commander behavior
│       └── brain.ts                 # LLM-based CommanderBrain that uses apiClient to communicate with external model
└── sound/
    └── SoundManager.ts          # WebAudio synth: compressor master bus, per-sound repeat throttle, voice cap, pitch variation, multi-note phrases
```

Other additions from the overhaul: `src/sim/enemies/damage.ts` (DamageModifiers), `src/sim/enemies/enemyCaps.ts`,
`src/sim/runCheckpoint.ts` + `src/stores/runCheckpointStorage.ts` + `src/composables/resumeRun.ts` (save/resume),
`src/components/NextWaveStrip.vue` (HUD preview, Last Stand, call-early), `src/content/gridConstants.ts` and
`src/content/themeIds.ts` (constants the worker needs without importing `@/render`), and `tests/balance/`
(headless balance harness, `npm run balance` / `npm run balance:sweep`).

## Key Design Decisions

### Layered Renderer

`SvgGameRoot.vue` stacks a ground SVG, a PixiJS canvas, and an overlay SVG (see "Rendering Architecture"). The
split follows cost and interaction: static art stays SVG (cheap after one raster, themable, crisp at any zoom),
the high-count moving world is batched WebGL, and the overlay SVG keeps the existing CTM-based input and the
vector UI marks unchanged.

- **One camera.** `assignDisplayedRect` writes the same `viewBox` to both SVGs and calls
  `PixiWorldRenderer.setViewRect`, which reproduces `preserveAspectRatio="xMidYMid meet"` (uniform scale
  `min(viewportW / rect.width, viewportH / rect.height)`, centered). Mouse → world still inverts the overlay
  SVG's CTM, so no click code knows about WebGL.
- **Interpolation.** `SnapshotClock.observe(frameId)` measures the interval between snapshot arrivals (smoothed)
  and `blend(now)` runs 0 → 1 across it. Each entity's `MotionTrack` holds its previous and latest snapshot
  position and angle, so the world draws one snapshot interval behind and motion is continuous whatever the
  worker's step cadence. A paused run posts no snapshots, so blend settles at 1.
- **Textures.** Theme frames are SVG fragments (enemies in a 2-unit box, towers in a 32-unit box). At run start
  they are wrapped in a standalone `<svg>`, `currentColor` and `var(--x)` are resolved to literals (an `<img>`
  sees neither), decoded via `Image.decode()`, and turned into 128 px textures. A type with no frames draws a
  tinted soft dot.
- **Restraint.** No red hit flash; bars only when damaged or shielded; additive glows are small; the base-hit
  shake moves only the WebGL layer, by at most 2.5 px, so aiming is unaffected.
- **Fallback.** If `Application.init` fails (no WebGL) the run uses the SVG entity managers; the render loop
  branches on `worldRenderer.ready`. The loop starts only after the WebGL init settles, so a run never switches
  renderers mid-way.

### SVG Entity Managers (fallback path)

The SVG entity managers are the fallback path. All visual content — grid tiles, towers, enemies, projectiles,
particles, and effects — can be rendered as SVG elements.

- **Vue (Declarative):** Manages structural changes (map loading, building/selling towers, opening shops). Mounts the root SVG and static layers via `v-html` for the grid.
- **GameEngine (Logic, in Web Worker):** Orchestrates all game logic (enemy movement, tower targeting, projectile updates, wave management). Constructor takes plain `PersistState` + `ThemeBundle` + `HostBindings` + `mapIndex` (plus optional `randomMapParams` and `particleSpawner`) — no Pinia, no canvas reference. `loadMap(mapIndex)` loads catalog maps; `loadRandomMap(...)` and `loadProgressiveMap(config)` load custom runs (`customRandomMapIndex` / `customProgressiveMapIndex`). `GameRunState` is created internally in `_initMap`, not passed in. `handleClick()` accepts world coordinates; `setHover` was removed (hover is main-thread-only UI state). The engine runs inside the Web Worker (`src/sim/WorkerEntry.ts`), not on the main thread.
- **Direct DOM (Imperative Rendering):** A main-thread `requestAnimationFrame` loop reads the latest `SimulationSnapshot` from the `SnapshotStore` and writes per-frame properties via `setAttribute` and `style.transform`. It does not call the engine directly — all intent flows in as `Command`s and all state flows out as snapshots. Bypasses Vue's reactivity system for hot paths.

The SVG structure is:

```
<svg class="game-svg" viewBox="originX originY width height">  <!-- viewBox is the camera -->
  <defs>  <!-- <symbol> templates, filters, per-map gradients -->
  <g ref="worldLayer" class="camera-wrapper">  <!-- identity transform; grid and entities share it -->
    <g class="grid-layer" v-html="gridContent"></g>
    <g ref="entityLayer"></g>      <!-- Towers & Enemies as <use> elements -->
    <g ref="uiOverlayLayer"></g>   <!-- HP bars, shield bars, boss text -->
    <g ref="projectileLayer"></g>  <!-- Projectiles as <circle>/<line> -->
    <g ref="effectLayer"></g>     <!-- Particles, lightning, stuns -->
  </g>
</svg>
```

**Key SVG concepts:**

- `<symbol>`/`<use>`: Sprite definitions are `<symbol>` templates in `<defs>`, instantiated as `<use>` elements. Animation is driven by updating the `href` attribute each frame.
- CSS transforms on SVG: Elements use `transform-box: fill-box; transform-origin: 0 0;` for predictable positioning.
- CTM-based input: Mouse coordinates are converted to world space via `worldLayer.getScreenCTM().inverse()`. The viewBox is the camera and `worldLayer` keeps an identity transform, so that CTM is the viewBox mapping. A transform on the group would be included too, which is why the group is not also scaled.
- Click handling is centralized on the SVG root — no per-element `@click` handlers. `gameEngine.handleClick(worldX, worldY)` determines what was hit programmatically.

`GameScreen.vue` renders `<SvgGameRoot>` as a sibling with HUD/shop/tower panel overlays. Vue does **not** touch per-frame rendering. The component creates the Web Worker, posts `lifecycle:init` (with `persistState` + `themeBundle`), owns `SnapshotStore` and the `WorkerCommandDispatcher`, reads the reactive snapshot mirror from Pinia stores, and cleans up on unmount (posts `lifecycle:dispose`, awaits the worker's `disposed` ack, then terminates). The SVG mounts/unmounts with the `/game` route.

**Worker disposal has exactly one owner per leave, and `GameScreen` is never it.** On a route change away from `/game` the router guard (`awaitDisposeWorker`, module-private to `router/index.ts`) runs first — before the old view unmounts — and posts `lifecycle:dispose`, waits for the `disposed` ack (with a short safety timeout), terminates, calls `gameStore.clearWorker()`, and saves progress. `SvgGameRoot.onUnmounted` is the fallback owner for unmounts the guard does not see: it runs the same dispose/terminate sequence only while `gameStore.worker` still names its worker (so a leave the guard already handled is skipped rather than double-disposed against a terminated worker), and it detaches the terminate behind `void promise.then(...)` so unmount is never blocked. Vue runs child `onUnmounted` before parent `onUnmounted`, so this all happens before `GameScreen.onUnmounted`, which only removes its popstate listener.

**Overlay gating is split.** `GameScreen` gates `WaveCountdown`, `PauseMenu`, `SkillTree`, `StatsPanel`, `MinimapPanel`, and `HelpDialog` with `v-if` on the `uiStore`/`gameStore` flag. `BonusPicker`, `ProgressivePlacement`, `TowerPanel`, and `BasePanel` are mounted unconditionally and gate their own content (the first two on their store state, the last two on the resolved selection), so the parent cannot be the single place that decides what is on screen.

### Four Pinia Stores

- **`gameStore`** — reactive mirror/projection of the simulation `SimulationSnapshot`. The worker is authoritative for simulation state; `gameStore` holds the subset the Vue UI binds to (lives, gold, wave, game state, selection, time scale, dialog visibility, frame id, run gem/boss counters, milestone breakdown, end-screen data) and is updated by snapshot diffs each frame. Main-thread-only state (camera, hover tile, hover-upgrade-button, tower/base-panel/minimap/shop positions, random-map params, worker reference) also lives here. Reset when starting a new map. `timeScale` is in the mirrored set and is **not** written by the UI (the sim lowers it itself on boss emergence — see "Worker-TimeScale Is Snapshot-Only").
- **`persistStore`** — persistent meta-progression (gems, unlocked skills, map progress, difficulty, general add-ons, random-map and progressive-map preferences, last-selected theme and map) and LLM commander configurations (`llmCommanders` array). Auto-saved to `localStorage` via manual `save()` calls.
- **`uiStore`** — UI overlay visibility and confirm dialog state, plus notifications, minimap toggle, enemy commander selection ("none"/"stubby"/"stubbs"), random-map panel visibility, and one `overlayPausedSim` flag that owns the pause the overlays take. `beginOverlayPause()` pauses only when the sim is actually running (so opening a second overlay on top of a paused one does not dispatch a second toggle), and `endOverlayPause()` resumes only when the last of `showPauseMenu` / `showSkillTree` / `showStatsPanel` / `showHelpDialog` has closed — the getter `anyPauseOverlayOpen` is what it tests. One flag, not four `wasPlayingWhen…` booleans: with per-panel flags, closing an overlay underneath another one resumed the run behind the overlay that was still up. Resume authority is the flag rather than `gameStore.state`, since the flag is set exactly when this store dispatched the pause. `Space` follows the same model — it calls `closeAllDialogs()` when `anyPauseOverlayOpen`, and only falls through to toggling the sim when nothing is up.
- **`mapThemeStore`** — map theme state: `defaultTheme` (preloaded at app init for synchronous access by non-game screens) and `activeTheme` (resolved for the current run), plus `availableThemes` and preload/load actions. Also exposes `resolvedMaps` (the active world's effective maps catalog, `theme.maps` absent when the theme carries no override), `regionNames` (per-region display names, active theme over default over `Region N` fallback), and `ensureActiveTheme()` (resolves `activeTheme` to `persistStore.lastSelectedThemeId` before a run starts, so the main thread and worker both use the active world's catalog).

### Confirm Dialogs as a Single Component

`ConfirmDialog.vue` is mounted globally in `App.vue` and uses `<Teleport to="body">` to render above all layers. Driven by `uiStore.confirmDialog` state.

### Simulation Worker, Snapshots, and Commands

The simulation runs in a Web Worker; the main thread renders and produces intent. They communicate only through a **snapshot + command stream**, as detailed in `plans/ArchitecturePlan.md` §3.

- **Worker owns the engine.** `src/sim/WorkerEntry.ts` constructs `GameEngine` (with plain `GameRunState` + `PersistState` + `HostBindings` + `ThemeBundle`, not Pinia), runs a `setTimeout` fixed-timestep loop, drains a command queue at the start of each tick, and posts a `SimulationSnapshot` every tick. `requestAnimationFrame` is unavailable in a worker, so a `setTimeout`-driven loop is used instead.
- **Commands in (`src/sim/Command.ts`).** All intent is a typed `Command`: `input:*` (e.g. `input:click`), `action:*` (pause, cycle speed, upgrade, sell, select tower/build type, targeting, …), `lifecycle:*` (`init`/`dispose`), and future `llm:*`. The main thread dispatches via `commandBus.dispatchCommand` → `WorkerCommandDispatcher`, which forwards through `postMessage`. Hover and camera are main-thread-only and never become commands.
- **Snapshots out (`src/sim/SimulationSnapshot.ts`, `SnapshotSerializer.ts`).** Each tick the worker serializes plain-data DTOs — `enemies`, `towers`, `projectiles`, `particleSpawns` (sparse spawn requests), `spawnStates`, `paths`/`pathsVersion` (worker-authoritative enemy paths for highlight rendering), `waveGraphDots`/`waveGraphDotsGeneration` (per-interval wave-graph data, shipped only when generation changes), `gridLayout` (constant map layout for the commander worker, omitted once cached), `progressivePlacements` (progressive stamp log, shipped only when `layoutGeneration` changes), `lightningEffects`/`stunEffects` (ephemeral visual effects, `undefined` when their buffers are empty; each carries the `simSeconds` at which it resolved, and a stun effect carries the `targetId` it stunned), plus a `meta` scalar block (lives, gold, wave, selection, `lastScaledDt`, etc.) and a `persistDirty` flag. Snapshots are versioned: `snapshotSchemaVersion` (exported from `SimulationSnapshot.ts`) is stamped on every snapshot and `SnapshotStore.apply` rejects a snapshot from another schema version (warn once, keep the previous). Enemy animation payloads (walking/hitReaction/attack theme objects with inline SVG) are **not** shipped — they are constant per type and the render proxies resolve frames from the active theme; only timing marks (`hitAnimTime`, `attackAnimTime`, `gameSeconds`) ride the snapshot. `SnapshotSerializer.buildSnapshot` reads entity fields directly; effects are *peeked* (never consumed) during build, and `WorkerEntry` consumes the particle/lightning/stun buffers only after a successful `postMessage`, so a built-but-not-posted snapshot re-ships the same effects instead of dropping them. The render managers' `syncFromGameEngine` signatures take these snapshot arrays.
- **Reactive mirror (`src/sim/SnapshotStore.ts`).** On the main thread, `SnapshotStore` holds the latest snapshot and diff-mirrors `meta` into `gameStore` (the reactive projection). The rAF render loop reads from the `SnapshotStore`, never from the engine. `gameStore` is a cache; the worker is authoritative, and reconciliation happens within one frame.
- **HostBindings seam (`src/sim/HostBindings.ts`).** The sim reaches the outside world only through `HostBindings`: `playSound`, `notifyUi`, `schedulePersistSave`, `syncGridTower`, `requestConfirm`. Implemented twice — `WorkerHostBindings` (worker → `postMessage`) and `MainThreadHostBindings` in `src/sim-adapters/` (main thread → `SoundManager`/`uiStore`/`persistStore`). This seam is what made the worker migration behavior-preserving at every step.
- **Persistence batching.** The worker sets `persistDirty` on persist mutations and the host flushes `schedulePersistSave` only on significant events (wave change, game-over/victory, new milestone claim, or a 5s fallback), avoiding a `localStorage` write per mutation.

### Snapshot Backpressure (Worker → Main Ack Gate)

The worker simulates at a fixed 60 Hz unconditionally, but `buildSnapshot()` +
`postMessage()` are **gated** on the main thread having consumed the previous
snapshot. This avoids allocating and structured-cloning a snapshot on ticks the
renderer never drained (underpowered machines, 30 Hz displays, brief main-thread
stalls). The gate never blocks the simulation — only the snapshot build/post.

- **Handshake:** the worker sets a module-level `awaitingAck = true` after each
  post and records `lastPostedFrameId`. The main thread's rAF render loop sends
  `{ type: "snapshotAck", frameId }` once per *rendered* frame (after the
  render-manager `syncFromGameEngine` calls, before rescheduling rAF). The worker
  clears `awaitingAck` only when `frameId >= lastPostedFrameId`, so a stale ack
  (a duplicate render, a late ack after a newer post) cannot release the gate
  early. A running-idle tick with `awaitingAck === true` drops the build+post
  entirely.
- **Forced posts bypass the gate** (so input latency stays ≤1 frame): the
  *baseline* (first snapshot after `(re)init`) and any tick where a `Command`
  mutated visible state (`stateMutatedThisTick`, paused **or** running). A
  running-command post sets `awaitingAck = true` (next running tick throttles
  again); a paused-command post sets `awaitingAck = false` so a follow-up forced
  post isn't swallowed. Plain paused-idle posts nothing. A placement hold that
  has not yet ridden a posted snapshot is forced the same way
  (`placementHoldPosted` in `decideSnapshotPost`). The hold pauses the run inside
  the arming tick, so without that force the ack gate drops the frame and every
  later tick is paused-idle.
- **Behavior-preserving:** the renderer always shows the latest snapshot, so
  dropped intermediate frames are automatically replaced by current state at the
  next post. `startLoop()` resets `awaitingAck = false` so a fresh run starts
  unblocked; the terminal branch posts unconditionally before `stopLoop()`.
- **Over-acking is harmless:** if the main thread renders a stale snapshot twice
  (e.g. 60 Hz main / 30 Hz effective worker) it acks twice; the worker may post
  one redundant snapshot. No semantic change.

**Multiple consumers (future).** The gate assumes a *single* acking consumer:
the next post is released by the one `snapshotAck` the main thread sends. If a
second consumer (e.g. a replay recorder, a second view, or a debug inspector)
reads the stream, the single-ack model is insufficient — a slow or absent second
consumer would stall the stream for the primary renderer. Supporting multiple
consumers will require either (a) a per-consumer ack with the worker releasing a
post only when *all* registered consumers have acked, or (b) monotonic snapshot
sequence ids so each consumer acks independently and the worker posts when the
*latest* snapshot has been consumed by the slowest consumer. A safety
max-latency fallback (post anyway if `awaitingAck` has been true beyond N ms)
 should also be reconsidered then so a stalled consumer cannot starve the others.
This is the main open design point before introducing additional stream readers.

**Staleness of delayed effects.** The ack gate above can hold a snapshot across
many worker ticks, and lightning/stun effects sit in a peeked buffer until a post
lands — so an effect can reach the renderer several sim-seconds after it resolved.
A bolt carries the `simSeconds` it was fired at, and `EffectManager` ages it on
arrival by `snapshot.meta.simSeconds - effect.simSeconds`: an effect that already
spent its whole visible life in the buffer is dropped, and a partially-spent one
fades in from where it actually is. Without the stamp a delayed effect restarted
at full life on a position the world had left, which read as lightning lagging
seconds behind the towers firing it.

### Lightning and Stun Effect Pools

`EffectManager` holds two `Map`s of live effects — keyed by a generated id for
lightning, and by the stunned enemy (falling back to a rounded position) for stun
marks. Three rules keep them from falling behind the action:

- **Age before draw.** Both `syncLightning` and `syncStun` decrement every live
  effect's life in a pass that runs *before* the pool-bounded draw loop. The stun
  pass used to decrement inside the draw loop, so every entry past the last pool
  slot never aged, never expired, and held its slot for the rest of the run —
  new marks queued behind immortal entries and the pool wedged at whatever
  positions those entries froze on.
- **Evict oldest on add.** The maps are capped at `LIGHTNING_POOL_SIZE` (20) and
  `STUN_POOL_SIZE` (50) when an effect is *inserted*, dropping the oldest.
  Insertion order then leaves the newest batch on screen, so what you see is the
  bolts and marks the sim just fired rather than the stalest it still holds. (The
  pool table in `src/render/svg/types.ts` records this; the draw loop's `break` is
  now a backstop, not the eviction path.)
- **One mark per enemy.** A stun mark is keyed on `targetId` and re-centered each
  frame on that enemy's live position from the snapshot's enemy list (falling back
  to the shipped `x`/`y` once the enemy is gone). Keying on position minted a new
  entry every snapshot the enemy shifted by a tenth of a pixel — roughly 18 live
  entries per stunned enemy, all iterated twice per rendered frame. A refresh
  restarts the flash, since a new stun application is a distinct event from the
  one already showing.

A stun group glows on its outer arc only. The inner white arc's points are
rewritten every rendered frame, and a `feGaussianBlur` + `feMerge` per arc
doubled the SVG filter work during a lightning barrage — slow main-thread frames
throttle the snapshot stream, which is what makes these effects lag in the first
place.

### Second Renderer (Text Minimap)

The **Minimap** is a fun second renderer that consumes the same `SimulationSnapshot`
data the SVG renderer drains, but draws the map as a monospaced text grid (3×3
characters per tile) with a thin dot/line canvas overlay for projectiles and
minimized effects. It is the first concrete test of the "multiple consumers"
open design point above.

**It is a passive second consumer of the snapshot, not a second acking reader.**
The simulation's snapshot stream is single-ack gated (§"Snapshot Backpressure"),
and `SvgGameRoot.vue` is the *sole* acker. To avoid that gate entirely, the Minimap
reads the snapshot via the existing module-level `getLatestSnapshot()` exported
from `src/sim/SnapshotStore.ts` (the same seam `StatsPanel` uses). `TextGameRoot.vue`
runs its own `requestAnimationFrame` loop, clears + redraws its `<canvas>` overlay
each frame from `getLatestSnapshot()`, and **never posts `snapshotAck`** (and never
touches the worker). This makes it a true "second view" of the already-drained
snapshot — behavior-preserving, no worker/ack changes. No `gameStore` snapshot field
is introduced; the panel resets on a new run automatically because
`uiStore.initForRun` resets `showMinimap` to its default (`false`).

**Layering.** A single `<pre>` cannot be per-cell colored, so rendering splits:
- the `<pre>` base layer is the static, dim monochrome grid (`TextGridBuilder`),
  built once on mount — terrain `·`, path spaces, base `#`, spawn `S`;
- the `<canvas>` overlay draws all dynamic content each frame: tower glyphs
  (theme `icon`/`color`) at tile centers, enemy glyphs (theme `shape` →
  `getEnemyGlyph` → glyph, in theme `color`) at the enemy's scaled continuous
  `enemy.x/enemy.y`, plus projectile dots, HP bars, lightning lines, and stun marks
  (`TextTowerManager` / `TextEnemyManager` / `TextOverlayRenderer`).

**Coordinate mapping.** Because monospace glyphs are taller than wide, the overlay
uses *separate* x/y scales so glyphs sit exactly in their `<pre>` cells:
`cellWidthPx` (char advance) and `cellHeightPx` (line box) are measured on mount
(with a non-zero `fontSize`-derived fallback when `measureText` returns 0, e.g.
jsdom). Canvas size = `grid.width*3*cellWidthPx` × `grid.height*3*cellHeightPx`;
`scaleX = (3*cellWidthPx)/36`, `scaleY = (3*cellHeightPx)/36`. The `<pre>` and the
`<canvas>` share one computed font/line-height so they align. The canvas managers
take the `CanvasRenderingContext2D` as a constructor-free `render(ctx, …)` parameter
(rather than calling `canvas.getContext` internally) so they are testable with the
global `mockCtx` from `tests/setup.ts`.

### LLM Enemy Commander

A pluggable AI layer that issues `llm:*` commands to influence enemy behavior
(hold positions, route to waypoints, set targeting). Two built-in "brains" ship as
stubs for future LLM integration.

**Architecture.** Three pieces:

- **Relay** (`src/commanders/relay.ts`): Main-thread, passive `SnapshotStore` reader
  at ~4 Hz. Builds a `CommanderSnapshotSlice` (throttled, not full snapshot), posts
  to the commander worker, and forwards returned `Command[]` via
  `commandBus.dispatchCommand`. Owns a `gridLayout` cache keyed to `runId` so the
  one-shot feed-off toggle stays valid across worker restarts within a run. Does
  **not** post `snapshotAck` — the single-ack backpressure gate (§"Snapshot
  Backpressure") is untouched. A run restart (engine reloads a map → `runId` bumps)
  drops the stale `gridLayout` cache so the previous map is never forwarded to the
  worker for the new run.
- **CommanderWorker** (`src/commanders/CommanderWorker.ts`): Dedicated worker running
  the brain. Receives `start`/`stop`/`observation` messages. On each observation,
  builds a `CommanderObservation` from the slice, calls `brain.decide(observation,
  memory)`, and posts the returned `Command[]` back. Resets memory on `runId` change.
- **Brains** (`src/commanders/brain.ts`, `src/commanders/stubby/brain.ts`,
  `src/commanders/stubbs/brain.ts`): Pure functions of `CommanderObservation` +
  `CommanderMemory` → `Command[]`. `CommanderMemory` is worker-owned scratch (phase,
  seen-by-wave, last-rush-wave, tower signature, cached grid layout).

**Observation** (`src/commanders/observation.ts`): Pure projection — enemy world x/y
→ tile via `meta.tileSize`, tower `health/maxHealth` → `hp/maxHp`, pending spawn
count summed across `spawnStates`. Field names are intentionally stable for a future
LLM commander (§ArchitecturePlan §4.3).

**Protocol** (`src/commanders/protocol.ts`): `CommanderSnapshotSlice` is the
intentional input contract — a throttled, abstracted slice of the full
`SimulationSnapshot` (enemies, towers, spawnStates, meta) plus a `gridLayout`
cache supplied by the relay, not the whole thing.

**Two built-in brains:**

- **Sergeant Stubby** (`src/commanders/stubby/brain.ts`): Hold-then-rush. While a
  wave is still emerging (`remainingScheduledSpawns > 0` or `pendingEnemyCount > 0`),
  holds each newly-seen enemy at its current tile via `llm:routeGroup(enemyIds,
  hold: true, holdTile)`. Once the wave finishes emerging, releases all held enemies
  of that wave in one `llm:routeGroup(enemyIds, hold: false, [])` rush to the base.
  State keyed by wave number so
  spillover never dilutes a prior wave's rush.
- **Commander Stubbs** (`src/commanders/stubbs/brain.ts`): Aggressive, never holds.
  Reads the live nav distance field. For each newly-seen enemy, picks the highest-HP
  live tower that is *ahead* (strictly closer to the base on that field) of the group's
  representative tile, snaps a terrain tower to the nearest path tile for the distance
  read, and issues `llm:siegeTower`. Re-routes whenever the tower set signature changes.

**Lifecycle** (`src/commanders/index.ts`): every `setEnemyCommander(id)`, including built-ins and `"none"`, calls `stopEnemyCommander()` before a new relay starts. That dispatches `llm:routeGroup(enemyIds, hold: false, [])` and `llm:setTargeting(enemyIds, mode: "default")` for every live enemy, then `llm:setSpawnOrder` with `clear: true`, then stops the relay. The route command returns held enemies to default pathing. The targeting command clears an engagement policy, which `releaseToDefault` leaves in place. The clear drops a latched emerge order so the next wave is not parked after this commander is gone.

**LLM Commanders:** For custom external LLM integration, `persistStore` maintains an array of `LlmCommanderConfig` entries (id, name, endpointUrl, token, modelName, contextLimit, commanderInstructions, systemPrompt, requestTimeoutMs, pauseForCommander, decisionIntervalMs, reasoningEnabled). The model may also emit `llm:setSpawnOrder` (a standing order applied inside `EnemyManager.spawn`) and `llm:releaseHeld` (release living holders, optionally by wave and spawn index). When an LLM commander is activated via `setEnemyCommander(id)`, the relay starts with `"llm"` mode and passes a plain copy of the config. The store value is a Pinia proxy, and `postMessage` throws `DataCloneError` on that proxy, which would leave the worker running with no start message. The worker's LLM brain (`src/commanders/llm/brain.ts`) resends the conversation transcript on each call: the system prompt, prior snapshots and deltas, and the model's own replies. Later turns send a delta of new and changed enemies (including removals, routing, targeting, and distanceToBase), changed towers, and removed towers. Each live tower includes `distanceToBase`, snapped to the nearest path, spawn, or base tile; a tower at 0 hp is omitted and listed in `removedTowers`. The wave summary includes base hp and the inter-wave countdown. A full snapshot replaces that transcript when the context budget is exceeded or the instructions change. A markdown fence around the JSON is stripped; a rejected reply is not kept, and the next user message includes the rejection reason. Identical failure toasts are suppressed until a reply is accepted. `apiClient.ts` posts to the configured endpoint at temperature 0.2. The abort timer is `requestTimeoutMs` (default 30 seconds, save version 4). `pauseForCommander` defaults off and is backfilled on load without a save-version bump. When it is set, the worker posts a hold for the in-flight request; the sim applies `action:commanderHold`, which stops the clock while the run stays `playing`, because `GameState.PAUSED` makes the worker skip decide. The hold releases when the reply is applied, the request fails, or the relay stops. The HUD shows "Paused for commander". The worker waits `decisionIntervalMs` (default 1 s, range 1–10 s) after a request finishes before the next one. Missing or out-of-range values backfill to 1 s on load, still without a save-version bump. A draggable `EnemyChat.vue` panel lets players send messages, edit commander instructions, and change pause, the Reasoning checkbox, and that delay on the running commander via `postUpdateCallSettings`. Reasoning off sends the chat-completions disable fields (`reasoning_effort: "none"`, `enable_thinking: false`, `chat_template_kwargs`, `thinking.type: "disabled"`, `reasoning.enabled: false`). Reasoning on sends the matching enable fields with effort `medium`. Missing `reasoningEnabled` backfills to false without a save-version bump. Its Log column shows the raw model body and a per-turn command summary from a worker `trace` message; the log is in-memory, capped at 50, and cleared when the commander changes. A repeated failure is still traced when its toast is suppressed. An empty `content` field uses `reasoning_content`, then `reasoning`, as that body. An instruction edit is posted with `postUpdateInstructions()` and saved on the active commander only when the text changed. Deleting the active commander deactivates it. The commanders form can test the unsaved endpoint without saving or starting the relay.

### Physics + Navmesh (Rapier2d + Recast/DetourCrowd)

Full-physics motion: DetourCrowd owns path follow + local avoidance; Rapier owns hard collision, impulses/forces, aura sensors, and enemy↔base/tower contact events. Projectiles are not Rapier bodies: `ProjectileManager.postPhysics` sweeps each shot's step segment against enemies in plain JS. See `plans/FullPhysics.md`.

**Tick order:** `preStep` → `crowd.update` → `forceFieldSystem.apply` → `projectile.prePhysics` → `physics.step(EventQueue)` → contact drain → `postStep` → `projectile.postPhysics`.

**Rapier (`PhysicsWorld`):**
- Static: base cuboid, tower cuboids (tagged), corridor walls with convex-corner chamfers.
- Dynamic enemy circles (mass by type, CCD for fast runners); enemy–enemy collisions off (Crowd avoidance).
- Projectiles are swept in JS (`castShapePierce` over enemy circles), not simulated bodies.
- Impulse knockback + ballistic window; `ForceFieldSystem` continuous push/pull seam (no push towers yet).
- Contact events for enemy↔base / enemy↔tower / projectile↔enemy.

**Recast (`NavMeshBuilder` + `CrowdManager`):**
- Tiled navmesh + TileCache tower obstacles; choke/full block is legal.
- Siege mode: enemies attack blocking towers until ghost, then repath to base.
- Per-type crowd profiles; move-target caching; sparse agent resync on body drift.
- `NavDistanceField`: tower-aware distance-to-base + path metrics for commanders/UI.
- Wall-block cornering: path-tower cuboids get the same corner chamfer terrain
  towers do wherever the tower corner juts into open corridor (wall-pair S-bends);
  a default-routing enemy pinned on tower contact gets a walk-only recovery
  (corridor re-plan + alternating tangential nudge) — pins never convert to siege.
  The breach decision anchors on the nearest tower-free tile so a body rounding a
  chamfered corner (center inside the blocked tile) cannot misread its lane as
  sealed and misfire a siege.

**Commanders:** snapshot ships `navField` (relay-cached); Stubbs uses live distances and issues `llm:siegeTower`.

### Progressive Maps

Map indexes from the catalog size (36, `getGameContent().maps.levels.length`) through the next 12 entries are the progressive variants in `maps.json` (`progressive.variants`: 3 regions × entry counts 1–4); `isProgressiveMapIndex` in `ProgressiveMap.ts` owns that range test. `resolveGeneratedMap` builds the starting board with `createProgressiveBoard`. The generated map's `style` is `"progressive"`.

**Custom progressive maps.** The "Progressive Map" dialog (`ProgressiveMapDialog.vue`, opened from the map-select header or the main menu's New Game section) starts a custom run from a player-chosen `ProgressiveConfig` (region, level 1–12, base entries 1–4, seed with auto-roll when blank). Custom progressive runs use `mapIndex` `customProgressiveMapIndex` (-2) and carry their config as `progressiveMapParams` on the worker init message and on the run-history entry (custom "Generated Map" runs use `customRandomMapIndex` (-1) + `randomMapParams` the same way; both sentinels live in `src/sim/GameRunState.ts` beside `isCustomMapIndex`). Run-time code recovers the config from the live map via `progressiveConfigFromMap(map)` — `boardToGeneratedMap` writes `regionId` / `level` / `entryCount` / `seed` back onto every rebuild — so `gameStore`, `SvgGameRoot`, `ProgressivePlacement`, and `GameEngine` need no config plumbing for custom runs; `progressiveConfigForIndex` remains only where a catalog index is the input (MapSelect variant entries, `resolveGeneratedMap`). Gem map multipliers are `gemMultiplierForRegionLevel(regionId, level)` (`getGameContent().economy.mapGemMultipliers[regionId * 12 + level - 1]`) for every map kind, custom runs included. A progressive run, catalog variant or custom, also adds `progressiveEntryGold(entryCount)` (`getGameContent().economy.progressiveGoldPerEntry`, 50 per base entry beyond the first: +0 / +50 / +100 / +150 for 1–4) on top of the region's `StartingGold`. `GameEngine._applyStartingBonuses` and `gameStore.initMap` both apply it, so the HUD does not flash the unboosted value; the starting-gold add-on still applies only in the engine. Custom runs of either kind skip map-progress persistence (best waves, unlocks, first clears, milestone claims) because those key on `mapIndex >= 0`.

The board uses absolute block coordinates. The base block is `(0, 0)` and north is negative Y. Each block is 5×5 tiles. `generateProgressiveCatalog` builds 12 templates from the variant seed: path patterns (straight, jogged straight, elbows, ringed elbow, tee, plus; the open-center variants carve the middle tile as terrain) plus two terrain fills. Terrain height is `slope`, `peak`, `roughSlope`, or `scatter`, stored on the template tiles as height 1–4. Path tiles are height 1.

`boardToGeneratedMap` writes `originTileX` / `originTileY` from the block bounds minus a one-block margin. `Grid.worldOriginX/Y` is that origin times the 36px tile size. West or north growth lowers the origin so an existing tile keeps its world position. `Grid.replaceFromMap` returns `shiftX` / `shiftY` and applies that shift to `blocked`, `terrainTowers`, and `ghostTowers`. Callers add the same shift to tower tile indexes and enemy route tiles. Enemy and tower world positions are not moved.

The worker's `progressivePlacements` array is the authoritative layout. Each stamp is a template index, rotation, block coordinates, and `fill`. `SnapshotSerializer` ships the array only when `layoutGeneration` differs from `lastPostedLayoutGeneration`, then records that generation, the same gating the wave-graph dots use. `layoutGeneration` 0 is the start board and ships on the first snapshot. `SnapshotStore` calls `gameStore.applyProgressiveLayout`, which replays `generateProgressiveMap(config, stamps)` into a new main-thread `map` and `Grid`. The main thread does not share the worker's grid object.

A hold opens when the wave is greater than 0, less than `getGameContent().economy.victoryWave`, and a multiple of the world's block placement interval: `themeProgressivePlacementInterval(worldMaps, wave)` (in `src/content/themeMaps.ts`) walks `progressive.placementIntervalSteps` in order and the last step with `afterWave` below the wave wins — the default ladder (steps 0/3, 30/4, 50/5) is every 3 waves, every 4 after wave 30, and every 5 after wave 50. `onWaveCleared` arms resume mode `"countdown"`. `onWaveExpired` arms `"expire-advance"`. `armPlacementHold` draws 2 offers, or 3 when `generalAddons.progressiveThirdChoice` is set, sets `progressivePlacementHold`, pauses the run, clears the selected tower and build type, and sets `WaveManager.advanceHeld`. The snapshot that first carries that hold is forced through the ack gate (`decideSnapshotPost`). The run pauses inside the arming tick, and later paused ticks post nothing until a command, so an unforced drop leaves the block cards hidden until a key. Pause and speed inputs are ignored for the duration (`Input.ts`, `togglePause`, `cycleSpeed`). Shop clicks and tower digits 4–9 are ignored too. Digits 1–3, Tab, and Shift+Tab select an offer on the main thread. `R` and a second click on the selected card rotate through quarter-turns that have a legal site. Arrow keys move `progressiveSelectedSite` among the sites at that rotation. Enter places that site. While the hold is open, a right click on a placement space rotates the block through the same probe the `R` key uses (`rotateProgressiveBlockAt` in `src/composables/progressivePlacement.ts`, which the click handler in `SvgGameRoot.vue` calls before any tower interaction; non-primary buttons are ignored everywhere else). Selecting or rotating a block also cancels build mode and clears the selected tower. The place command carries the quarter-turn count.

`drawBlockOffer` keeps the templates unique. When any template can extend an opening (a legal site that docks onto an existing path mouth and leaves at least one new mouth), one of those templates is reserved before the rest of the slots are filled, then the offer is shuffled. Terrain-only offers happen only when no path template extends. `action:rerollProgressiveOffer` spends `themeProgressiveRerollGoldPerWave(worldMaps)` (3) times `currentWave` gold and draws again. Wave 3 costs 9. It does not spend, and does not read `progressiveRng`, when gold is short or `offerHasAlternative` says the current set is the only valid one. The command returns true so the paused worker still posts the new offer.

`placementLegal` is the edge rule plus, for a path template, a durable opening. `placementEdgeLegal` is the shared-edge and mouth match; a terrain template (zero mouths) stops there and does not consume an opening. A path stamp has to leave an unfixed spawn facing an empty cell where some path template is edge-legal, that follow-up has a new mouth facing another empty cell (`placementExtendsOpening`), and the cell beyond that mouth itself admits a path template. An elbow that turns the only path into a cell already bordered on the other three sides fails, and so does a bridge that joins the last two openings. Joining two openings while a third durable opening remains is legal, and that placement still drops the two joined spawns. `legalSites`, the offer drawer, the ghost, and `commitPlacement` all use `placementLegal`, so the dead-end rotation is not offered and a direct place returns null. Hole fill of a side pocket (`mouthCount <= 1`) still runs when another durable opening remains. `applyPlayerStamp` calls only the edge rule, which keeps the continuation search from recursing into itself.

A click on a pattern ghost dispatches `action:placeProgressiveBlock`. A click that misses a site does not select a tower. The worker checks that the template is in the current offer, then probes the walk mesh on a throwaway grid built from the player stamp alone (hole fills are non-walkable terrain and do not move spawns, so they do not change the mesh). A failed probe calls `notifyUi` with a placement toast and returns without `commitPlacement`, so `progressiveRng`, the stamp log, and the hold are unchanged. On success, `commitPlacement` records the player stamp and any single-mouth hole fills (`fill: true`, terrain templates 10 or 11), `replaceFromMap` grows the live grid, and a keeper `NavMeshBuilder` is built on that grid. If the keeper build fails, the grid layout snapshot is restored and the stamp log is truncated back. `installWalkMesh` then rebuilds the corridor, swaps the crowd, and refreshes the distance fields. Only after that does `layoutGeneration` increment, `gridLayoutEnabled` turn back on, and `completeProgressivePlacement` close the hold: it stashes `progressivePlacementUndo` (`{ stampCount, offer }`) while `progressiveResumeMode` stays armed and the run stays paused, for both `"countdown"` and `"expire-advance"`. The countdown or `startNextWave` is applied by `applyPendingProgressiveResume` from `togglePause` on the first unpause, which also drops the stash, so no countdown is shown while the run sits in the undo window. `action:undoProgressivePlacement` (engine `undoProgressivePlacement`) is true only while that stash exists: it truncates the stamp log to `stampCount`, replays the board (`replayProgressiveBoard` → `boardToGeneratedMap` → `replaceFromMap` + keeper `NavMeshBuilder`, then the same shift/reindex/mesh tail as a place), and re-opens the hold with the stashed offer via `openPlacementHold`, leaving the run paused and the resume mode armed; `layoutGeneration` increments, but the main-thread RNG is not rewound, so an undo restores the board exactly without replaying offer/reroll luck. The stash is cleared by the unpause, `releasePlacementHold`, `openPlacementHold`, a wave skip, and map load/reset. While it is live, `SnapshotSerializer` sets `meta.progressiveUndoAvailable` (mirrored to `gameStore.progressiveUndoAvailable` by `SnapshotStore`) and `ProgressivePlacement.vue` swaps its offer cards for an "Undo placement" button that dispatches the command; the cards come back after the undo reopens the hold.

Spawns keep ids across a placement. `EnemyManager.reindexSpawns` and `WaveManager.resizeSpawnStatesById` follow those ids so pending queues and spawn visuals stay with the same mouth.

The commander turns the `gridLayout` / `heights` feed off after it caches a rectangle. A placement clears `gridLayoutCache` and `gridHeightsCache` and re-enables the feed. `CommanderWorker` sees the new `layoutGeneration`, caches the new rectangle, and turns the feed off again. `meta.worldOriginX/Y` is how observations convert world coordinates after an origin shift.

The SVG fit rectangle is `originTile * 36, size * 36`. On a progressive origin or size change, `SvgGameRoot.vue` tweens that viewBox over 320ms. A new run snaps. Offer cards in `ProgressivePlacement.vue` shade terrain cells by tile height (lightest at 1, darkest at 4) and keep path on its own color, with every fill read from the active theme's region tiles (`terrain1`–`terrain4` and `path`, variant 0's field fill via `fieldFillOf`) and a neutral ramp as the fallback when no region visual resolves. The on-map preview uses that same pattern, in the current rotation, at every legal site. The keyboard site is drawn stronger and stroked. Rotation and `progressiveSelectedSite` live on the main thread. When a hold or a new offer arrives, `syncProgressiveCursor` snaps to a quarter-turn that has a site and selects one, so the pattern is visible before any key.

### Boss Abilities & Run Bonuses

**Boss abilities** (`src/sim/bossAbilities.ts`). Each boss rolls one ability from a pool of five (`spawnMinions`, `healAura` "Mend", `speedAura` "Haste", `shieldPulse` "Shield", `towerShot` "Bombard") — or none. The draw is `rollBossAbilities(mapSeed, waveNumber, count, vanillaFirst)`: a seeded stream separate from `WaveManager`'s wave-composition stream, without replacement inside a wave, and with `vanillaFirst` forcing the first boss of a run (`bossesSpawned === 0`) to none without consuming a pool entry. Stamping happens the moment a wave's entries are generated: `WaveManager.startNextWave` calls the engine's `bossAbilityStamper` callback, so every caller of `startNextWave` (countdown expiry, timer expiry, debug tools) is covered, and the between-wave preview (`refreshBossPreview`, same seed and inputs) always matches what actually spawns. `configureBossAbility` writes the runtime fields when the boss body is created (`onEnemySpawned`), so a boss that dies in the pending queue never consumes its ability.

Ability ticks run in `BossAbilityRuntime.tick` (engine-owned services; no per-tick context literal): trickle spawners emit one bounty-less child per pulse — the first 3s after the spawner emerges (`MINION_FIRST_DELAY_SECONDS`) and every 3s after (`MINION_INTERVAL_SECONDS`) — up to `MINION_CAP` (10) live children for a boss, or the type's own `spawnCap` from the pack for a non-boss spawner; `trickleSpawnCount` returns the pulse count and the engine drops it (never queues it) when the spawner is at its child cap or the run is at `gameplayEnemyCap` (the exported cap in `EnemyManager.ts`). A boss is a spawner only when its stamped ability is `spawnMinions`; a `broodwing` is one by its own meta (`spawnIntervalSeconds` / `spawnCap` / `spawnType`), so the same pulse path and the same `minionTimer` field serve both, and a stunned host holds its pulses like any other ability. Mend heals self and allies within 2.5 tiles at 2%/s reusing the healer animation, with two Mend bosses suppressed to the nearest eligible source — `GameEngine.update` rebuilds that source list once per tick into a reused buffer (`collectMendSourcesInto`) and the per-boss `mendSuppresses` closure reads it only within the same tick; Haste sets the boss to 1.2× and allies within 3 tiles to 1.5× (reset + reapplied each tick, so it holds only while in range); Shield refreshes up to 25% max HP within 2.5 tiles every 15s; Bombard telegraphs 1.5s and then hits the nearest tower within 6 tiles for 30% of the boss attack via `Tower.takeAbilityDamage`, which bypasses terrain towers' `enemyAttackImmune` (contact attacks stay immune).

**Stun is a full action freeze for a boss's abilities.** The per-boss tick in `tickBossAbilities` skips a boss while `stunTimer > 0`, so trickle pulses, shield pulses, and Bombard (both arming and an in-flight telegraph, whose countdown holds its remaining time) all wait out the stun; `resetHaste` / `applyHasteAuras` drop a stunned Haste boss's aura entirely, its own 1.2× included. The Mend heal tick in `Enemy.updateStatusTimers` is gated on `stunTimer <= 0` the same way (a stunned regular healer stops healing too, matching the movement and attack stun gates), and `mendSuppressed` — the snapshot flag that hides the heal ring — is true for a stunned Mend boss for the same reason.

**Stun and slow are budgeted per enemy, on every wave.** `Enemy.applyStun` credits a trailing `getGameContent().enemies.stunWindowSeconds` (1s) window up to `stunCapPerSecond` (0.7s) and discards the excess, so a chain of stun sources can hold an enemy at most 70% of the time no matter how many land; the window reopens on the first application after it elapses. `enemies.bossStunReduction` (0.3) applies before the cap, so a boss's ceiling is 0.21s of credited stun per window. `Enemy.recalcSlow` clamps the product of the slow stack to `getGameContent().enemies.minSlowFactor` (0.34), capping total slow at 66%. Both are global: they apply from the first wave, not from `enemies.lateWaveStartWave`.

**Run bonuses** (`src/sim/runBonuses.ts`). Bosses drop a supply package on death; terrain caches are destructible by tower fire (only while no enemy is in range) or openable for gold. Both are claimed the same way — click the site, which pauses, picks 1 of 3, and resumes to the pre-open state — so a cache that tower fire breaks open never takes the run's pause on its own. The pool is 10 base cards — 7 persistent mults (Sharpened, Quick Hands, Fortify, Far Sight, Bounty, Heavy Frost, Armor) that stack multiplicatively per run, plus Small Purse, Large Purse, Field Repair — and 4 typed variants (one tower type, excluded Sturdy Wall) drawn into at most one offer slot. Three separate seeded streams keyed `mapSeed + packageId` keep draws stable across dismiss/reopen: the offer (`bonusOfferSeed`), the specialist type (`specialistSeed`, weighted by live tower counts), and the Heavy Frost curation pass (`curationSeed`, swaps the card out once on first open when no tower can apply a slow). Purses and the cache fee scale together (`smallPurseGold(wave)`), so an intact cache costs exactly one Small Purse and the no-reward pressure holds late into a run.

The four typed cards pay the module-local `typedPersistentFactor` (1.2) instead of the 1.1 the base cards use, which is what makes one tower type worth more than all of them at once; the card copy carries the themed tower name from `BonusContext.themeTowerName` (`mapThemeStore.getTowerVisual(typeId)?.name`, shipped as a plain string so `src/sim` never imports a store), e.g. `Sharpened · Sub Tractor (Basic)` over `Sub Tractor (Basic) tower damage`.

Caches are gated: clicking an intact cache opens the picker locked — no gold check on the click, so a short purse still reaches the button — showing only `Unlock for N gold` and `Leave it`. `GameEngine.unlockCache` charges `cacheOpenGold(wave)` once and sets `cache.unlocked`; `pickBonus` refuses while locked, and `cacheOpenCost` reports 0 once the site is unlocked or broken, so a dismiss after paying never recharges. Breaking the cache with tower fire sets `unlocked` at hp 0, so its claim is free too, which is what keeps the damage path and the paid path on the same flag.

**Every picker open is a click, and a broken cache waits like a boss package.** `GameEngine.damageCache` sets hp 0 and `unlocked` and posts the notification, then stops: it does not pause the run and does not call `openBonusPicker`. A broken cache keeps its tile, offer, and reservation (towers stop targeting it), and `MapSiteManager.nearestPackage` already returns every cache regardless of hp, so the click that claims it is the ordinary site click — which pauses, because `openBonusPicker` reads `wasPlaying` from the run state. That is also why the worker needs no latch for the picker in `decideSnapshotPost`: `input:click` returns `true` from `applyCommand`, so the open tick is a `stateMutatedThisTick` forced post. What the pulse is for is `MapSiteLayer.cacheGlyph`: a broken cache draws the same `site-pulse` halo a boss package does, which is the whole announcement. Several caches broken in the same wave simply pulse side by side until the player is ready for them. Offer and specialist type still resolve from the site at open time, which keeps a dismiss + reopen on the same roll.

**The picker's keyboard cursor is main-thread state, and so is the option list it walks.** `src/composables/bonusPicker.ts` holds one list — three cards plus Leave it, or Unlock plus Leave it while a cache is still sealed — plus the Tab wrap and the command each option dispatches, so `Input.ts` and `BonusPicker.vue` cannot disagree about what Tab lands on or what Enter does. The cursor is `gameStore.bonusPickerSelectedOption`, an index into that list, and `SnapshotStore` resets it to 0 inside the `pickerSignature` diff block: a different picker (or no picker) is a fresh list, exactly as a new placement hold resets the block cursor. The worker never sees it. Tab while the picker is up therefore no longer reaches `action:cycleSpeed`, and Enter takes the highlighted option (Leave it closes the picker as a click does) instead of pressing the build tile.

### Floating Panel Drag and Detail-Panel Positions

Every floating in-game panel (tower, base, minimap, debug, shop, enemy chat) is
dragged by its header, and each one needed the same gesture. `usePanelDrag`
(`src/composables/usePanelDrag.ts`) is the single implementation: it records the
position at `mousedown`/`touchstart`, applies the pointer delta to a `read`/`write`
pair (so the panel tracks from wherever it already sits), and owns the gesture
listeners. Both paths end on the same set of events — `mouseup`, `touchend`, window
`blur`, document `touchcancel` — because a focus loss or an interrupted touch
otherwise leaves the panel still tracking the pointer once the user comes back.
Touch rides the same `applyMove` path as the mouse, and all six headers bind both.

Cleanup also runs in the composable's `onUnmounted`, so a component torn down
mid-drag drops its listeners. That is not the same as a panel disappearing: these
components keep their root element behind a `v-if` while the component itself stays
mounted, so hiding a panel mid-drag does **not** fire `onUnmounted` and the gesture
listeners survive it. The `v-if` case is why the gesture-ending events above are the
real guarantee.

`clampToViewport` bounds the panel to `window.innerWidth/innerHeight` minus its own
`offsetWidth/offsetHeight`. Without it a drag can push a panel fully off screen with
no way to drag it back, which is why `GameShop` had that logic inline for its resize
handler alone. The clamp needs the panel element for its size, so `panelRef` is a
required option. A viewport shrink can strand a clamped panel off screen just as
effectively as a drag, so the composable also re-clamps on `resize`; `GameShop`
passes `clampOnResize: false` because its own resize handler repins the bar to
whichever edge it was nearest, and that has to be the only writer for its position.

`TowerPanel` and `BasePanel` are two different panels, so they hold two different
positions: `gameStore.towerPanelPos` and `gameStore.basePanelPos`. They never render
at the same time (`resolveSelectedTower` finds no tower whose id is `"base"`, so the
tower selection is null and `TowerPanel` self-gates), which had masked the coupling
when both wrote one slot. Neither position survives `initMap`, so the arrangement is
per run.

### Worker-TimeScale Is Snapshot-Only

`gameStore.timeScale` is a mirror of `snapshot.meta.timeScale`, written only by
`SnapshotStore.apply`. The UI therefore expresses a speed change by dispatching
`action:cycleSpeed` and lets the mirror update the label. It used to also call
`gameStore.cycleSpeed()` locally as an optimistic prediction; that made the store a
second writer for a worker-authoritative field, and a mirror landing between two
rapid presses could revert the base the second press computed from. `DebugPanel`'s
time-scale debug command already dispatched only. The accepted values are the
module-local `timeScales` array in `src/sim/GameRunState.ts`, and the module exports the two
operations over it rather than the list: `nextTimeScale(current, direction)` (which
`cycleTimeScale` and `DebugPanel`'s debug command call, replacing the hand-rolled cycle the
panel used to carry) and `isValidTimeScale(value)` (which `validateCommand` uses to whitelist
the debug `setTimeScale` command, replacing its own copy of the list).

**The sim writes it too, on boss emergence.** `GameEngine.onEnemySpawned` — the single
hook `EnemyManager.spawn` calls for every enemy, immediate or released from the pending
queue — lowers `runState.timeScale` to the module-local `bossSpeedLimit` (2) in
`GameEngine.ts` whenever a `type === "boss"` enemy enters the world above it, because a boss
is unreadable faster. It is one of the `timeScales` values, so `isValidTimeScale` and
`cycleTimeScale` still recognize it and no restore path is needed: the player re-raises the speed with the
HUD button or Tab. The clamp is per boss, so a multi-boss wave (30/60/90) re-checks and is a
no-op once already at the limit. It reads `runState` directly, not the store — the mirror
lands on the HUD label within one snapshot. No progressive-placement-hold guard is needed
because a hold pauses the sim, so no boss can spawn during one.

### Wave Top Tower Medals

After each wave the three highest-damage sources earn a medal glyph above themselves for
the whole of the following between-waves countdown.

- **Ranking** happens in `GameEngine.stampWaveTopTowers`, called from the two wave-end
  seams — `onWaveCleared` and `onWaveExpired` — not from `onWaveStart`. The wave's
  `waveDamage` is still live at that point; `onWaveStart` zeroes it once the next wave is
  under way. Ranking key is `waveDamage`, tie-broken by `totalDamageDealt`, and the base
  defense competes as the `"base"` tower id (`baseSelectionId`). `slice(0, 3)` is the only
  cap; a 4th rank would fall back to its numeric string in the renderer.
- **Stamping at wave end rather than wave start** is what puts the medals *at the start* of
  the countdown. `onWaveStart` fires in the same tick `WaveManager` clears `countdownActive`
  and `GameEngine.update` nulls `runState.waveCountdown`, so a wave-start stamp could only
  ever appear after the countdown overlay was already gone. The countdown is
  `getGameContent().economy.betweenWavesTimer` sim seconds and `UiOverlayManager` reads the
  same pack value as its display window, so the two cannot drift.
- **Timer expiry and the progressive `"expire-advance"` hold skip the countdown** and go
  straight to `startNextWave`. They stamp from `onWaveExpired`, so the medals still appear
  for one window from the moment the wave ended. The victory-wave clear stamps nothing:
  the engine calls `endGame(true)` in that same tick and no countdown ever opens.
- **Transport** is `SnapshotMeta.waveTopTowers` (`WaveTopTowerSnapshot[] | null`, each entry
  carrying its own `simSeconds`), shipped on every snapshot — the array only changes content
  at a wave end, so it needs no generation gate. It is **not** mirrored into `gameStore`;
  `SvgGameRoot` reads it off the raw snapshot, because resolving the tower positions it needs
  would otherwise mean mirroring the whole tower array and the camera frame into the store.
- **Rendering** is `UiOverlayManager.syncWaveTopTowers` → three pooled `<text>` elements.
  A `"base"` entry draws at the base tile center. A tower sold mid-window drops its medal
  (the id lookup misses). There is no dirty-check cache on this pool, so it rewrites
  `textContent` and `transform` every rendered frame — three elements, not worth caching.

### End Screen Play Next

`EndScreen.vue` is one component behind both `/game-over` and `/victory`, so the conditional
**"Play Next: <Region> Map <level>"** button sits on either. It is rendered between "Play
Again" and "Select Map" and only when `gameStore.mapIndex` is a campaign index short of the
catalog's last entry (`getGameContent().maps.levels.length`, so 0..34) whose successor is
unlocked (`persistStore.getThemeProgress(lastSelectedThemeId).highestUnlockedMap
>= mapIndex + 1`) — the same `locked: i > progress.highestUnlockedMap` rule `MapSelect` uses and
the same `mapIndex + 1 < levels.length` ceiling `maybeUnlockNextMap` enforces. Custom runs
(`customRandomMapIndex` -1, `customProgressiveMapIndex` -2) and the progressive catalog
range (36-47) have no campaign successor, so the button is absent there.

The label comes from `getMapDisplayName(getMap(index, resolvedMaps), theme)`, which yields
`` `${region.name} Map ${level}` `` from the active theme and falls back to the generator's own
`Region N Map M` name when no theme is loaded. `playNext` reads `nextMapIndex` **before**
`resetToMenu` clears `mapIndex`/`map`, then mirrors `MapSelect.startMap`: clear the target
map's saved active wave, `ensureActiveTheme()`, `initMap(index, resolveGeneratedMap(...), null)`
— `initMap` rather than the direct `gameStore.mapIndex = …` assignment `replay()` uses, so the
new run gets its full reset — and push `/game`.

This works because nothing resets the store on the way off `/game`: `GameScreen.onUnmounted`
only removes its popstate listener and the router guard disposes the worker without touching
`gameStore`, so the finished run's `mapIndex`/`map` are still there at first render.

### Router Navigation Guards

`router.beforeEach` disposes the game engine and saves progress when leaving `/game`. Auto-redirects to `/game-over` or `/victory` when the game state transitions.

### Damage Model: Shields, Armor, Execute

`Enemy.takeDamage(amount, modifiers)` takes `DamageModifiers` (`src/sim/enemies/damage.ts`):

1. **Shield.** It absorbs first unless `shieldPiercing`. `shieldBreaker` multiplies damage *to the shield*, and
   the remainder passes through at face value.
2. **Armor.** Flat armor comes off every hit, scaled by `enemies.levelArmorMult`. It is floored at
   `armorMinDamageFraction` of the hit, and `armorPierce` (0–1) ignores that fraction of it.
3. **Resist and marks.** Percentage `resist` (boss only) and mark-target multipliers apply last.

A projectile carries the three fields itself and is passed as the modifiers, so the hot path allocates nothing.
Shatterpoint writes a reused scratch record. There are three shared constants:

| Constant | Used by | Effect |
|---|---|---|
| `plainHit` | Default for most hits | Takes shield, then armor |
| `armorIgnoringHit` | Electric fence, thorn reflect, Last Stand | Small frequent packets that flat armor would erase; still hits the shield |
| `trueDamage` | Burn, executes | Past shield and armor; still resisted |

Two more rules:

- **Execute.** Marksman (variant tiers) and True Shot (an addon that adds to the threshold) execute a non-boss left
  at or below `executeThreshold` of max HP after the hit. This replaced the flat instant-kill rolls, which ignored
  every HP curve.
- **Leaks.** Enemy damage to the *base* is `attackDamage × difficulty` (`baseAttackDamage`). It does not scale
  with level, wave, or region, so base health counts leaks. Damage to towers keeps the full scaling.

### Economy, Curve, and Regions

The numbers and the reasons for them live in `plans/BalanceNotes.md`. The mechanisms:

- **Wave clear gold.** `economy.waveClearGold` is paid on a full clear, not on expiry.
- **Build surcharge.** Each owned non-wall tower adds `buildCostEscalation.goldPerTower` to the next build.
  - The price comes from one shared function, `towerEconomy.buildCost(type, sellActive, surcharge)`.
  - `meta.buildSurcharge` ships it to `gameStore.buildSurcharge`, so the shop and preview quote what the
    worker charges.
- **Late HP.** `lateHpMult = 1 + lateWaveHpGrowth × max(0, wave − lateWaveStartWave)`.
- **Region ramp.** A later region's HP factor ramps in over `regionRampWaves`.
- **Region bounty.** Bounty grows by `effectiveRegion ^ regionBountyExponent`.
- **Composition.** Wave composition draws from a per-wave stream, `waveCompositionSeed(mapSeed, wave)`, so a
  wave's contents never depend on what was generated before it. Spawn-mouth picks use a second stream.

### Next-Wave Preview and Calling Early

**Preview.**

- `WaveManager.upcomingWave()` generates the next wave once and keeps it until it starts; `startNextWave`
  consumes it.
- `GameEngine.refreshNextWavePreview` builds `{ wave, composition, bossAbilities }` when the next wave number
  changes, and ships it as `meta.nextWavePreview`.
- `NextWaveStrip.vue` shows counts and trait glyphs derived from the enemy pack: ⛨ armored, ◈ shielded,
  ✈ flying, ✚ heals, ⁂ spawns, » fast.

**Calling early.**

- `earlyCallGold()` is null during holds, the picker, the victory wave, or while the wave is still emitting.
  Between waves it is 0 (a countdown skip).
- Otherwise it pays `waveClearGold × earlyCallClearGoldMult × fraction of the wave timer left`.
- `action:callNextWave` (key `g` or the HUD button) pays that and runs `WaveManager.advanceWithoutClear`, the same
  path as timer expiry.

### Last Stand

`action:lastStand` (key `q`, or the HUD ⚡ button) runs `GameEngine.triggerLastStand`:

- every enemy within the base's reach takes a level-scaled share of its max HP (`armorIgnoringHit`);
- bosses take `bossFactor` of that share;
- every hit enemy is stunned and knocked back.

Tuning is in `towers.json` under `baseDefense.lastStand`. The snapshot carries `lastStandCooldown` and
`lastStandFiredAt`; the store mirrors whole seconds, and the WebGL layer draws the ring when `lastStandFiredAt`
changes.

### Keystone Run Cards

There are five keystones: `shatterpoint`, `staticChill`, `spotters`, `ramparts`, `bountyHunter`. They live in
`runBonuses.ts` and are stored as `RunBonuses.keystones` flags.

- **Where they appear.** They are not in the ordinary pool. `offerWithKeystone` (seeded by map seed and package
  id) replaces the last card of a boss drop on its first open, from `keystoneFirstWave` onward, at
  `keystoneOfferChance`.
- **How effects read the flags.**
  - `refreshAllTowerBonuses` hands the live record to `ProjectileManager.setKeystones`, which covers
    Shatterpoint, Static Chill, and Spotters.
  - It also sets `Tower.keystoneRamparts`, which is part of the stats cache key.
  - `onEnemyKill` reads `bountyHunter`.

### Run Checkpoints (Save and Resume)

**Capture.**

- `GameEngine.onWaveCleared` calls `host.saveCheckpoint(captureCheckpoint())`.
- The checkpoint is a `RunCheckpoint` (`src/sim/runCheckpoint.ts`): towers with their paid level costs, base
  level costs, gold, health, run bonuses, sites (with `nextSiteId`), and milestone and boss counters.
- `endGame` sends `null`.
- The worker posts `{ type: "checkpoint" }`, and the main thread keeps one checkpoint in `localStorage`
  (`ghigs_checkpoint_1`, via `runCheckpointStorage.ts`).
- Progressive boards return null for now: their layout replays from a stamp log and offer stream the checkpoint
  does not carry.

**Resume.**

- Continue on the main menu runs `resumeCheckpointRun`. It sets the world and difficulty, generates the map, and
  parks the checkpoint in `gameStore.pendingCheckpoint`.
- `SvgGameRoot` adds it to the worker `init` message, and the worker calls `restoreCheckpoint` after loading the
  map.
- Purchases replay at their paid price. A level the current unlocks no longer allow comes back as gold.

### Headless Balance Harness

`tests/balance/harness.ts` runs a real `GameEngine` through `applyCommand` at the 8× step and records metrics per
wave: gold earned and spent by category, enemy HP spawned, paper DPS for towers and base, base damage taken.

The bots are in `tests/balance/greedyBot.ts`:

- **`greedy`** buys the best expected damage per gold, armor-aware against the coming boss, weighted by corridor
  coverage, with a base-level floor.
- **`greedyNoBase`** is the same without base purchases.
- **`only-<type>`** builds a single tower type.

The fixed-priority strategies are in `strategyBot.ts`.

- **`npm run balance`** runs one matrix chosen with `BALANCE_BOTS`, `BALANCE_MAPS`, `BALANCE_PROFILES`
  (`fresh` | `mid` | `full` unlocks), `BALANCE_MAX_WAVE`, and `BALANCE_DIFFICULTY_TICK`.
- **`npm run balance:sweep "<profiles>" "<maps>"`** runs one process per shard in parallel.
- **Output.** Results go to `tmp/balance/`.
- **Determinism.** `tests/unit/sim/balance-determinism.test.ts`, in the default suite, replays one run twice
  and requires identical metrics.

### Sim Boundary

`scripts/check-sim-boundary.sh` rejects value imports into `src/sim` from `@/stores`, `@/components`,
`@/router`, `@/sound`, and `@/render`. Type-only imports are erased at build and stay allowed. Constants the worker
needs (`GRID_TILE_SIZE`, `DEFAULT_THEME_ID`) live in `src/content`, which keeps the theme loader, and every theme
JSON chunk, out of the worker bundle.

## Source & Configuration Files

### Configuration

| File | Description |
|---|---|
| `index.html` | Entry HTML with `<div id="app">` mount point |
| `package.json` | Dependencies: Vue 3, Pinia, Vue Router, Vite, Zod |
| `vite.config.ts` | Vite config: Vue plugin, `@/` alias for `src/`, dev server on port 3000 |
| `vitest.config.ts` | Vitest config: Vue plugin, `@/` alias, jsdom environment, test glob `tests/**/*.test.ts` |
| `tsconfig.json` | TypeScript config: `strict: true`, `allowJs: false`, `noEmit: true`, `moduleResolution: bundler` |
| `src/render/themes/MapThemeHowTo.md` | Guide for creating new map themes (sprite format, registration, scope) |

### Entry & Routing

| File | Description |
|---|---|
| `src/main.ts` | App bootstrap: createPinia, load persisted state, mount router |
| `src/App.vue` | Root component with `<router-view>` and global `<ConfirmDialog>` |
| `src/router/index.ts` | Route definitions and navigation guards |

### State Management

| File | Description |
|---|---|
| `src/stores/game.ts` | Volatile game state: base health, gold, wave, selection, time scale (mirror only), camera, `towerPanelPos` / `basePanelPos` / `minimapPanelPos` / `gameShopPos`, hover state, `bonusPickerLocked` (cache site at hp > 0 and not unlocked, gating the picker and the digit shortcuts), `bonusPickerSelectedOption` (index into the picker's option list, reset by `SnapshotStore` when a different picker is mirrored in), `buildingEffects` (the whole-board product every powered building pays, mirrored from `meta.activeBuildingEffects` behind a signature diff), frame id, run gem/boss counters, milestone breakdown, end-screen data, random-map params, worker reference |
| `src/stores/persist.ts` | Persistent state: gems, unlocks, difficulty, map progress, random-map and progressive-map preferences, last-selected theme and map, sound on/off preference, localStorage I/O |
| `src/stores/ui.ts` | UI state: confirm dialog, notifications, main menu / skill tree / stats / help / minimap overlay flags, debug panel visibility, enemy commander selection, random-map panel, the `overlayPausedSim` flag plus the `beginOverlayPause` / `endOverlayPause` / `anyPauseOverlayOpen` trio that make the pause a single owner's problem |
| `src/stores/mapTheme.ts` | Map theme state: activeTheme, defaultTheme (preloaded at app init), availableThemes, preload/load actions, `loadedThemes` + `menuBackgrounds` caches (`ensureThemeLoaded`, `ensureMenuBackgroundLoaded` — the latter reads the theme's `*-menu.json` sidecar so a menu card preview never loads the full theme), `resolvedMaps`, `regionNames`, `ensureActiveTheme` |

### Map Theme

| File | Description |
|---|---|
| `src/render/themes/index.ts` | Theme registry: `MAP_THEME_MANIFEST` (id/label/file entries), lazy loaders, `MapThemeData`/`TowerVisualMeta`/`EnemyVisualMeta`/`RegionVisualMeta` types, `RegionMapLayout`/`RegionMapNode`/`RegionMapConnection` region map types, `SiteArtMeta` (its `buildings` record carries one entry per `BuildingKind`: armory, magazine, beacon, foundry, clocktower, aviary) |
| `src/render/themes/normalize.ts` | `normalizeThemeImages(theme)`: walks theme object, fetches external SVG path/URL refs, replaces with inlined SVG text (including the top-level `menuBackground` and the `sites` block, whose per-kind and per-cache-state images are resolved the same way) |
| `src/render/themes/data/default-map-theme.json` | Default theme data: tower/enemy SVG sprites, tile images (path + 4 terrain heights per region), base 3×3 SVG per region, region map image + level layout per region, map site art (6 building kinds, 3 cache states, boss package), optional `menuBackground` SVG |
| `src/render/themes/data/the-aftermath.json` | Alternate "Aftermath" theme data, same shape as the default pack including the six building kinds in `sites.buildings` and a `maps` catalog override (the first theme to ship one); its art is generated by `scripts/gen_aftermath_theme.py`, which refuses to write unless the building key set equals its own Python list of the six kinds (which has to agree with the module-local `buildingKinds` in `src/sim/mapSites.ts`) |
| `src/render/themes/data/chrithmath.json` | Alternate "Chrithmath" theme data, same shape as the default pack; its art is generated by `scripts/gen_chrithmath_theme.py`, and it is the second theme to ship a `maps` catalog override (36 level seeds + 12 progressive variant seeds) that `resolveThemeMaps` merges over the default catalog |
| `src/render/themes/data/*-menu.json` | Main-menu sidecars (`default-menu.json`, `the-aftermath-menu.json`, `chrithmath-menu.json`): each carries only its theme's `menuBackground`, so a world card preview never loads the full theme; `scripts/gen_theme_images.py` writes them, `gen_chrithmath_theme.py` writes its own alongside the theme, and both read each sidecar back to confirm it round-trips |

### Vue Components

| File | Description |
|---|---|
| `src/components/GameScreen.vue` | Game layout container: SvgGameRoot, HUD, shop, tower + base panels, wave countdown, debug panel, wave graph, and the parent-gated overlays. Owns the popstate leave-guard and the terminal-state redirect; does not own worker disposal |
| `src/components/SvgGameRoot.vue` | Single SVG root: RAF loop, GameEngine lifecycle (receives active theme), imperative DOM rendering, CTM-based input, SpawnManager initialization |
| `src/components/GameHud.vue` | Top bar: base health, integer gold (floored, since Bounty pays fractional), gems, wave counter, speed/sound/pause/minimap/stats/help/menu controls (every button carries an `aria-label`; the state-stable toggles — sound, minimap — report `aria-pressed`, while the pause button does not, because its label already flips Pause/Resume and the two together announce "Resume, pressed". Sound toggles `persistStore.soundEnabled`, mirrored onto the live SoundManager by SvgGameRoot). The `Effects xN` chip is a real `<button aria-expanded>` whose popup opens on click, hover, or focus-within (anchored to the chip's right edge so long themed names cannot overflow, and itself focusable so the `overflow-x` list is reachable). Its list is `runBonusSummaryParts(gameStore.runBonuses)` followed by `buildingEffectSummaryParts(gameStore.buildingEffects)`, so the powered buildings' whole-board half (`Buildings N active`, `Bldg dmg` / `Bldg rate` / `Bldg range` / `Bldg air`) is listed beside the run cards. Notifications are one `setTimeout` per notification against the store's absolute `expires`, not a poll interval — the toast's visibility is read straight off `uiStore.notification`, so there is no second flag to keep in step. The bar owns its own layout and publishes its measured height as `--hud-height` on `<html>` (mount + `ResizeObserver`) for the play area, the toast, and `EnemyChat` to clear. Uses `getMapDisplayName` for the map label |
| `src/components/GameShop.vue` | Bottom bar: tower build selection with cost (from constants) and themed name/color/icon (from active theme). Cards are real `<button>`s with `:disabled` and `aria-pressed`. Header drag + touch drag come from `usePanelDrag`; the resize edge-pinning handler is local |
| `src/components/TowerPanel.vue` | Floating detail panel: tower stats, targeting mode, upgrade/sell, specialization, fixed-aim pad; themed name/color/icon from active theme. Position is `gameStore.towerPanelPos`; shared panel chrome lives in `detailPanel.css` |
| `src/components/BasePanel.vue` | Floating detail panel for the base: health, the short/long sentry gun stat blocks, targeting, upgrade/downgrade. Position is `gameStore.basePanelPos`, deliberately separate from `towerPanelPos` so dragging one panel cannot move the other; shared chrome lives in `detailPanel.css` |
| `src/components/WaveCountdown.vue` | Inter-wave countdown overlay shown before each wave spawns; the label carries the next wave's rolled boss abilities. The wave-top medals are stamped when the wave ends, so they are already on screen for this overlay's whole run and expire as it leaves |
| `src/components/BonusPicker.vue` | Three-card reward picker for a supply drop or a map cache: card copy with current → next mults, themed specialist tower name (`Sharpened · Rifle Tower (Basic)`), wave-scaled cache fee or Free for a broken cache, dismiss leaves the package claimable. An intact cache opens locked — only `Unlock for N gold` and `Leave it`, dispatching `action:unlockCache` — and shows the cards once unlocked. The `selected` class marks the option `gameStore.bonusPickerSelectedOption` points at (the first card on open), the buttons carry the `@mousedown.prevent` / `@keydown.enter.prevent` / `@keydown.space.prevent` guards so a focused button cannot double-fire against `Input.ts`, and a dim line under them names the keys |
| `src/components/WaveGraph.vue` | Per-wave graph overlay: damage dealt, gold earned, gems earned, max enemy HP across all waves. The graph's own styling is module-local here (`waveGraphHeight`, `dotSize`, `dotOpacity`, `dotOpacityWaveStart`, and the `metricColors` series table), so none of it is exported; the one thing it does import is `waveGraphDotCapacity` from `SimulationSnapshot.ts`, which is what keeps its visible dot window equal to the worker's retained window and the main thread's accumulation cap |
| `src/components/PauseMenu.vue` | Pause menu overlay: resume, skill tree, difficulty adjustment, quit to main menu |
| `src/components/HelpDialog.vue` | Help overlay: three tabs in a WAI-ARIA `tablist` (roving `tabindex`; ArrowLeft/ArrowRight/Home/End move and select, and `selectTab` moves DOM focus onto the newly selected tab on the next tick — with a roving tabindex the selected tab is the strip's only tab stop, so focus has to follow the selection). `aria-controls` is bound only on the selected tab, because the inactive panels are not rendered. The shortcut table quotes the active world's re-roll price via `themeProgressiveRerollGoldPerWave`, not the content-pack default |
| `src/components/MainMenu.vue` | Main menu: large theme buttons (faded `menuBackground` preview per theme, persisted selection), meta action bar below the title (Upgrades /skill-tree, Commanders /commanders, Run History /history), New Game section (Select Map /map-select, Progressive Run and Generate Map buttons opening the shared `ProgressiveMapDialog` / `GeneratedMapDialog`), difficulty slider, footer with the CC0 1.0 Universal license notice and a link to the GitHub repo |
| `src/components/GeneratedMapDialog.vue` | Generated-map custom-run dialog (`show` prop + `close` emit, teleported to body, closes on Escape while shown): region/level/style/width/height/seed form bound to `persistStore` random-map preferences (blank seed = auto-roll), validation via `alert()`, then `themeStore.ensureActiveTheme()`, `generateRandomMap` with `themeStore.resolvedMaps`, `gameStore.initMap(customRandomMapIndex, …)` + `randomMapParams`, push `/game` |
| `src/components/ProgressiveMapDialog.vue` | Progressive-map custom-run dialog (same API): region/level/base-entries/seed form bound to `persistStore` progressive-map preferences (blank seed = auto-roll), validation via `alert()`, then `generateProgressiveMap(config)`, `gameStore.initMap(customProgressiveMapIndex, …)`, push `/game` (no theme resolve — the board is built from config only and the worker recovers it via `progressiveConfigFromMap`) |
| `src/components/MapSelect.vue` | Map selection screen: header row with the 3 region tabs on the left and theme drop-down / "Generate" / "Progressive" / Back controls on the right (narrow screens stack to two centered rows with the controls above the tabs); each tab shows a `RegionMap` with 12 level + 4 progressive markers (unlock status, best waves, gem multipliers in tooltips); click selects a marker (details panel with Play button plus an on-map play button under the marker), double-click plays, locked markers never start; the selected map index persists (region tab derived from it; switching tabs pre-selects that region's first map level, so the details panel always shows a map) and restores on load, falling back to the default region's first level when nothing was saved; awaits theme resolution before navigation; "Generate" / "Progressive" buttons open the shared `GeneratedMapDialog` / `ProgressiveMapDialog` components (one at a time, parent-owned `show` refs), which render their custom-run forms teleported to body |
| `src/components/RegionMap.vue` | Region map SVG renderer: theme `mapImage` background (nested `<svg>` via `v-html`), connection lines resolved from `RegionMapLayout.connections`, per-node markers (`RegionMapNodeView`: label, tooltip, locked/selected/progressive states, `tabindex`/`role`); emits `select(mapIndex)` on click/Enter, `start(mapIndex)` on double-click or the on-map play button under the selected marker (never for locked markers) |
| `src/components/SkillTree.vue` | Skill tree: tower level unlocks, specializations, add-ons, general upgrades; reads default theme (not active theme). **Sell Flexibility** renders both mode buttons ("Full Refund" / "Discounted") at all times: only the mode in effect carries `.active`, clicking it opens the shared refund confirm ("Revoke …" wording), clicking the other switches to it, and the gem-cost suffix is gated on the single purchase (`isSellOptionPurchased`) so it shows on both buttons or neither. `handleSellOptionClick` only picks the branch — refund vs. buy-or-switch is decided by `canRefundGeneral`/`tryUnlockGeneral`, so the component never prices a second mode |
| `src/components/EndScreen.vue` | Victory/game-over screen: gem breakdown, wave count, navigation buttons; reads default theme for region names. Adds a **"Play Next: <Region> Map <level>"** button between "Play Again" and "Select Map" — see the End Screen Play Next section |
| `src/components/ConfirmDialog.vue` | Global modal dialog (teleported to body, driven by uiStore) |
| `src/components/DebugPanel.vue` | Debug overlay: gold/gems/lives injection, wave skip, enemy clear, map unlock |
| `src/components/StatsPanel.vue` | Wave composition, enemy list, and run statistics; reads enemy name/color/shape from active theme |
| `src/components/HistoryScreen.vue` | Run history entries with gem breakdown formatting; reads default theme for region names |
| `src/components/CommandersScreen.vue` | LLM commander management UI: create/edit/delete custom commanders, activate built-in or LLM commanders |
| `src/components/EnemyChat.vue` | Draggable in-game chat panel for interacting with an active LLM enemy commander. Resting position sits below the published `--hud-height` (16px gap) so it never covers the map title or the health/gold/gems readouts, including under a wrapped mobile bar; drag clamps to the viewport |
| `src/components/HelpTowerTab.vue` | Towers help tab: per-tower stat table for a chosen level, with both specialization rows from level 5 |
| `src/components/HelpEnemyTab.vue` | Enemies help tab: per-enemy stat table for a chosen wave, dimming types that cannot spawn yet |
| `src/components/enemyOrder.ts` | `enemyOrder`: the display roster (ground units, then the airborne types, then the boss), written out rather than taken from the pack's key order because the pack interleaves the airborne types with the ground ones. `HelpEnemyTab.vue` and `StatsPanel.vue` both read it as the display order, so the help table and the stats composition cannot disagree |
| `src/components/progressivePreview.ts` | `progressiveCellRects` (5x5 block cells in absolute coordinates, filled from the region's theme tiles) and `progressivePatternMarkup` (the on-map ghost, cells + selection stroke). Both take the region's `RegionVisualMeta`; both the offer cards and the SVG ghost go through the one cell builder |
| `src/components/detailPanel.css` | Panel chrome shared by `TowerPanel` and `BasePanel`, every rule namespaced under `.detail-panel`. Imported once from `App.vue` because Vue cannot scope an `@import`ed stylesheet. Each panel's `<style scoped>` block holds only its own differences, and it has to out-specify these rules deliberately: a shared descendant rule like `.detail-panel .action-btn` is (0,2,0), which **ties** a scoped `.action-btn[data-v-x]` rather than losing to it, so the winner is decided by CSS chunk load order. An override therefore repeats the panel's own identity class — `.tower-panel .sell-btn` compiles to (0,3,0) and wins on specificity alone |

### Game Engine

| File | Description |
|---|---|
| `src/sim/GameEngine.ts` | Simulation core: no rendering. Takes plain `GameRunState` + `PersistState` + `HostBindings` + `ThemeBundle`; runs inside the Web Worker (`src/sim/WorkerEntry.ts`) on a `setTimeout` fixed-timestep loop; produces a `SimulationSnapshot` each tick and applies `Command`s via `applyCommand`; passes visual meta to Tower/Enemy constructors. `onEnemySpawned` (the boss-emergence hook) clamps `timeScale`; `stampWaveTopTowers` runs from the wave-end seams |
| `src/sim/GameRunState.ts` | Per-run plain simulation state interface + pure helpers, and the run-state vocabulary: `GameState` / `GameStateValue`, the `customRandomMapIndex` / `customProgressiveMapIndex` sentinels with `isCustomMapIndex`, and the time scales as a module-local `timeScales` array behind the exported `nextTimeScale(current, direction)` and `isValidTimeScale(value)` (`cycleTimeScale` is a thin caller over `nextTimeScale`) |
| `src/sim/stepBudget.ts` | The fixed timestep: exported `fixedDeltaSeconds`, module-local `maxStepsPerUpdate`, and `computeStepBudget`, which returns the step count, the leftover accumulator, and the discarded `droppedSeconds`. Pure and WorkerEntry-free so node tests can drive it directly |
| `src/content/towerIds.ts` | The tower id vocabulary: `TowerIds`, the `TowerId` type, and `towerTypeLabels` (card/HUD copy that must not depend on the active theme) |
| `src/content/themeMaps.ts` | `resolveThemeMaps(override)`: the default `maps.json` content with a theme's optional `maps` override merged one level deep, re-parsed against the full schema and deep-frozen, with `mapsPerRegion` pinned at 12. Also the two active-world readers beside it — `themeProgressiveRerollGoldPerWave(worldMaps)` and `themeProgressivePlacementInterval(worldMaps, wave)`, each falling back to the pack default, shared by the engine, `ProgressivePlacement`, and the help dialog so the quoted cost cannot disagree with the charge |
| `src/sim/WaveGraphTracker.ts` | Per-wave graph data: damage dealt, gold earned, gems earned, peak enemy HP per wave, plus exported `baseHealthFillColor(healthRatio)` — the one green/yellow/red base-health ramp, which `src/render/svg/UiOverlayManager.ts` also calls |
| `src/content/data/*.json` | Declarative balance/content packs (towers, enemies, economy, maps, skill-tree) validated by Zod at load |
| `src/content/schemas/*` | Zod schemas for game content, raw map themes (`RawMapThemeSchema`, whose `SiteArtSchema` requires exactly the six `BuildingKind` building images plus the three cache states), LLM responses, persist save shape. These schemas are also the only source of the tower/enemy/map types: `TowerBase`, `TowerMeta`, `TowerAddonEffect`, `EnemyMeta`, `MapLevelConfig`, and `MapStyle` are all `z.infer` types. Two `superRefine` checks turn silent misreads into load-time failures: `EconomyContentSchema` requires a `milestoneGems` key for every `milestoneWaves` entry, and `MapsContentSchema` requires `levels.length % mapsPerRegion === 0` (the quotient `mapSites.ts` reads the region count from). Zod 4 forbids `.partial()` on a refined object, so `maps.ts` derives both `MapsContentSchema` and `ThemeMapsOverrideSchema` from a private `MapsContentShapeSchema` |
| `src/composables/Input.ts` | Keyboard input composable: dispatches build/upgrade/sell/speed/pause intents through the command seam, and Page Up/Down, Ctrl+arrow pan, plus arrow-key follow through the camera actions. Speed keys dispatch only — `gameStore.timeScale` is a snapshot mirror, so the UI never writes it. `Space` calls `uiStore.closeAllDialogs()` whenever `anyPauseOverlayOpen` and only toggles the sim when nothing is up, so it cannot resume a run behind a modal that is still showing. Enter in build mode presses the highlighted build tile (`currentBuildTile`: the hover tile, else the map center) by dispatching the same tile-center `input:click` a left click uses, so a cache or drop on that tile opens its picker instead of building. An open picker claims the keys first: Escape/x dismiss, Space is swallowed, digits 1-3 claim a card, Tab cycles the picker's options and Enter takes the highlighted one, so neither reaches the speed cycle or the build tile |
| `src/composables/bonusPicker.ts` | The picker's option list in tab order (three cards + Leave it, or Unlock + Leave it while a cache is sealed), the wrapping Tab step, and the one command each option dispatches — shared by `Input.ts` and `BonusPicker.vue` so the keyboard cursor and the rendered buttons are the same list |
| `src/composables/buildTile.ts` | `currentBuildTile(grid, hoverTile)`: the highlighted build tile — the hover tile while the pointer or the arrow keys have set one, else the map center the build preview snaps to first. The single resolution shared by the Enter and arrow-key paths in `Input.ts` and the build preview + site tooltip in `SvgGameRoot` |
| `src/composables/usePanelDrag.ts` | Header-drag behavior for every floating in-game panel: one implementation of the mouse and touch gesture against a `read`/`write` pair, ownership of the gesture listeners (released on `mouseup`/`touchend`/`blur`/`touchcancel` and on unmount), and an optional viewport clamp that needs the panel element for its size. `panelRef` is required; `clampOnResize: false` opts a caller out of the automatic re-clamp on viewport resize |
| `src/composables/progressivePlacement.ts` | Main-thread placement helpers shared by the keyboard path and the SVG click path: offer selection/rotation, site probing, and the right-click rotate entry point |
| `src/sim/ProjectileManager.ts` | Game-side projectile simulation: travel, hits, splash, chain, burn, knockback. `computeMaxHitCount` is the single pierce-total helper for every tower path; bounce falloff scales damage and burn/slow/stun magnitudes together; `creditDamage` is the public out-of-band credit entry used by burn ticks. `flyingDamageMult` rides the projectile (`ProjectileGame`, `spawn` opts) and is read through `damageAgainstFlying` at every tower-sourced damage site — primary hit, splash, napalm burn dps, and the lightning primary/chain/stormcall/double-discharge hits and burn-circuit dps; cache hits read the plain `damage`. `fireLightning` buffers its bolts and stun marks in a bounded FIFO (`PendingEffectBuffer`, drop-oldest at 256, trimmed as one prefix per insert rather than a `shift()` per entry) and stamps each with the engine clock `GameEngine` pushes in via `setSimSeconds`, plus the stunned enemy's id on a stun mark — the renderer ages and tracks from those |
| `src/sim/ParticleSystem.ts` | Game-side particle simulation: spawn, motion, life/expiry |
| `src/sim/physics/PhysicsWorld.ts` | Rapier2d physics world: static geometry (base/towers/corridor walls), dynamic enemy bodies driven by velocity |
| `src/sim/physics/rapierContext.ts` | Lazy WASM loader for Rapier2d; gates physics initialization until resolved |

### Grid & Maps

| File | Description |
|---|---|
| `src/sim/grid/Grid.ts` | Grid data structure: path tiles, base/spawn locations, build validation |
| `src/sim/grid/Map.ts` | Procedural map generation: 36 maps, 3 regions, 6 layout styles (open, canyon, serpentine, split, bastion, battlefield); `name` computed lazily via `getMapDisplayName(map, theme)`. `carveWidePath` half-extent is `floor(width/2)` (width 1 = one tile); serpentine is a single winding pass honoring `width`; every spawn is inset at least one tile from the map border; `invalidateMapCache()` drops the per-index cache |
| `src/sim/navmesh/*` | Recast navmesh, DetourCrowd, distance field, path metrics |
| `src/sim/physics/ForceFieldSystem.ts` | Continuous radial/directional force fields for future push/pull towers |
| `src/sim/physics/ContactProcessor.ts` | Rapier collision events → siege/base attack + projectile hits |

### Map Sites & Rewards

**Clearances are per board kind.** `siteClearancesFor(mapStyle)` picks one of two profiles, and `reconcileMapSites` resolves it from `ReconcileSitesInput.mapStyle` (`MapSiteSource.style` forwards the live `GeneratedMap.style`, so a progressive run picks the progressive profile on its opening fill and on every stamp). A generated board holds a cache 2 tiles off the corridor and 4 off the base and the spawns, and a building 3 off the base and the spawns. A progressive board drops **every ring that pushes a site away from the corridor, the base, or a spawn to 0**, leaving only a direct-collision check: a block is 5×5 and its terrain hugs the corridor running through it, so the generated profile leaves a progressive opening board with **no legal cache tile at all** (a candidate pool of 0 on all 12 variants). Building clearance and the building neighbor minimum stay at 3 on both, so `neighborBonus(tileX, tileY, buildings, global)` keeps its one-building-per-tower-tile rule: the module-local `buildingClearance` keeps two buildings' 8-neighborhoods disjoint, so the adjacent half it multiplies onto `global` still comes from at most one building. A generated opening (`previousWorldKeys === null` and any style but `"progressive"`) calls `fillSiteQuota` and meets `buildingCountFor` and `cacheCountFor`. A progressive opening does not. `rollOpeningBlocks` walks the blocks already on the grid — the base, then the entry blocks in N, E, S, W order — and rolls each one through `rollStampSites` at lineup index 1, 2, …. A later stamp uses the same roll. Its index is `progressiveStampIndex(entryCount, playerPlacedBlocks)` (`1 + entryCount + playerPlacedBlocks`), so the first player block follows the last entry instead of repeating the base block's `stampRoll`. The roll adds at most one building and one cache when `stampRoll` is under `progressiveSiteChance` (`clamp(placedBlocks / 20, 0.05, 0.85)`; index 0 does not roll, index 1 is 5%, index 17 and later are 85%). The building roll keeps going after the region quota. The cache roll still stops at `cacheCountFor`. The curve is unchanged: it is already low on the opening indexes, so the opening no longer spends the cache quota before the first player block.

**The cache clearance ladders.** Cache-to-cache spacing steps `[6, 5, 4, 3, 2]` and cache-to-building steps `[2, 1]`, and `planCacheAdditions` walks them **re-planning the whole addition set from scratch at each rung**, keeping the first plan that reaches the quota (or the longest plan when no rung fits). It plans before it commits, so a discarded rung costs no site id and no offer roll. The smallest catalog boards have room for 2 caches at 6 tiles apart against a quota of 4, so without the ladder eight boards per world finish short — Region 2 Level 1 at 2 of 4, Region 3 Level 9 at 7 of 9. Re-planning rather than filling in place keeps one spacing per reconcile instead of leaving a wide-rung cache crowding a narrow-rung one. The building rung is the outer loop so cache-to-cache spacing gives up first: two caches close together only costs spread, while a cache beside a building takes one of the eight tower slots the building buffs. Region 2 Level 1 (15×10) is the only board that needs the last rung. What the ladder guarantees: quota met, caches ≥ 2 apart, caches ≥ 1 from a building, building rings pairwise ≥ 3.

**`collectWorldKeys` counts materialized tiles only** (`isTerrain || isPath`), not every in-bounds tile. A progressive rectangle is padded with a ring of `void` margin (`MARGIN_BLOCKS`), and `GameEngine.commitPlacement` captures the previous world keys before `replaceFromMap` grows the rectangle. Counting the margin marked every tile of a freshly stamped block as pre-existing world, so `tileIsNew` rejected all of it and **the progressive stamp reconcile could place nothing** — progressive runs placed zero caches all run and never grew past their opening building count. Generated boards carry no `void` tiles, so for them the key set is unchanged.

#### Building Effects: Adjacent Half, Powered Half

`buildingEffects: Record<BuildingKind, BuildingEffect>` in `src/sim/mapSites.ts` is the only place a building's numbers live. `BuildingKind` is inferred from the module-local `buildingKinds` — `armory`, `magazine`, `beacon`, `foundry`, `clocktower`, `aviary` — and each entry names one `BuildingBonusField` (`damageMult` | `fireRateMult` | `rangeMult` | `flyingDamageMult`) plus the three multipliers that decide what the kind does:

| Kind | Field | `adjacentMult` | `activeMult` | `boardRampMult` |
|---|---|---|---|---|
| Armory | damage | ×1.20 | ×1.10 | ×1 |
| Magazine | fire rate | ×1.20 | ×1.10 | ×1 |
| Beacon | range | ×1.15 | ×1.075 | ×1 |
| Foundry | damage | ×1 (none) | ×1 | ×1.01 per active building |
| Clocktower | fire rate | ×1 (none) | ×1 | ×1.01 per active building |
| Aviary | damage to flying targets | ×1.20 | ×1.10 | ×1 |

Multipliers compound multiplicatively, like every other effect in the game. The beacon's `activeMult` is half the *percentage* (1 + 0.15/2), not half the multiplier.

`activeMult` and `boardRampMult` are the two shapes of whole-board half, and a kind uses one or the other. `activeMult` is paid **once per powered building of its own kind** — two active armories are ×1.21. `boardRampMult` is paid **once per field** and raised to the count of *every* powered building on the board, whatever its kind: an active foundry pays `1.01 ^ poweredCount` damage, so a second active foundry changes nothing while an active armory beside it still counts toward the ramp. An unpowered ramp building pays no ramp at all, which is what makes a foundry a tether with no adjacent half: it is worth nothing until a tower is built beside it, and then the whole board's powered count is what it converts into damage.

**`active` means powered by a neighbour.** `MapBuildingSite.active` is a required `boolean`, and `refreshBuildingActivity(buildings, hasLiveTowerAt)` writes it through the pure per-site predicate `buildingIsActive`: true while a live, non-ghost tower stands on one of the 8 tiles at `buildingNeighborRing` (1). A ghost does not count, so losing the tower that powered a building drops its whole-board half for every other tower — which is what makes a tether worth defending. One ring constant governs both "is adjacent" (`neighborBonus`) and "is powered" (`buildingIsActive`) on purpose: a tower is adjacent to a building exactly when it sits on one of the tiles that can power it, so widening one widens both. A reconciled site is created `active: false` and only `GameEngine.refreshAllTowerBonuses` computes the truth, because the engine is the only holder of the tower set.

`active` therefore gates only the whole-board half. A kind that grants an adjacent bonus is necessarily powered by the very tower that takes it, so gating that half too would be redundant; the tethered kinds are the case that makes the flag load-bearing.

**One product, two halves.** `activeBuildingBonus(buildings)` walks the `active` sites once: it multiplies `activeMult` per site of that kind and collects each ramp field in a small `Map`, then applies `rampMult ^ activeCount` once per collected field. The result is an `ActiveBuildingBonus` (`NeighborBonus` plus `activeCount`), computed once per refresh and paid by every tower and by the base turrets. `neighborBonus(tileX, tileY, buildings, global)` starts from that aggregate and multiplies the `adjacentMult` of every building at ring distance 1 on top, so a single call still returns one tower's total. `NeighborBonus` is `{damageMult, fireRateMult, rangeMult, flyingDamageMult}`; there is no health field any more, because no building grants tower health. Tower health comes from run cards alone (`runHealthMult`, which folds in the typed health record).

**Where the total lands.** `refreshAllTowerBonuses` writes `Tower.siteDamageMult` / `siteFireRateMult` / `siteRangeMult` / `siteFlyingDamageMult`. `Tower._computeStats` folds the first three into `damage`, `fireRate`, and `range` and passes the fourth straight through as `stats.flyingDamageMult`; all four are in `_computeCacheKey`, since the stats cache has to invalidate when a building is powered or unpowered.

**Flying damage is applied per hit, not folded into tower damage.** `damageAgainstFlying(damage, flyingDamageMult, flyingHeight)` in `src/sim/towers/towerFlyingDamage.ts` is the one rule: it multiplies only when the target has a flying height. The multiplier rides the shot (`ProjectileGame.flyingDamageMult`, `spawn` opts, `fireLightning` opts) and every tower-sourced damage site in `ProjectileManager` reads it — primary hit, splash, napalm burn dps, and the lightning primary hit, chain, stormcall strike, double discharge, and burn-circuit dps — as do `Tower.applyElectricFence` and the thorn reflect in `applyIncomingDamage`. The same shot stays worth its base value against a ground enemy, which is why it never touches `TowerStats.damage`. Cache hits ignore it. The electric fence is the only damage source that reads the target's flying height through `forEachEnemyInRange`, whose callback type already carried it; `forEachSensorHits` feeds the frost aura and the static field, so nothing about it needed the field.

**Base turrets take the whole-board half only.** `BaseDefense` holds `buildingDamageMult` / `buildingFireRateMult` / `buildingRangeMult` / `buildingFlyingDamageMult` (all 1 until written), and `applyBuildingBonus` folds them into `shortGun()` / `longGun()`, so both the corner group and the level-4 edge group are covered. The turrets sit on the base, are never adjacent to a building, and their projectiles carry `buildingFlyingDamageMult`, so the adjacent half does not reach them.

**The complete list of recompute triggers.** `refreshAllTowerBonuses` is the only recompute, and it is called from: the build branch of `GameEngine.handleClick`; `syncMapSites`, whose `MapSiteManager` counterpart returns false when there is no grid or map yet so the refresh is skipped; `executeSellById`; `executeCancel`; the ghost drain in `GameEngine.update`, which refreshes once per tick however many towers fell (via `Tower.pendingGhostEffect`); the restore drain in the same loop, which does the same for towers that recovered (via `Tower.pendingRestoreEffect`, latched by `Tower.restore()` because the tower has no engine reference); the wave-start restore in `onWaveStart`, which refreshes after `batchClearGhosts()` only when at least one tower was ghosted, since that is the only way building activity can have changed there; and `applyBonus` for the `mult` and `typedMult` card kinds. The list exists because of what a powered building pays: **a building's bonus reaches towers that nothing else in the triggering call touched.** A sell, a cancel, or a tower falling to ghost removes one tower from the board and rewrites every other tower's multipliers, and a tower restoring does the reverse, and the aggregate also moves the base turrets' guns and the HUD's effect list.

**What the player sees.** `MapBuildingSnapshot` carries required `active`, and `SnapshotMeta.activeBuildingEffects?: ActiveBuildingBonus` ships the aggregate; `snapshotSchemaVersion` is 4 because a render/HMR pairing from before must never draw an unpowered building at full strength. `SnapshotStore` mirrors the aggregate into `gameStore.buildingEffects` behind a five-scalar signature diff, and both its own site signature and `MapSiteLayer.siteSignature` include each building's active flag and each cache's `unlocked` flag — a paid unlock changes nothing else about the site, and the picker's locked view is read off the store's copy, so the flag has to ride the signature or a paid cache stays locked on the UI. `MapSiteLayer.buildingGlyph` wraps an unpowered glyph in `<g opacity="0.45">` rather than hiding it, since the tile is still one to build beside. `buildingDetailLines(kind, active)` is the single copy source for both the hover tooltip (`siteHover.ts`) and the glyph `aria-label` (`buildingBlurb`), and appends "Inactive — no tower beside it." when the site is not powered. `TextOverlayRenderer` gives each kind a letter (A, M, B, F, C, V) in `buildingColors` and draws an unpowered one at alpha 0.45. `GameHud`'s Effects chip appends `buildingEffectSummaryParts(gameStore.buildingEffects)`: `Buildings N active`, then `Bldg dmg` / `Bldg rate` / `Bldg range` / `Bldg air` for the non-1 products. `formatTowerBonusLine` reports `air`, and its `hp` entry is run cards only. `formatMultiplier` is `toFixed(2)`, so a single powered beacon reads as `1.08×`.

**Theme art follows the kind list.** `SiteArtMeta.buildings` (`src/render/themes/index.ts`), both copies of that Record type in `src/render/themes/normalize.ts`, and `SiteArtSchema` in `src/content/schemas/theme.ts` each carry exactly the six kinds. `src/render/themes/scripts/gen_polymath_art.py`, `gen_aftermath_theme.py`, and `gen_chrithmath_theme.py` generate the site art; all three validate that the theme JSON's `sites.buildings` key set equals their own Python list of the six kinds before rewriting only the art lines. The scripts never read the TypeScript — each declares `BUILDING_KINDS` in Python — so the two lists have to be kept in agreement by hand, and a kind added to `buildingKinds` in `mapSites.ts` ships without its art unless a generator is updated too. The procedural marks used when a theme ships no site art are `buildingColors` (`armory #e07040`, `magazine #d0a040`, `beacon #70a0e0`, `foundry #d05050`, `clocktower #b070e0`, `aviary #40c0a0`) with the text-presentation-default glyphs `⚔ ✸ ✦ ⚒ ⧗ ⟁`, so an SVG `<text>` draws them monochrome instead of as color emoji.

| File | Description |
|---|---|
| `src/sim/mapSites.ts` | Site placement rules for buildings, caches, and supply drops: a clearance profile per board kind, the cache clearance ladders, rank hash of the world position, quota fill for a generated opening board, and the same per-block roll for a progressive opening and every later stamp. Also the building effect data and math: the module-local `buildingKinds`, `buildingEffects`, `buildingNeighborRing`, `MapBuildingSite.active`, `refreshBuildingActivity` / `buildingIsActive`, `activeBuildingBonus`, `neighborBonus`, `NeighborBonus` / `ActiveBuildingBonus`, the kind labels/colors/icons, and `buildingDetailLines` / `buildingBlurb` (`boardRampMult` and `activeMult` are the two shapes of whole-board half) |
| `src/sim/MapSiteManager.ts` | Owns the board's claimable site lists and the reserved-tile set derived from them (sites block construction but stay out of the navmesh); nearest-package click test, free corridor tile for a drop, shift/snap when the layout moves |
| `src/sim/runBonuses.ts` | Run rewards: bonus id pool, three-card offer rolls keyed by map seed + package id, Heavy Frost curation on first open, specialist type draw weighted by live towers, `typedPersistentFactor` (1.2) for the four typed cards, themed card copy via `BonusContext.themeTowerName`, wave-scaled purse and cache-fee helpers, run bonus mult records, `runBonusSummaryParts` for the HUD effects list, `buildingEffectSummaryParts` for the same list's powered-building entries, and `formatTowerBonusLine` (its `hp` entry is run cards only, since no building grants tower health) |

### Towers

| File | Description |
|---|---|
| `src/sim/towers/Tower.ts` | Tower entity: stats, targeting modes, level scaling, variants, sell value, milestone bonuses; accepts `visualMeta` param (color, icon, name, animation, walking) from active theme. Milestone tiers are capped by `milestoneMaxTiers`; the stats cache key encodes the capped tiers, `addons.join(",")`, and the four site factors. Terrain damage multiplier is capped by `terrainDamageBonusMaxMult`; ghost restore time is clamped by `ghostRestoreMinSeconds`; `recomputeMaxHealth` keeps float precision; thorn reflect and electric fence credit `totalDamageDealt`/`waveDamage`. `siteDamageMult` / `siteFireRateMult` / `siteRangeMult` fold into the stats, while `siteFlyingDamageMult` is handed to the shot (and to the fence and thorn reflect) as `stats.flyingDamageMult`, never into `damage` |
| `src/sim/towers/TowerManager.ts` | Tower placement, upgrade, sell with refund/discount modes; receives visual meta from GameEngine |
| `src/sim/towers/BaseDefense.ts` | Base health pool + base turrets: four corner short-range turrets (small basic-tower render) and four long-range turrets on the edge tiles between the corners (small sniper-tower render), the edge group present only at base level 4+. Each turret owns its own target, cooldown, angle, and fire animation and fires independently. Short tiers run level 1–7 (7 tiers); long tiers run level 4–6 (3 tiers); the level-7 damage multiplier applies to both. Not a Tower, so no hit points, sell, ghost, nav obstacle, or shop entry. Also holds the whole-board half of the powered buildings (`buildingDamageMult` / `buildingFireRateMult` / `buildingRangeMult` / `buildingFlyingDamageMult`), written by `GameEngine.refreshAllTowerBonuses` and folded in by `applyBuildingBonus` on both `shortGun()` and `longGun()`; each turret projectile carries `flyingDamageMult` |
| `src/sim/towers/towerFlyingDamage.ts` | `damageAgainstFlying(damage, flyingDamageMult, flyingHeight)`: the single place an aviary's multiplier applies. Returns `damage` unchanged for a ground target or a 1 multiplier, so the same shot keeps its base value against a ground enemy. Called by `ProjectileManager` at every tower-sourced damage site and by the electric fence and thorn reflect in `Tower.ts` |
| `src/sim/towers/towerEconomy.ts` | `cashOutAmount(paid, sellActive)` (Sell Flexibility: full refund / nothing / `sellValueRatio`) and `applyUpgradeCostReduction(rawCost, tier)`. Both are exported because the snapshot and the worker's own payout/charge call the same function, so the button's quoted price cannot disagree with what the sim charges |
| `src/sim/towers/towerTargeting.ts` | `towerGroundOnly(type, unlockedAddons)` — the `base[type].groundOnly` flag combined with the anti-air addon clears it — and `targetsLabel(groundOnly)`, the "Ground only" / "Air & Ground" copy both the tower and base panels read |
| `src/sim/towers/SkillTree.ts` | Gem upgrade costs, unlock/refund logic, variant definitions, general add-on config. `isAvailable`/`tryUnlock` share one precondition helper; individual general-addon refunds (`canRefundGeneral`/`tryRefundGeneral`) mirror the bulk path. **Sell Flexibility is one purchase with two mutually exclusive modes**, and `generalAddons.sellActive` is the whole of its state — a mode means bought and in effect, `null` means not bought, so "bought both" is unrepresentable (save v7 removed the v6 `sellRefundUnlocked`/`sellDiscountUnlocked` pair). `SELL_OPTION_MODES` / `sellOptionMode(index)` map tier index ↔ mode; `activeSellMode` / `isSellOptionPurchased` read the purchase. `tryUnlockGeneral` buys it once and switches free thereafter; `canRefundGeneral` is non-zero only for the mode in effect, so a refund always clears `sellActive` |

### Enemies & Waves

| File | Description |
|---|---|
| `src/sim/enemies/Enemy.ts` | Enemy entity: types, stats, pathfinding, status effects (slow, stun, shield); accepts `visualMeta` param (color, shape, name, walking, hitReaction) from active theme. `takeDamage` returns shield-absorbed + HP damage for telemetry; burn stacks track `sourceTowerId` and credit the inflicting tower via `EnemyManager.creditDamage` while still bypassing shields and applying resist; `knockResist` scales knockback; `postPhysics` falls back to crowd-agent or kinematic integration when no Rapier body exists. A trickle spawner is not a boss special: `spawnsMinions` / `spawnIntervalSeconds` / `spawnCap` / `spawnTypeName` come from the enemy meta, so a broodwing pulses on the same `minionTimer` a stamped boss ability uses, and `summonedBy` names the host whose child cap the pulse is counted against. The Anti-Arms general add-on lands on `effectiveAttackDamage`, a getter that removes `enemyWoundDamageReductionPct[tier] * (1 - hp/maxHp)` from `attackDamage`, clamped at 0; every enemy damage site reads the getter instead of the raw field (base attack, blocked tower, the three flight-attack hits, the breach-decision DPS estimate, and boss Bombard in `bossAbilities.ts`), so a wounded enemy attacks proportionally weaker and the reduction applies to the base and to towers alike |
| `src/sim/enemies/EnemyManager.ts` | Enemy lifecycle: spawning, movement, death, base reach; receives visual meta from GameEngine. Owns the `setDamageCreditSink`/`creditDamage` bridge used by burn ticks. Also owns the run-scoped `woundDamageReductionPct` (Anti-Arms): `spawn` points each enemy at `() => this.woundDamageReductionPct` through the enemy's `readWoundDamageReduction` closure, so `setWoundDamageReductionPct` re-prices the whole live field rather than only later spawns, and `GameEngine.syncPersist` calls it so a mid-run skill-tree purchase reaches enemies already on the map. It owns the two exported spawn budgets: `gameplayEnemyCap` (live enemies) and `maxPendingPerSpawn` (queued per spawn point) |
| `src/sim/enemies/enemyWaveStats.ts` | `computeEnemyWaveStats(meta, level, wave, difficultyTick)` — the single place an enemy's wave stats are derived. HP and damage scale independently, each with a linear level coefficient and a linear wave coefficient, both then multiplied by a late exponential that only starts at `getGameContent().enemies.lateWaveStartWave`, so waves up to that number are bit-identical to the curve without it. `lateHpMult` / `lateDamageMult` are those two curves, and a shield takes the full HP multiplier rather than the bare level, so a shielded type's shield:HP ratio is constant across a run. Also owns `enemyLevelBounty(baseBounty, level, wave)`, which feeds `content/formulas.ts`'s `enemyBounty` the three bounty coeffs so the level/wave payout rule is one function |
| `src/sim/waves/WaveManager.ts` | Wave composition, enemy count scaling, boss cadence, inter-wave timer. `rollType` walks the pack's `tierThresholds` in order and takes the first band whose cumulative mass covers the roll: a band with `rampPerWave` widens from `threshold` to `maxThreshold` after its `minWave` debut and contributes nothing before it, so a late intro cannot reshape earlier waves, while a flat locked band keeps its mass to preserve the historical distribution. The bands' total mass is a probability ceiling — it passes 1.0 at wave 85, which retires the minion (the fallthrough) for the last 16 waves. the module-local `healerTypes` list is the one shared gap discipline: healers and menders are staggered together because their heal auras add. On a progressive map, waves 1–15 use `progressiveEnemyLevel` (the map-level term ramps from 1 to the real map level and meets `enemyLevelForWave` at wave 15) and `progressiveWaveUnitCount` (the count scales by the raw bounty ratio of the un-ramped level over the ramped level, then by a quarter per entry past the first), and `bossCount` is 0 through wave 15. Later waves use the catalog formulas. Each progressive emission picks a spawn by smooth weighted round-robin (`pickWeightedSpawn`) weighted by corridor tiles to the base (`NavDistanceField.getThroughDistanceToBase`, towers walkable; twice as far emits twice as many). Catalog maps keep the two-candidate draw that prefers the spawn with fewer pending enemies (`pickBacklogSpawn`). |
| `src/sim/waves/waveComposition.ts` | The wave-composition formulas as exported functions: `enemyLevelForWave`, `waveUnitCount`, `waveBossCount`, the progressive ramp (`progressiveEnemyLevel`, `progressiveWaveUnitCount`, `progressiveEarlyWaveCount`), and `tierThresholdForWave` (one band's mass at a wave). `WaveManager`, `GameEngine`, the help enemy table, and the tests all read them here, so the roster the UI shows and the roster the sim spawns are the same numbers |
| `src/sim/bossAbilities.ts` | Boss ability pool and labels, per-wave roll without replacement (vanilla-first boss), `configureBossAbility`, ability ticks (trickle spawner pulse, Mend aura, haste aura, shield pulse, bombard telegraph), per-tick Mend source collection and nearest-source suppression. `trickleSpawnCount` gates one child per pulse against the spawner's own live-child cap (`MINION_CAP` for a boss, the meta's `spawnCap` for a non-boss spawner) and `gameplayEnemyCap` |

### Rendering

| File | Description |
|---|---|
| `src/render/svg/EnemyManager.ts` | Enemy rendering pool: `<use>` elements with `<symbol>` href animation, hit flash circles, slow filter application |
| `src/render/svg/TowerManager.ts` | Tower rendering pool: `<use>` elements with barrel rotation, level pip `<circle>` elements |
| `src/render/svg/ProjectileManager.ts` | Projectile rendering pool: `<circle>` bullets, `<line>` beams |
| `src/render/svg/ParticleManager.ts` | Particle rendering pool: `<circle>` elements with fade/expansion |
| `src/render/svg/EffectManager.ts` | Lightning paths, stun aura paths, build preview rect, range circle, upgrade button SVG elements. Lightning/stun pools age every live effect before the pool-bounded draw, evict oldest on add, drop an effect whose life elapsed in the worker's buffer, and key stun marks on the stunned enemy so they track it live (see "Lightning and Stun Effect Pools") |
| `src/render/svg/UiOverlayManager.ts` | Pooled `<rect>` / `<text>` overlays: the **composite enemy bar**, boss HP text, and the wave-top medals. One bar row per enemy at `enemy.y - 12` — the health fill (`#00ff00` / `#ffff00` / `#ff0000` by hp percent) is the background and, when `shield > 0 && maxShield > 0`, the `#00ffff` shield fill draws in front of it in the same slot (the shield pool is appended after the health pool, which is what puts it in front; the shield slot is a bare `<rect>` because the health bar's own bg/border back the pair). That is why the health bar is force-shown while a shield is up, including at full hp — otherwise there is nothing for the shield to drain onto — and why breaking the shield leaves the green fill standing at the current enemy health with no position jump. Unshielded enemies keep the old rule: no bar at all while `hp === maxHp` (matching the text renderer). Tower bars render only while damaged. Wave-top medals are three pooled `<text>` glyphs drawn `TOWER_SCALED_SIZE / 2 + 12` above a tower (or the base center for the `"base"` entry); see the Wave Top Towers section |
| `src/render/svg/SpawnManager.ts` | Spawn point rendering pool: `<use>` elements for spawn location indicators |
| `src/render/svg/MapSiteLayer.ts` | Site glyph markup (supply drops with the `site-pulse` halo ring and `aria-label`, caches with HP bars plus icon and wave-scaled lock/unlock label and the same halo once broken open, buildings with icon and a `buildingBlurb` aria-label, an unpowered one wrapped in `<g opacity="0.45">`) behind a signature cache that includes `unlocked`, each cache's `hp`, and each building's `active` flag, so the layer only rewrites when a site, its damage, unlock or powered state, or the wave changes |
| `src/render/svg/siteHover.ts` | Map-site hover: `siteHoverAt` (package click radius, ±14-unit building box — half the 26-unit glyph plus a pixel — nearest package wins over the building behind it), `siteHoverAtTile` (the site on a given tile — buildings, caches, and drops are tile-exclusive by placement, so at most one match), and `siteHoverText` (per-state tooltip copy for drops, locked/unlocked/broken caches, and buildings via `buildingDetailLines(kind, active)`, the same copy source as the glyph aria-label); consumed by `SvgGameRoot` into the `.site-hover` tooltip div |
| `src/render/svg/useSvgStaticContent.ts` | Composable: builds `<defs>` (symbols from active theme's tower/enemy frames, region gradients, filters) and grid layer SVG strings (tile images + base art from theme) |
| `src/render/svg/cameraFrame.ts` | Pure view-frame math: `fitFrame`, `zoomFrame`, `panFrame`, `revealPoint`, `wheelZoomFactor`, plus frame constants (`EDGE_BUFFER_FRACTION`, `ARROW_PAN_FRACTION`, zoom/step limits). `SvgGameRoot` writes the result into the SVG `viewBox` |
| `src/render/svg/types.ts` | Shared types for render proxies and managers |
| `src/render/text/TextGridBuilder.ts` | Static char buffer (3×3 chars per tile) for the `<pre>` monochrome base grid (terrain `·`, path empty, base `#`, spawn `S`) |
| `src/render/text/TextTowerManager.ts` | Draws each tower theme `icon` in theme `color` at its tile-center on the canvas overlay |
| `src/render/text/TextEnemyManager.ts` | Draws each enemy theme glyph (via `getEnemyGlyph(shape)`) in theme `color` at the enemy's scaled `enemy.x/enemy.y` on the canvas overlay |
| `src/render/text/TextPathRenderer.ts` | Draws worker-authoritative enemy paths as faint polylines on the canvas overlay, caching the last non-null paths across cleared frames |
| `src/render/text/TextOverlayRenderer.ts` | Canvas overlay: projectile dots, thin HP bars, lightning lines, stun marks (mirrors svg Projectile/UiOverlay/Effect managers) plus one letter per map building (A/M/B/F/C/V by kind, in `buildingColors`, alpha 0.45 while the building is unpowered). Draws **no** shield bar, so the composite enemy bar has nothing to mirror there and the minimap keeps the plain `hpFraction >= 1 → skip` rule |
| `src/render/text/types.ts` | `TextRenderScale` (separate x/y world→canvas scales) and `TextThemeAccess` interfaces |
| `src/components/TextGameRoot.vue` | Second passive renderer: renders a `<pre>` static base grid + a `<canvas>` overlay, driven by its own rAF loop reading `getLatestSnapshot()`; no worker, no `snapshotAck`, no input |
| `src/components/MinimapPanel.vue` | Movable hovering panel (drag from `usePanelDrag`, uses `gameStore.minimapPanelPos`) hosting `TextGameRoot`; toggled by `uiStore.showMinimap` |
| `src/components/SvgGameRoot.vue` | Game root with three stacked layers (ground SVG, PixiJS world canvas from `PixiWorldRenderer`, overlay SVG that takes input; the SVG entity managers draw the world only on the fallback path): creates the simulation Web Worker, owns `SnapshotStore` (render loop reads snapshots) and `WorkerCommandDispatcher` (click/key intents → commands); rAF render loop does imperative DOM writes; the SVG viewBox is the camera (wheel zoom, right-drag / Alt+left-drag / inert-point left-drag pan); CTM-based mouse→world coordinate conversion; passes theme bundle to worker at `lifecycle:init` and to `useSvgStaticContent`; initializes SpawnManager; owns map-site hover (`siteHoverAt` on the pointer, `.site-hover` tooltip div, suppressed while the picker or a pan is active; in build mode the tooltip also follows the highlighted build tile via `siteHoverAtTile` for all three site kinds, anchored at the tile center, re-resolved on tile, build-selection, and site-list changes). On each new snapshot it hands `snapshot.meta.simSeconds` and `snapshot.enemies` to `EffectManager.syncVisualEffectsFromSnapshot` so delayed lightning/stun effects are aged and stun marks tracked live |

### Audio

| File | Description |
|---|---|
| `src/sound/SoundManager.ts` | WebAudio synth: shoot, hit, boss death, base hit, upgrade sounds |

### Enemy Commanders

| File | Description |
|---|---|
| `src/commanders/index.ts` | Lifecycle: `setEnemyCommander` starts/stops relay; `stopEnemyCommander` releases held enemies via `llm:routeGroup` before termination |
| `src/commanders/CommanderWorker.ts` | Web Worker entry: owns `CommanderBrain` + memory, dispatches `decide()` per observation, posts commands back to main thread |
| `src/commanders/relay.ts` | Main-thread relay: ~4 Hz poll of `SnapshotStore`, builds throttled slice, posts to worker, forwards commands via `dispatchCommand`; owns `gridLayout` cache keyed to `runId` |
| `src/commanders/protocol.ts` | Main↔worker message protocol: `CommanderSnapshotSlice` (throttled snapshot slice), `MainToCommanderMessage`, `CommanderToMainMessage` |
| `src/commanders/observation.ts` | Pure projection from `CommanderSnapshotSlice` → `CommanderObservation` (enemy world→tile, tower hp rename, pending spawn sum) |
| `src/commanders/brain.ts` | `CommanderBrain` interface + `CommanderMemory` state + `createBrain()` factory |
| `src/commanders/stubby/brain.ts` | Sergeant Stubby: hold-then-rush (holds emerging enemies, rushes wave to base when wave completes) |
| `src/commanders/stubbs/brain.ts` | Commander Stubbs: aggressive routing to highest-HP live tower ahead of the group; re-routes on tower-set change |
| `src/commanders/llm/types.ts` | `LlmCommanderConfig` interface + `DEFAULT_LLM_SYSTEM_PROMPT` constant |
| `src/commanders/llm/schema.ts` | Message schemas for LLM API communication |
| `src/commanders/llm/apiClient.ts` | HTTP client for posting observations and receiving commands from LLM endpoint |
| `src/commanders/llm/systemPrompt.ts` | System prompt template for enemy commander behavior |
| `src/commanders/llm/brain.ts` | LLM-based `CommanderBrain` that uses `apiClient` to communicate with external model |

### Camera

The SVG `viewBox` is the camera. `gameStore.camera` holds `centerX`, `centerY`, `viewHeight`, and `followsMap`. While `followsMap` is true, `SvgGameRoot` frames the smallest viewport-aspect rectangle that contains the map and tweens that frame when a progressive board grows. A zoom or pan clears `followsMap`. Page Down, or a zoom out that reaches the fit frame, sets it again. A progressive placement hold also sets it, and the same 320ms ease pulls a zoomed frame back out to the whole board so the sites are visible. A zoom or pan during the hold takes the frame back. `worldLayer` stays at identity so the frame is not applied a second time. Wheel, right-drag, Alt+left-drag, and a primary-button drag on a point whose click would not change run state (decided on the main thread by `src/render/svg/clickHasEffect.ts`, which mirrors `GameEngine.handleClick`) are handled on the SVG. Page Up/Down, Ctrl+arrow pan (`panCameraByFraction`, `ARROW_PAN_FRACTION` of the frame per axis), and arrow-key follow go through `Input.ts` into `zoomCamera`, `panCameraByFraction`, and `revealCameraPoint`. An arrow pans only when the highlighted build tile, selected tower, or placement-site center is closer to an edge than 20% of the frame width, and only on the axes that cross that line, far enough to put the point on it. The same width fraction is used for the vertical edges. A point already inside that inset does not move the frame, and a pan that the map clamp absorbs does not clear `followsMap`. The frame math is in `src/render/svg/cameraFrame.ts`. Camera state stays on the main thread and is not part of `SimulationSnapshot`.

## Game Content Packs (Zod)

Declarative balance and copy live under `src/content/data/` as split JSON packs, validated once at load via Zod (`src/content/loadGameContent.ts` → `getGameContent()`). `import { getGameContent } from "@/content/gameContent.js"` is the only way to read a pack value, and no module re-exports one: the three `@/sim/Constants*.js` facades that used to sit between the packs and the call sites are gone. See "Config Data" under Key Design Decisions for the access rule and the three export exceptions.

| Pack | Contents |
|---|---|
| `towers.json` | meta/base stats (incl. `groundOnly` — tower cannot target or hit flying enemies; the cannon Anti-Air addon clears it), combat tuning scalars (`milestoneMaxTiers`, `ghostRestoreMinSeconds`, `terrainDamageBonusMaxMult`), variants (`settings` + `statOps`), addon effects. Dead knobs `deepFreezeSlowMult` and `cannonFragmentSplashTiers` were removed (the ice addon uses its inline `slowMult`, cannon-A its inline statOp tiers); lightning omits `base.projSpeed` (chain lightning is instant and the schema now allows it) |
| `enemies.json` | enemy type table (with optional `knockResist` per type), HP mult coeffs, wave/boss scalars, `bountyLevelGrowth`, `bountyFullThroughWave`, `laterWaveBountyMult` |
| `economy.json` | gems, milestones, difficulty, general-addon costs/effect arrays, starting gold/health, the map gem multipliers, and the first-time milestone / first-full-clear multipliers |
| `maps.json` | `levels` (36), `mapsPerRegion`, the height-noise scalars, and `progressive` (block size, the placement-interval ladder, `rerollGoldPerWave`, 12 variant seeds) |
| `skill-tree.json` | level/addon costs, variant/addon labels, general-addon defs/categories (Economy; Combat = Elevation Damage, Elevation Range, Experience Bonus, Anti-Arms) |

**Stays code (not packs):** the engine loop constants (`fixedDeltaSeconds` and `maxStepsPerUpdate` in `stepBudget.ts`, `maxAccumulatedSeconds` in `WorkerEntry.ts`), the time scales behind `nextTimeScale` / `isValidTimeScale` in `GameRunState.ts`, `GameState`, the wave-graph dot window and series colors, skill unlock/refund logic, the `applyVariantOps` interpreter, and combat behavior in Tower/ProjectileManager. UI layout heights are not here either — they are CSS custom properties in `App.vue`.

**Variant ops:** the `towers.json` `variants` entries no longer carry `apply` functions. Ops (`set`, `mul`, `mulTier`, `setTier`, `add`, `addPerTier`, `mulPowTier`) are interpreted in `src/content/applyVariantOps.ts` with `tierIdx = level - 5`.

**Other Zod boundaries:** raw map themes (`RawMapThemeSchema` before normalize), LLM commander replies (`validateLlmResponse`), post-migrate persist save (`PersistStateSchema.safeParse` in `persistStore.load`).

**Dead pack fields are gone.** The cleanup pass deleted every pack field nothing read:
`maps.json` `mapBaseSize`, `mapSizeScale`, `maxMapDim`, `serpentineStep`, `serpentineDownCap`;
`economy.json` `bountyBlockedRatio` (there was never a blocked-bounty rule to wire it into —
`GameEngine.onEnemyKill` pays full bounty unconditionally); and from `towers.json` the `ids`
array plus `tuning.critChance`, `goldPerCrit`, `doubleDischargeChance`, `trueShotChance`, and
`markTargetDmgPct` (each numerically identical to the same key in `addonEffects.json`, which is
what the code reads), `tuning.stunShellDuration`, and `tuning.multiPierceCount`. The mirror-image
wiring went the other way: the first-time milestone multiplier, the first-clear multiplier, the
`milestoneWaves[0]` unlock gate, the difficulty-slider `max`, `ProgressiveMap`'s block size and
block center, `mapSites`' per-region map count and region count, the map-level input `max` in the
two custom-map dialogs, and the 36-map catalog ceiling in `MapSelect.vue`, `persist.ts`, and
`DebugPanel.vue` all read the pack now instead of a literal. Every one of those was
behavior-identical, since each pack value already equalled the literal it replaced.

**Content immutability:** `loadGameContent()` recursively deep-freezes the parsed content (objects and arrays), not just the top level, so a stray writer cannot mutate nested balance tables at runtime. ESM strict mode makes such writes throw.

### Block E1 Behavior Notes (for balance validation)

E1 was a telemetry/correctness pass, but a few of its fixes are combat-visible and belong in any balance model:

- **Shield telemetry:** `Enemy.takeDamage` now returns shield-absorbed + HP damage, so the DPS graph and milestone progression count damage consumed by enemy shields. Kill/removal and gold-on-kill logic still read `hp`/`removed` and are unchanged.
- **Burn telemetry:** burn stacks track `sourceTowerId`; each tick credits the inflicting tower. Burn still bypasses shields and still applies enemy `resist` (resist was already applied by `takeDamage`; the change is credit, not mitigation).
- **Knockback resist:** per-type `knockResist` scales every knockback impulse by `max(0, 1 - knockResist)`. Content values: boss `0.8`, tank `0.3`, every other type absent (0). Bosses/tanks now take 20%/70% of prior knockback displacement.
- **Bounce status falloff:** a bounced shot scales burn DPS, slow factor, stun duration, and splash-stun by `bounceDamageFalloff` (0.8) in addition to damage, so secondary hits are uniformly weaker.
- **Milestone cap:** `milestoneMaxTiers` (20) caps the compounding milestone damage/fire-rate bonus; `currentMilestoneBonus()` reports the capped tier count.
- **Ghost restore floor:** `ghostRestoreMinSeconds` (5) clamps restore time; before, level ≥ 10 restored instantly (0 or negative seconds).
- **Terrain cap:** `terrainDamageBonusMaxMult` (2.0) caps the total terrain damage multiplier. Behavior-preserving today (current max is 1.8x).
- **Map geometry (traversal-length impact):** `carveWidePath` half-extent is now `floor(width/2)`, so split paths went from 3-wide to 1-wide and open-style width-3 paths from 5-wide to 3-wide; serpentine is a single winding corridor instead of three overlapping passes; every spawn is inset one tile from the border. Path lengths and therefore wave travel times change on most maps.
- **Sell Flexibility is one purchase:** the per-flag refund above was superseded by save v7. `generalAddons.sellActive` alone is the state, so an individual refund is available only for the mode in effect and always clears `sellActive` (no second mode can be held, so there is nothing else to refund).

### Block E2 Gem Income and Balance Anchors

**Gem income.** Wave clears, pre-emptive expiry, and debug wave jumps do not pay gems. `regionGemRewards` was removed from `economy.json`. It was unused until it was wired up as a flat `[1, 2, 4]` paycheck on every clear, and that paycheck was also folded into the first-full-clear ×2. That is what made gem income too high. Level 3 (`levelCosts[2] === 16`) is not funded by a single region-0 run. `HistoryScreen.vue` still renders a Wave Clears block when an older saved entry has `gemBreakdown.waveClears`. New runs do not.

**Pacing.** Gems come from milestones (`economy.milestoneGems` 2/3/5 at waves 15/30/50, doubled the first time a map claims them), boss kills (base 1, then difficulty and map multiplier), and the end-of-run `bonusGemBase` (1.12) completion award. A region-0 run through wave 20 earns the first-time wave-15 milestone (4) plus any bosses killed and, if the run ends there, a completion bonus of 2. `bonusGemBase` stays 1.12. `floor(1.12 ^ n)` and `floor(1.10 ^ n)` pay the same completion bonus through wave 60, so lowering the base would not change the awards a player sees before the late waves.

**Balance anchors.** `bountyLevelGrowth` is 0.5, so a higher map level still pays more per kill, and `laterWaveBountyMult` (0.25) applies only after `bountyFullThroughWave` (10). That is the gold cut between the first two bosses. Boss `baseHp` is 192. Starting gold is `[80, 70, 60]` by region. `milestoneThresholdPerLevelSquared` is 20000 (tiers count as `floor(totalDamageDealt / (20000 × towerLevel²))`, so leveling up cuts tiers until damage catches up) and `milestoneMaxTiers` is 20.

**Building counts are a per-board property, not a difficulty curve.** The kind of every building is drawn from a hash of its world position, so a board's whole-board ceiling is fixed by its seed. Measured over the 36 catalog boards with every building powered: damage peaks at ×1.95 (maps 33 and 34), fire rate at ×1.79 (map 35), range at ×1.44 (map 17), and damage to flyers at ×1.61 (maps 31 and 33) — all on the region-3 boards, where a foundry or clocktower ramp has up to 19 powered buildings to count. Region-0 boards run ×1.0 to ×1.4. Map index 0 carries one building, a clocktower, so its ceiling with everything powered is ×1.01 fire rate.

**How to change balance:** edit the relevant JSON pack; keep formulas/behavior hooks in TS. Run `npm run check`. Adding a new tower still needs theme frames + any new behavior code paths, but numbers/copy go in packs.

## Map Theme System

A theme swaps the visual identity of towers, enemies, and map tiles on `/game`, and (via the optional `menuBackground` field) the main-menu background and theme-button previews on `/`, while leaving all gameplay stats, effects, and overlays untouched. The current polygon-based art is the default theme (`id: "default"`). Raw theme JSON is Zod-validated before `normalizeThemeImages`.

### How It Works

1. **Theme registry** (`src/render/themes/index.ts`): `MAP_THEME_MANIFEST` lists available themes with `{id, label, file}`. Lazy loaders resolve theme JSON files on demand (parsed with `RawMapThemeSchema`).
2. **Theme store** (`src/stores/mapTheme.ts`): `useMapThemeStore` holds `defaultTheme` (preloaded at app init for synchronous access by non-game screens), `activeTheme` (resolved for the current run), a `loadedThemes` cache so re-selecting an already-loaded theme is instant (`loadActive` / `ensureThemeLoaded` reuse it), and a `menuBackgrounds` cache that `ensureMenuBackgroundLoaded` fills from each theme's `*-menu.json` sidecar — the main-menu card previews read that cache, so painting a card never pulls the full theme.
3. **Theme JSON** (`src/render/themes/data/`): `default-map-theme.json` (default polygon art), `the-aftermath.json` (alternate theme), and `chrithmath.json` (alternate theme); the Aftermath and Chrithmath themes each ship a `maps` catalog override that `resolveThemeMaps` merges over the default catalog (see `src/content/themeMaps.ts`). Each contains tower frames (SVG `<svg>` strings), enemy walking/hit-reaction frames, per-region tile images (path + 4 terrain heights), base 3×3 SVG art, region map image + layout, map site art (`sites.buildings` with one image per `BuildingKind`, `sites.caches` with sealed/unlocked/broken, optional `sites.supplyDrop`), and an optional top-level `menuBackground` SVG (the `/` main-menu background and the faded theme-button previews). The main-menu world cards paint from per-theme sidecars (`*-menu.json`, carrying only the `menuBackground`) so a card preview never loads the full theme; `scripts/gen_theme_images.py` writes the sidecars and round-trips the mapImage/menuBackground lines. A theme that ships no `sites` block falls back to the procedural marks in `MapSiteLayer`; the building art generators (`scripts/gen_polymath_art.py`, `scripts/gen_aftermath_theme.py`, `scripts/gen_chrithmath_theme.py`) refuse to write unless the building key set equals `BUILDING_KINDS`, so a kind added in `mapSites.ts` cannot ship without its art.
4. **Symbol ID contract**: IDs stay `tower-${type}-f${i}`, `enemy-${type}-f${i}`, `enemy-${type}-hit-f${i}`. Themes swap only the *content* inside `<symbol>`s and the color/name/icon metadata. Render managers need zero changes.
5. **Stats vs visuals split:** gameplay numbers live in `src/content/data/`, read through `getGameContent()`. Only visual/displayed fields (name, color, icon, shape, animation frames, tile images) live in the theme JSON.

### Scope

- **In scope**: Tower SVG sprites + color/icon/name, enemy SVG sprites + color/shape/name, per-region tile images + base art + display names, map site art (`sites`: six building kinds, three cache states, boss package), and the main-menu background (`menuBackground` on `/`, read from the active theme).
- **Out of scope**: All gameplay data, all effects/overlays (particles, lightning, HP bars, range circles, etc.), the Skill Tree (uses default theme), in-game theme switching, audio.

### UI Integration

- **MainMenu**: Large theme buttons (one per manifest entry, same width as the menu card, each rendering its own `menuBackground` as a faded preview) set the persisted selection (`persistStore.lastSelectedThemeId`) and `loadActive` it; the full-screen background renders `activeTheme.menuBackground` (falls back to a solid dark background when the field is absent).
- **MapSelect**: Theme drop-down selects active theme; "Generate" / "Progressive" header buttons open the shared `GeneratedMapDialog` / `ProgressiveMapDialog` components with the custom-run forms (same buttons on the main menu's New Game section); grid uses responsive `auto-fill` layout; `startMap` awaits `themeStore.ensureActiveTheme()` before navigating to `/game`, and the `GeneratedMapDialog` play action does the same (the progressive dialog needs no theme resolve — its board is built from config only).
- **GameShop / TowerPanel / StatsPanel / GameHud**: Read themed name/color/icon from `mapThemeStore.activeTheme` on `/game`.
- **SkillTree / HistoryScreen / EndScreen**: Read from `mapThemeStore.defaultTheme` (not active theme).
- **SvgGameRoot**: Passes `activeTheme` to `GameEngine` constructor and `useSvgStaticContent` composable.
- **Router guard**: `/game` requires `mapThemeStore.activeTheme` to be non-null.

## Persistence

Game progress (gems, unlocks, difficulty, map progress) is saved to `localStorage` under the key `ghigs_save_1` (legacy `lol_ya_tdg_save_1` and `gempath_save_v1` data is auto-migrated on load). Migrations run as a version chain in `migrateToCurrent` (current version 7): `v6 → v7` collapses Sell Flexibility's two v6 purchase flags onto `generalAddons.sellActive` alone, keeps the mode that was in effect, refunds `SELL_OPTION_GEM_COST` for any redundant second purchase a v6 save held, and deletes both flag keys (the defaults merge spreads the saved document, so unused keys would otherwise ride along in every future save). The `persistStore.load()` call in `main.ts` restores saved state on app startup. The `mapThemeStore.preloadDefault()` call in `main.ts` preloads the default theme synchronously before `app.mount()`. Profile reset is available from the main menu.

## Game Routes

| Route | Component | Description |
|---|---|---|
| `/` | `MainMenu.vue` | Main menu: large theme buttons (faded themed previews, persisted selection), meta action bar (Upgrades / Commanders / Run History) below the title, New Game section (Select Map / Progressive Run / Generate Map), difficulty slider, CC0 + GitHub link footer |
| `/map-select` | `MapSelect.vue` | Region tabs + themed region map with level/progressive markers, theme drop-down, Generate / Progressive header buttons opening custom-run dialogs, awaits theme resolution before navigation |
| `/skill-tree` | `SkillTree.vue` | Gem-based upgrade tree |
| `/game` | `GameScreen.vue` | Active gameplay with single SVG root + UI overlays |
| `/commanders` | `CommandersScreen.vue` | LLM commander management: create/edit/delete custom commanders, activate built-in or LLM commanders |
| `/game-over` | `EndScreen.vue` | Game over screen (`won: false`) |
| `/victory` | `EndScreen.vue` | Victory screen (`won: true`) |
| `/history` | `HistoryScreen.vue` | Run history with gem breakdown |

## CSS Theming

CSS custom properties are defined in `App.vue` for consistent theming. The UI palette is
warm: a dark warm neutral scale with a single brass accent (`--color-accent`), plus status
and map tokens:

```css
/* surfaces and lines */
--color-bg, --color-panel, --color-panel-soft, --color-border,
--color-surface, --color-surface-subtle, --color-surface-hover,
--color-line, --color-line-strong, --color-scrim, --color-scrim-heavy
/* accent (one solid primary per screen; tinted secondary via -soft/-border) */
--color-accent, --color-accent-soft, --color-accent-hover,
--color-accent-border, --color-accent-strong, --color-on-accent
/* status */
--color-gold, --color-gem, --color-danger, --color-danger-soft,
--color-danger-border, --color-danger-hover, --color-success, --color-success-soft,
--color-success-border, --color-warning, --color-region-0/1/2
/* text and fonts */
--color-text, --color-text-dim, --font-main
/* game screen chrome heights */
--hud-height, --build-bar-header-height, --build-bar-footer-height
```

The three chrome heights are layout rather than palette, but they sit in the same
`:root` block because the `/game` layout is built from them: `SvgGameRoot`'s wrapper
insets its play area by `--hud-height` and `--build-bar-footer-height`, the
notification toast below the HUD offsets by `--hud-height`, `EnemyChat`'s resting
position clears it, and `GameShop` sizes its header and shop row by the other two.
Nothing reads a chrome height from TypeScript any more — the old `HEADER_HEIGHT` /
`FOOTER_HEIGHT` exports (they lived in the now-deleted `src/sim/Constants.ts`) are gone (one
of them named the build-bar header, not the HUD, which is what made the pair confusing). `GameShop`
measures its own rendered size for the resting position rather than restating either
the CSS button width or the header-plus-row height.

`--hud-height` is measured, not written twice. `GameHud`'s bar owns its own layout
(40px row, `height: auto` wrap under 720px) and is sized from neither the token nor
a hand-counted wrapped height: on mount and on every `ResizeObserver` callback the
component publishes `barRef.offsetHeight` as `--hud-height` on `<html>` (the root
element is what both sibling consumers inherit; a scoped `:root` inside `GameHud`
would compile to `:root[data-v-x]` and match nothing). The `:root` value in
`App.vue` is only the pre-measurement default. `EnemyChat` re-anchors under the
published value on mount, so the panel clears a wrapped mobile bar instead of
sitting under it at a hard-coded `y = 56`.

Theme JSON files hold map art colors only; gameplay effect colors (lightning, HP ramp,
build validity) are intentionally not tokenized. The wave-graph series colors and the
base-health ramp are hex rather than tokens (both are sim-adjacent), but their values track
the gold, gem, danger, and success palette values.

All component styles use `<style scoped>` to prevent leakage. Two places are global
by necessity, not by choice: the `:root` token block and the `@keyframes sitePulse` /
`.site-pulse` rules in `App.vue` (site glyphs are written into the SVG with
`innerHTML`, so a scoped selector cannot reach them), and
`src/components/detailPanel.css`, which holds the chrome shared by
`TowerPanel` and `BasePanel` — Vue cannot apply a scope id to an `@import`ed
stylesheet. Every rule in that file is namespaced under `.detail-panel`, and both
panels keep a scoped block for their own differences.

That last arrangement has a specificity trap worth writing down, because the naive
version of it is wrong. Vue compiles `.action-btn` in a scoped block to
`.action-btn[data-v-x]` = (0,2,0), and the shared file's `.detail-panel .action-btn`
is *also* (0,2,0). A tie is not a win: the outcome then depends on which stylesheet
the browser sees later, and Vite puts the entry chunk (`index-*.css`, which carries
`detailPanel.css`) before the lazy chunk (`GameScreen-*.css`, which carries the
scoped blocks). It happens to work today, and it silently stops working the moment
import order changes. So an override in a scoped block repeats the panel's own
identity class — `.tower-panel .sell-btn` → (0,3,0) — and wins on specificity instead
of on file order. The same applies to the `.ghost-row` and `.cancel-btn` overrides in
`TowerPanel`.

**One lint gap worth knowing.** `biome.json` keeps `noUnusedVariables` and
`noUnusedImports` off for `**/*.vue`, because Biome does not read the `<template>`
block: every binding referenced only by a template expression reports as unused, and
its autofix would delete working code (`GameHud`'s `gameStore`, every handler passed
to `@click`). `tsc` is blinder still — it does not parse a `.vue` file's script block
at all (only the `*.vue` module shim), and this `tsconfig.json` does not enable
`noUnusedLocals` either. Dead-code detection inside a single-file component therefore
rests on its tests — which is part of why `usePanelDrag` exists, to shrink the surface
that has to be checked by hand. It also means an import that only a template used has
to be removed by hand: nothing will flag it.

## Testing

### Structure

| Directory | Description |
|---|---|
| `tests/unit/` | Unit test files covering all source modules (includes `map-theme.test.ts`, `spawn-manager.test.ts`, `enemy-attack.test.ts`, `snapshot-store.test.ts`, `snapshot-merge.test.ts`, `text-grid-builder.test.ts`, `text-render.test.ts`) |
| `tests/unit/sim/` | Simulation unit tests: `applyCommand.test.ts`, `enemy-routing.test.ts`, `snapshot.test.ts`, `building-effects.test.ts` (powered ring, ghost/sell/cancel triggers, per-kind stat routing, the board ramp counting every powered building once per field, flying damage through the real `Enemy.takeDamage` funnel), `gem-income.test.ts` (per-wave gem award paths), `run-bonuses.test.ts` (bonus offers and one-shot cache unlock), `map-sites.test.ts` (site placement rules), `command-validation.test.ts`, `boss-abilities.test.ts` |
| `tests/unit/commanders/` | Commander unit tests: `observation.test.ts`, `stubby-brain.test.ts`, `stubbs-brain.test.ts` |
| `tests/unit/components/` | Vue component tests (22 files, includes `game-screen.test.ts` (which children are mounted and which overlays the parent gates), `base-panel.test.ts`, `use-panel-drag.test.ts` (drag, touch, viewport clamp, gesture-ending events, resize re-clamp, unmount cleanup), `pause-menu.test.ts`, `text-game-root.test.ts`, `bonus-picker.test.ts` locked/unlocked views and the keyboard cursor highlight, `game-hud.test.ts` gold floor / effects chip / notification timer / accessible names, `help-dialog.test.ts` roving tabindex and focus movement) |
| `tests/unit/render/` | Render math tests: `camera-frame.test.ts`, `view-box-tween.test.ts`, `click-has-effect.test.ts`, `snapshot-anim-dt.test.ts`, `site-hover.test.ts` (site hover hit test, tile lookup, and copy). Also `tests/unit/svg-map-site-layer.test.ts` for the site glyph layer |
| `tests/integration/` | End-to-end wave simulation (`integration.test.ts`), worker command→snapshot round-trip (`worker-roundtrip.test.ts`), and commander worker round-trip (`commander.test.ts`) |
| `tests/helpers/` | Shared mocks: `mock-stores.ts`, `mock-grid.ts`, `mock-managers.ts`, `mockDefaultTheme` |
| `tests/setup.ts` | Global test setup: in-memory localStorage, Canvas 2D mock, performance.now |

**2059 tests** across 117 files.

### What's Covered

| System | Test File(s) | Key Behaviors |
|---|---|---|
| Game Engine | `game-engine.test.ts` | Loop, buy/upgrade/sell, pause, timeScale, gem economy, difficulty scaling; WaveGraphTracker covered indirectly |
| Grid & Navmesh | `grid.test.ts`, `tests/unit/sim/navmesh/*` | Tile queries, Recast corridor, DetourCrowd motion, tower obstacles |
| Maps | `map.test.ts` | All 36 maps have valid spawn-to-base paths, region metadata, gem rewards, inset spawns, cache invalidation |
| Map sites | `tests/unit/sim/map-sites.test.ts` | Site quota per region/level, every catalog map filled to quota, progressive openings rolled once per block rather than filled to quota, Region 3 Level 12 at 20 buildings / 10 caches, ladder guarantees, ring-disjoint buildings, caches clear of buildings/path/navmesh, progressive margin excluded from the world keys, fill-then-stamp reconcile determinism, stamps that may pass the building quota and stay within the cache quota |
| Towers | `towers.test.ts` | Stats with caching, level/variant/addon/terrain/milestone bonuses (with tier cap), sell value, float health precision, ghost restore clamp, thorn credit |
| Enemies | `enemies.test.ts`, `enemy-manager.test.ts` | HP/speed formulas, wave scaling, status effects (slow/stun/burn/shield/heal), shield/burn damage returns and credit, knockResist, headless `postPhysics` |
| Waves | `waves.test.ts` | Composition, boss placement, level calculation, inter-wave timing |
| Boss abilities | `tests/unit/sim/boss-abilities.test.ts` | Ability roll on a stream of its own, vanilla-first first boss, bombard/minion/haste/Mend behavior, stun freezing every ability tick (pulses, hastes, heals, and an armed bombard telegraph), per-tick source collection, debug-jump stamping matches the preview |
| Bonus economy | `tests/unit/sim/run-bonuses.test.ts` | Offer distinctness and the one-typed-card rule, 1.2x typed mults, specialist draw weights, Heavy Frost curation for caches and drops, wave-scaled purses and cache fee break-even, one-shot cache unlock (short-purse refusal, no re-charge after dismiss, free break), typed hp/range/rate refresh, armor and bounty application, package placement, a tower-fire break that neither pauses nor opens the picker, and two broken caches claimed one click at a time |
| Content packs | `content/game-content.test.ts` | Zod parse, facade constants, variant ops, recursive deep freeze |
| Building effects | `tests/unit/sim/building-effects.test.ts` | Powered ring on the 8 tiles around a building (a tower on its own tile or two away does not count), active/inactive transitions as towers leave, per-kind stat routing, the board ramp counting every powered building (one ramp per field, whatever mix of kinds is powered) and paying nothing while its building is unpowered, the adjacent half stacking on the whole-board half, engine wiring for build / ghost / restore / sell / cancel, and flying damage proved through the real `Enemy.takeDamage` funnel (more to a flying target, base damage to a ground target, multiplier kept out of the tower's `damage` stat) |
| Gem income | `tests/unit/sim/gem-income.test.ts` | Clears, expiry, and debug jumps pay no gems; wave 15 pays the first-time milestone only; first full clear doubles boss, milestone, and completion; custom maps still use the region/level boss multiplier |
| Tower Manager | `tower-manager.test.ts` | Build, sell, update, towerAt |
| Enemy Manager | `enemy-manager.test.ts` | Spawn, cull, getEnemiesInRange |
| Enemy Attack | `enemy-attack.test.ts` | Enemy base/tower attack behavior, damage, and cooldowns |
| Skill Tree | `skill-tree.test.ts` | Unlock/refund/cost logic for all towers and general addons; Sell Flexibility as one purchase with two mutually exclusive modes (buy once, switch free either way, refund only the mode in effect, individual-vs-bulk refund parity) |
| Projectiles | `projectile-manager.test.ts`, `game-projectile-manager.test.ts` | Render pool (`<circle>`/`<line>`) and game-side simulation: all 8 tower types × 2 variants (16 projectile behaviors), splash, chain, burn, knockback, centralized pierce totals, bounce status falloff |
| Particles | `particles.test.ts` | Spawn, update, render, fade, expire, count limits |
| Spawn Manager | `spawn-manager.test.ts` | Spawn element pool initialization, syncFromGameEngine DOM writes, element recycling |
| SVG Render Managers | `svg-effect-manager.test.ts` | Effect pool allocation, syncFromGameEngine DOM writes, element recycling, visibility toggling |
| Map site layer | `tests/unit/svg-map-site-layer.test.ts` | Site glyphs and boss rings built once, layer rewritten only when the signature changes, the broken-cache halo and that no sealed cache carries one |
| Sound | `sound-manager.test.ts` | WebAudio synth, all sound names, dispose, enabled flag |
| Stores | `game-store.test.ts`, `persist-store.test.ts`, `persist-migration.test.ts`, `ui-store.test.ts`, `map-theme.test.ts` | State, getters, actions, save/load, schema migration (the version chain, including the v6 → v7 Sell Flexibility collapse: one surviving mode and a refund for a redundant second purchase); theme registry, loader, normalize, store preload/load/visual getters. `ui-store.test.ts` also pins the overlay pause ownership: pause-on-open, no second toggle for a stacked overlay, and resume only when the last pause overlay closes |
| Snapshot Store | `snapshot-store.test.ts`, `sim/snapshot.test.ts` | Latest-snapshot holding, meta mirroring into gameStore, snapshot serialization/round-trip, a paid cache unlock re-mirroring `mapCaches` (the `unlocked` flag rides the site signature) so `bonusPickerLocked` clears, the picker's keyboard cursor resetting when a different picker is mirrored in |
| Enemy Commanders | `tests/unit/commanders/observation.test.ts`, `lifecycle.test.ts`, `stubby-brain.test.ts`, `stubbs-brain.test.ts`, `tests/unit/sim/enemy-targeting.test.ts`, `integration/commander.test.ts`, `integration/commander-llm.test.ts` | Observation projection (world→tile, hp rename, type, targetingMode, base hp, countdown), switch clears route and targeting, Stubby hold-then-rush per wave, Stubbs ahead-tower routing + tower-set re-route, engagement-policy tower selection including snapped terrain towers, LLM transcript resend, tower distance, zero-hp removal, fence recovery, delta removals, instruction-change rebuild, chat forwarding |
| Physics | `tests/unit/sim/physics/enemy-physics.test.ts`, `tests/unit/sim/physics/physics-world.test.ts`, `integration/physics-motion.test.ts` | Rapier2d body/collider creation, static geometry (base/towers/corridor), dynamic enemy motion, velocity integration, collision with walls and towers |
| Router | `router.test.ts` | Navigation guards, block without map, save on leave, redirects, activeTheme requirement |
| Input | `input.test.ts` | Keyboard dispatch, timeScale, pause, upgrade/sell, escape handling, `Space` closing a modal instead of resuming the sim behind it, Enter pressing the highlighted build tile (map center before the first move), the open picker cycling its options with Tab and taking the highlighted one with Enter |
| Components | 22 files in `tests/unit/components/` | Rendering, user interactions, store bindings. `game-screen.test.ts` stubs all sixteen children so it asserts GameScreen's own gating and the terminal-state redirect; `use-panel-drag.test.ts` covers the shared drag composable including its viewport clamp, the gesture-ending events, and the resize re-clamp; `skill-tree.test.ts` also drives the Sell Flexibility click table row by row (one purchase, free switching either way, refunding the mode in effect) and pins the shared gem-cost suffix |
| Integration | `integration.test.ts`, `worker-roundtrip.test.ts` | Single wave simulation: kill enemies, gold economy, boss mechanics, victory; command→snapshot worker round-trip |
