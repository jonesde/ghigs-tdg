# Ground Held is Ground Stood

GHiGS is a browser-based tower defense game with a WebGL world layered between SVG map art and an SVG input/UI overlay, gem-based meta-progression, and an upgrade unlock system. Built with Vue 3, Pinia, PixiJS, and Vite.

Try it here on GitHub Pages, built with GitHub actions: <https://jonesde.github.io/ghigs-tdg/>

**Human Goals**

1. Explore and refine AI assisted coding workflow and toolset, both AI-specific tools like OpenCode and general coding tools like compilers, linters, formatters, and frameworks that help steer AI toward good results.
2. Build a burnout game: casual engagement for distraction, felt progress for reward; player in control while game does all the work

**AI Usage**

This application is primarily AI generated with lazy human auditing (no full human audit; human audit as needed). Initial one-shot was done by GLM 5.2, a no-build HTML/CSS/JS app with all canvas rendering. Most work since then was done by local models (Qwen 3.6 27B, Ornith 1.0 35B, and others noted in commit messages), including the refactorings to use VueJS and compiled TypeScript. The `overhaul` branch (combat model, economy and curve retune with a headless balance runner, WebGL renderer, save/resume, keystones, Last Stand) was done by Claude Opus 5.5. See the old_plans directory for some of the more significant changes along the way.

## Overview

Defend your base against 100 waves of enemies across 36 procedurally-generated maps spanning 3 regions. Place and upgrade 8 tower types with deep specialization trees, earn gems to unlock permanent upgrades in the skill tree, and adjust difficulty to scale both enemy power and gem rewards.

### Game Features
- **36 maps** across 3 regions, each with increasing difficulty and different gem multipliers (region names are themed — Verdant Marches, Sunscorch Coast, Thornpeak Wilds in the default theme)
- **Map themes** selectable from the main menu or the map-select screen: swap the visual identity of towers, enemies and maps (tower and enemy sprites, tile images, base art, spawn and site art, region map images, region names, menu background) without affecting gameplay stats; the Aftermath and Chrithmath themes also ship a full maps catalog override with their own level boards
- **8 tower types** with 2 specializations each (A or B), chosen when a level 4 tower upgrades to level 5
- **11 enemy types** including runners, armored tanks, shielded units, healers and menders, four kinds of flyers, and bosses with rolled abilities
- **Armor, shields, and execute**: flat armor punishes small hits (Heavy, Sniper, Railgun, and Fragment pierce it), Rapid shreds shields, Marksman executes low-health enemies
- **Next-wave preview** with traits, and **call the next wave early** for bonus gold
- **Last Stand**: a base shockwave on a long cooldown for the moment a wave breaks through
- **Keystone cards**: rare boss-drop cards that change how towers combine (Shatterpoint, Static Chill, Spotters, Ramparts, Bounty Hunter)
- **Save and resume** at every cleared wave (Save and Quit in the pause menu, Continue on the main menu)
- **Gem economy** with milestone rewards, first-time bonuses, and difficulty scaling
- **General add-ons** for starting gold/health, upgrade cost reduction, terrain bonuses, experience bonuses, and Anti-Arms enemy damage reduction

## Keyboard Controls

| Key | Action |
|---|---|
| `Escape` / `x` | Close open dialogs (equivalent to Cancel/Resume/etc button in dialog), or if none then exit build mode if active, or if not then deselect selected tower if one selected, or if none then toggle pause menu dialog |
| `Enter` | Confirm an open confirm dialog, or press its focused button. In build mode: place the tower on the highlighted tile, or open the pickup there |
| `Spacebar` | Toggle pause state (state change only, do not open pause menu dialog; if pause menu dialog open then do same as Escape: close and unpause) |
| `Tab` | If build mode active then cycle tower type (next to the right in the shop menu, from last loop back to first), or if no build mode then cycle time scale forward (1× → 2× → 4× → 8×) |
| `Shift` + `Tab` | Same as `Tab` but in reverse (previous tower type in build mode, or reverse cycle time scale 8× → 4× → 2× → 1×) |
| `1`–`8` | Build mode for corresponding tower type (current shop panel order); press the same digit again to leave build mode |
| `Up Arrow` / `Down Arrow` / `Left Arrow` / `Right Arrow` | Move tower selection in that direction (direction-priority search); in build mode: move build position. Once zoomed in, the view pans when that tile or placement site comes within 20% of the screen width of an edge, and only far enough to clear that line |
| `Ctrl` + arrows | Pan the view about 20% of the screen in that direction |
| `Page Up` / `Page Down` | Zoom in / zoom out. Page Down returns to the whole map |
| `w` or `u` | Upgrade the selected tower. If the tower needs specialization and only one specialization is available, selects it directly |
| `e` or `c` | When the selected tower needs specialization: `e` selects Specialization A, `c` selects Specialization B |
| `a` | Reverse cycle time scale (8× → 4× → 2× → 1×) |
| `s` | Downgrade the selected tower if level >1, otherwise sell it; nothing if no tower selected |
| `d` | Cycle time scale forward (1× → 2× → 4× → 8×) |
| `f` | Cycle targeting mode on the selected tower (first → last → closest → strong → furthest) |
| `g` | Call the next wave now (once the current wave has fully spawned); pays bonus gold for the time left on the wave timer |
| `q` | Last Stand: shockwave from the base that damages, stuns, and throws back nearby enemies (long cooldown) |
| Block placement: `Tab`, `1`–`3`, `r`, arrows, `Enter` | Cycle or pick the block choice, rotate it, move the placement space, place it. `Space`, `a`, and `d` do nothing until the block is placed |
| Bonus picker: `Tab`, `1`–`3`, `Enter`, `Escape` / `x` | Cycle the cards and Leave it, claim a card directly, take the highlighted option, leave |
| Click on empty tile (build mode) | Place selected tower |
| Click on tower | Select tower for upgrade/sell |
| Click upgrade button (on selected tower) | Upgrade tower |

