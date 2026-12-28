# Upgrades, December 2026

Recommendations from a full review of the code at `f3303e2`. The defects the review found are fixed in the commits
that follow it; this file holds what was left, because it changes game balance, needs a design decision, or is a
feature rather than a fix.

Sizes: **S** is one or two files, **M** is several files with new tests, **L** changes how a subsystem works. Where a
section says "measured", the reading comes from a headless run or a probe made during the review.

## 1. Balance after the review

Four fixes change difficulty. None changed a pack value.

| Fix | Effect |
|---|---|
| Walk mesh outline follows tower and terrain faces exactly (`maxSimplificationError` 0.01, was 1.3) | Enemies walk 1–9% shorter paths and stop scraping corners. Without it, one wall on some tiles is never attacked and freezes the wave |
| Enemies that attack the base leave the crowd simulation | A leaked minion no longer holds a boss a few pixels off the base |
| Wave 100 finishes spawning before it can be won | Its 4 bosses now appear. The run used to end at 90 s with 7–13 enemies never spawned |
| Homing pierce remembers every enemy it struck | A Piercer hits 3 enemies (it stopped at 2 and circled for 12 s) |

Readings, before and after:

| Reading | Before | After |
|---|---|---|
| Greedy bot, fresh, map 1, 30 wave seeds: mean / median wave | 24.1 / 25 | 22.3 / 21 |
| Same runs: mean base damage taken at wave 20 | 59 | 112 |
| Sniper-led campaign, mean wave over 12 maps | 43.6 | 41.5 |
| Lightning + sniper campaign, mean wave | 37.8 | 38.7 |
| Greedy campaign, mean wave | 23.2 | 21.3 |
| Sniper-led and lightning + sniper, wave reached on map 12 | 52 and 56 | 50 and 50 |

Of 24 mid, late, and full cells (four bots, maps 1 and 13), 23 moved by a wave or less and no win was lost. The
targets in `BalanceNotes.md` still hold, but fresh map 1 now sits at the bottom of its 20–35 range, and the
wave-20 boss is where those runs end.

**Decide:** whether to give fresh runs those two waves back. The narrowest lever is the first two bosses (boss `baseHp`
or `speed` in `enemies.json`), because the added base damage comes from the wave-20 boss. Raising starting gold would
also lift maps that need no help. (S)

Three more balance facts to weigh:

- **Piercer is far ahead of Marksman for a sniper-only build.** Late profile, map 13 (index 12): Piercer wins wave 100,
  Marksman stops at 64. This was true before the pierce fix.
- **Late basic Rapid is too strong on map 12:** wave 97 now and a win before the fixes, against a target of 60–80 and 71
  for Heavy. On map 1 the two are level. It was not measured until this review.
- **No bot builds walls**, so no reading covers the siege changes. See 5.3.

## 2. Decisions for the owner

Each of these behaves consistently today and may be intended. Nothing was changed.