Letter keys work the same with Caps Lock on or `Shift` held.

### Mouse Controls

| Input | Action |
|---|---|
| Wheel | Zoom in (wheel up) or out (wheel down) about the cursor |
| Right-button drag | Pan the view (a right click without dragging cancels build mode or deselects) |
| Alt + left-button drag | Pan the view |
| Left-button drag on an empty spot | Pan the view |

On a progressive map, opening a block choice zooms the view back out to the whole board.

## Tech Stack

| Library | Version | Purpose |
|---|---|---|
| **Vue 3** | ^3.5.0 | Reactive components, `<script setup>` syntax |
| **Vue Router** | ^4.5.0 | Screen navigation (`/`, `/map-select`, `/game`, `/skill-tree`, `/game-over`, `/victory`, `/history`) |
| **Pinia** | ^3.0.0 | State management (4 stores: `game`, `persist`, `ui`, `mapTheme`) |
| **Vite** | ^6.0.0 | Build tool with HMR, code splitting, and tree-shaking |
| **PixiJS** | 8.21.0 | WebGL world layer: sprites, interpolation, glows, particles (`?renderer=svg` falls back to SVG) |
| **Rapier2d / recast-navigation** | ^0.19 / ^0.43 | Enemy collision and knockback; navmesh, crowd steering, and path distance fields |

No UI component libraries — all styling uses scoped CSS with CSS custom properties for theming.

## Build & Run

### Prerequisites
- Node.js 20.19+ (the test tools need it; the deploy workflow uses 22)
- npm

### Development
```bash
npm install
npm run dev
```
Starts Vite dev server at `http://localhost:3000` with HMR.

### Production Build
```bash
npm run build
```
Outputs optimized, code-split assets to `dist/`.

### Preview Production Build
```bash
npm run preview
```
Serves the `dist/` directory locally. A production build uses base `/ghigs-tdg/`, so preview is at `http://localhost:4173/ghigs-tdg/`. `npm run dev` stays at `http://localhost:3000/`.

### GitHub Pages

Pushes to `master` run `.github/workflows/pages.yml`, which builds with the Pages base path and deploys `dist/`. The project site is `https://<user>.github.io/ghigs-tdg/`. In the repo, set **Settings → Pages → Source** to **GitHub Actions**. `PAGES_BASE_PATH` overrides the base (an empty value serves at `/`, which is what a custom domain uses).

### Linting & Formatting

This project uses [Biome](https://biomejs.dev) for linting and formatting.

```bash
# Check for lint and format issues
npm run lint

# Auto-fix lint and format issues
npm run lint:fix

# Check formatting only
npm run format

# Auto-fix formatting only
npm run format:fix
```

### Type Checking

This project uses TypeScript with `vue-tsc` in `--noEmit` mode for full type checking of `.ts` and `.vue` files. The `tsconfig.json` enables `strict: true` and `allowJs: false`, meaning only TypeScript files are type-checked.

```bash
# Type-check all TypeScript and Vue files
npm run typecheck
```

## Testing

### Run Tests

```bash
npm run test
# or equivalently:
npx vitest run
```

Runs all tests with Vitest (jsdom environment).

### Balance Runs

```bash
# Headless runs of real games with scripted/greedy bots; results in tmp/balance/
npm run balance
BALANCE_BOTS=greedy,only-sniper BALANCE_MAPS=0,12 BALANCE_PROFILES=mid,full npm run balance
# Each cell with 8 different sets of waves, plus the mean, median, lowest, and highest wave reached
BALANCE_SEEDS=8 BALANCE_BOTS=greedy BALANCE_MAPS=0 BALANCE_PROFILES=fresh npm run balance
# Parallel sweep, one process per (unlock profile, map) shard
npm run balance:sweep "fresh mid late full" "0 11"
# The first region in order, spending each run's gems before the next map
npm run balance:campaign
BALANCE_CAMPAIGN_TOWERS=sniper npm run balance:campaign
```

See `plans/BalanceNotes.md` for targets and readings.

### Partial Test Runs

```bash
# Run a single test file
npm run test -- tests/unit/towers.test.ts

# Run all tests in a directory
npm run test -- tests/unit/components/

# Run only component tests
npm run test -- tests/unit/components/game-shop.test.ts tests/unit/components/tower-panel.test.ts

# Watch mode (re-runs on file changes)
npm run test:watch

# Watch mode for a specific file
npm run test:watch -- tests/unit/enemies.test.ts

# Run matching by name
npm run test -- -t "sell value"

# Run with coverage report
npm run test -- --coverage
```

## For Developers

Detailed architecture, file structure, design decisions, and testing coverage are documented in [TECHNICAL.md](./TECHNICAL.md).