| # | Today | Alternative | Where |
|---|---|---|---|
| 2.1 | Custom maps pay the doubled first-time milestone gems on every run. Region 2, level 12, wave 15: 24, 24, 24 against 24, 12, 12 on the matching catalog map | Treat custom runs as already claimed | `GameEngine.applyWaveProgressRewards` (`hasClaimed`) |
| 2.2 | Every replay of a map rolls the same crits and procs: each run gets a new worker, so `runId` is always 1. The comment on `forkRunSeed` says replays differ | Pass a run number in the worker `init` message | `forkRunSeed` in `Map.ts`, `WorkerEntry.ts` |
| 2.3 | Overlapping stuns each spend the 0.7 s budget in full. Four 0.2 s stuns at once give 0.2 s of stun and use it all | Charge only the time a stun adds. This strengthens stun builds | `Enemy.applyStun` |
| 2.4 | Stun Shell (300 gems) stuns only the enemies around the one it hits, so it does nothing to a lone boss | Stun the direct target too, or say "nearby enemies" in the text | splash branch in `ProjectileManager.ts` |
| 2.5 | Two Napalm cannons of the same level burn for the same total as one, because equal burns refresh one entry | Key burn entries by source tower, or say so in the text | `Enemy.applyBurn` |
| 2.6 | Only lightning stuns draw a stun mark. Sniper, railgun, splash, Ice Burst, fence, and Last Stand stuns are invisible | Mark all of them. Snipers stun on every hit, so this may be too much on screen | `bufferStunEffect` calls in `ProjectileManager.ts` |
| 2.7 | Sell Flexibility switches for free during a run: build at the discount, then switch to full refunds. Refunds are otherwise locked mid-run | Lock the switch during a run | `SkillTree.ts` (`sellActive`), `SkillTree.vue` |
| 2.8 | Difficulty is fixed when a run starts. The pause menu slider is now disabled in a run and says so | Apply it live through a command | `PauseMenu.vue`, `Command.ts` |
| 2.9 | Caps Lock disables every letter key except `r` | Compare `event.key` in lower case. Shift+letter would then act as the letter | `Input.ts` |

Recommended without reservation: 2.1, 2.2, and 2.4 (wording at least), since the documentation or card text already
promises the alternative.

## 3. Gameplay

### 3.1 Save and quit (M). Do this first

Leaving `/game` ends the run and deletes its checkpoint, so Continue helps only after a closed or reloaded tab. The
save format, its validation, and the restore path are now well tested; only a way to leave without ending the run is
missing.

- Add "Save and Quit" to `PauseMenu.vue`. It disposes the worker without `endGame`, so `saveCheckpoint(null)` is not
  sent.
- The checkpoint is the last cleared wave. Say so on the button: "Resumes at wave N".
- `onBeforeRouteLeave` in `GameScreen.vue` can then offer Save and Quit, End Run, and Stay.
- Test: quit at wave N, Continue, and compare gold, towers, and gems with the checkpoint.

### 3.2 Late waves outlast their own timer (S)

From about wave 90, emission alone takes 82–107 s (measured on five maps) against a 90 s timer. Such a wave cannot be
cleared in time, so it pays no clear gold, allows no early call, and writes no checkpoint. Each unit's delay is
`0.5 + rng() * 0.5` in `WaveManager.generateWave`, about 0.75 s on average, and wave 100 has 124 units.

- Scale a wave's delays down when their sum passes a pack value, for example `maxEmissionSeconds: 60`.
- Denser waves raise late difficulty, so measure the late and full profiles after it.

### 3.3 Checkpoint for waves that end early (M)

A checkpoint is written only on a full clear. A player who always calls early, or one deep in the late game (3.2), can
go many waves without a save. Write one the next time the field is empty between spawns, or store the live enemies.
The first is much smaller and good enough once 3.2 is in.

### 3.4 The fixed-aim railgun fires at enemies its beam cannot hit (S)

It accepts any target within 60° of its axis (`dot > 0.5` in `Tower.ts`), but the shot flies one straight line. An
enemy 40° off axis drew 4 shots in 10 s for 0 damage. Test the distance from the aim line instead: ahead of the
tower, and within the enemy radius plus the projectile radius. This raises railgun damage; measure `only-railgun`.

### 3.5 Commander sieges that a second wall cuts off (M)

An explicit siege order, and the `nearest`, `strongest`, and `weakest` policies, still wait for a tower they cannot
reach. On map index 14 with `strongest`, 99 enemies stalled for more than 40 s and felled nothing. `strongestAhead`
and Commander Stubbs now attack the wall in the way; let every siege do the same through the breach decision in
`Enemy.ts`, returning to the ordered tower afterwards.

### 3.6 Smaller items (S each)

- `TowerPanel.vue` shows neither pierce count, stun, nor slow, so Piercer and Multi-Pierce change nothing visible.
- Projectiles and lightning aimed at flyers end at the ground point under the lifted sprite. Add the target's flying
  height to those snapshot entries, or lower the lift in `EnemySpriteLayer.ts`.
- A flyer knocked onto a tile ringed by higher terrain hovers there for good (seen once: map index 40, tile 5,5).
- A restore refills Last Stand, zeroes the healing statistic, and plays one "place" sound per tower.
- The end screen of a resumed run can show more gems than it added, because replayed rewards are not paid twice.

## 4. Interface

| # | Recommendation | Size | Findings |
|---|---|---|---|
| 4.1 | One modal component with `role="dialog"`, `aria-modal`, first focus, focus return, and Escape | M | No dialog has a role today. Input is now blocked behind dialogs with `inert`, so this is about markup and focus |
| 4.2 | Skill tree nodes as `<button>` | S | They are clickable `div`s in `SkillTree.vue`, so upgrades cannot be bought by keyboard, though Help says the game is playable by keyboard alone |
| 4.3 | Phone layout: move the tower panel below the board, add pinch zoom | M | At 390 px the panel covers the HUD. `SvgGameRoot.vue` has no touch zoom. Shop, HUD, and dialogs already fit |
| 4.4 | Save export and import, with the backups offered as a restore choice | M | A damaged save now keeps up to three copies (`ghigs_save_1_backup_1` to `_3`), but only a developer can use them. `persist.ts` already has the validation an import needs |
| 4.5 | Warn on a commander card whose address is `http://` on a public host | S | New addresses without a scheme now get `https://`. Ones saved earlier hold `http://` and still send the key in the clear |
| 4.6 | A notice when a screen's code fails to download | S | Offline, or just after a new deploy, a button that opens a screen does nothing visible and only the console has the error. `router.onError` in `router/index.ts` covers every screen; offer a reload |

## 5. Tooling

### 5.1 Run the checks before a deploy (S). Do this first

`.github/workflows/pages.yml` runs `npm run build` and deploys. A push with failing tests goes live. Add
`npm run check` before the build; it takes about 15 s locally. The suite no longer retries failed tests, so a failure
there means something.

### 5.2 Browser smoke test in the repository (M)

Several defects of this review could not appear in jsdom: a build bar with unreachable towers below 1268 px, HUD buttons
pushed off screen in late waves, Enter pressing the focused button, a Back press that ended the run. The review
drove headless Chrome over its DevTools socket with no added dependency. Worth keeping as `npm run smoke`: enter a
map in both renderers, build, play two waves, reload, Continue, compare gold and health, place a progressive block, and
fail on any console error. It runs in about 40 s.

### 5.3 A bot that builds walls, and wave seeds in the matrix (M)

- The siege defects survived because no balance bot blocks a lane. Add one to `tests/balance/` that walls the lane at
  its best choke tile and rebuilds.
- Report enemies that make no progress and attack nothing for 20 s. That number should always be 0.
- One run per cell overstates small changes: the first reading of the mesh fix said 25 → 20, and 30 seeds said
  24.1 → 22.3. Vary the wave composition seed (`WaveManager.compositionSeed`); varying `runId` changes nothing.

### 5.4 Dependencies (M, one at a time)

Nothing shipped to players has a known advisory. Four moderate ones remain in development only, under
`@vue/test-utils` → `js-beautify`, with no fixed release. Major versions available:

| Package | Now | Latest | Note |
|---|---|---|---|
| `vite`, `@vitejs/plugin-vue` | 6.4.6, 5.2.4 | 8.4.6, 6.1.2 | Upgrade together with `vitest` |
| `vitest` | 4.1.12 | 5.1.2 | |
| `pinia`, `vue-router` | 3.0.4, 4.6.5 | 4.1.1, 5.7.7 | The new router tests use the real router, so they cover this |
| `typescript` | 6.0.3 | 7.1.2 | Check that `vue-tsc` supports it first |
| `@dimforge/rapier2d-compat`, `recast-navigation` | 0.19.3, 0.43.1 | 0.21.0, 0.44.0 | Changes simulation results. Re-run the siege tests and the balance matrix |
| `pixi.js` | 8.21.0 | 8.24.0 | Pinned on purpose; the review checked behavior against 8.21.0 source |

### 5.5 Check card text against the packs (M)

Two descriptions had drifted from their numbers (Double Discharge, Piercer). Fill the numbers in `skill-tree.json` from
`towers.json` when the pack loads, or test each stated number against the pack.

## 6. Architecture

| # | Recommendation | Size | Findings |
|---|---|---|---|
| 6.1 | `action:setPaused` with a value, in place of `action:togglePause` for overlays | S | `ui.ts` toggles on open and close. A toggle sent twice, or before the worker is ready, ends in the wrong state; one such race was fixed in this review |
| 6.2 | A run id made on the main thread, sent in `init`, stamped on snapshots | S | `runId` and `workerGeneration` are always 1, so every "is this a new run" check on them was dead. `resetSnapshotMirror` now covers it by hand. Also gives 2.2 its seed |
| 6.3 | Move combat numbers into the packs | S | Railgun stun 0.3, critical multiplier 2, Stormcall radius ×3, and the keystone constants at the top of `ProjectileManager.ts` and `Tower.ts` |
| 6.4 | Delete `initRunState` | S | Only one test calls it. The engine builds its own state in `_initMap` and accepts an unknown region that `initRunState` rejects, so that test protects nothing. Move the check into the engine |
| 6.5 | Rewrite or retire `ArchitecturePlan.md` | S | It says rendering is "pure SVG" with 6 tower types. `TECHNICAL.md` now carries the architecture; keep only the forward-looking parts |

## 7. Rendering and performance

Per-tick cost is healthy: 0.4–0.6 ms with 100 enemies and 40 towers. The combat fixes cut projectile cost 5–15 times in
a 60-tower stress scene, because shots no longer circle.

| # | Recommendation | Size | Findings |
|---|---|---|---|
| 7.1 | Mipmaps on sprite textures | S | 128 px textures are drawn near 40 px at zoom 1, which shimmers in motion. `Texture.from({ resource: image, autoGenerateMipmaps: true })` in `themeTextures.ts`. Judge it by eye |
| 7.2 | Create the SVG entity pools only for the SVG renderer | M | `SvgGameRoot.vue` builds every SVG manager before it knows the renderer, leaving over 1,200 hidden nodes in a WebGL run |
| 7.3 | Draw boss aura rings in the WebGL layer | S | They use raw snapshot positions, so they lead the interpolated boss by one interval |
| 7.4 | Blend from the drawn position in `interpolation.ts` | S | A snapshot that arrives early starts the next blend from a point the sprite had not reached, a small jump |
| 7.5 | Load WASM as files, not inlined text | M | The worker bundle is 2.1 MB (760 kB compressed), mostly base64 WASM from the `-compat` packages. Separate `.wasm` files stream, compile while loading, and cache better. It affects first load only |

## 8. Enemy commanders

- **Tell the LLM about shields, boss abilities, and base turret ranges (S).** `observation.ts` builds `ability`,
  `baseShortRange`, and `baseLongRange`, but `llm/brain.ts` never sends them, and shield is not observed at all. The
  model misjudges shielded enemies.
- **An integration test over the relay, `SnapshotStore`, and a real engine for each commander (M).** The worst
  commander defects sat between modules that were only tested apart: a commander that ran while the menu said "none",
  a nav field that never arrived, and sieges aimed only at towers that cannot be damaged.

## Suggested order

1. 5.1, then 3.1: a safety net, then the feature players will notice most.
2. The section 1 decision on fresh runs, together with 2.1, 2.2, and 2.4.
3. 5.3 before any further balance pass, then 3.2 and 3.4 with real readings.
4. 6.1 and 6.2 together; both touch the worker protocol.
5. The rest as interest allows.
