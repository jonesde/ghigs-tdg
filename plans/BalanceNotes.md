# Balance Notes

Readings from the headless balance runner (`tests/balance/balanceRunner.ts`). It drives a real `GameEngine` through
`applyCommand`, so a bot can only do what a player can do. The bots are a floor on player skill: they place on the
best-coverage terrain tile and buy the best expected-damage-per-gold option. They do not maze, aim railguns, or plan
around buildings, and the greedy bot underrates snipers against armored bosses.

- `npm run balance` runs one matrix (`BALANCE_BOTS`, `BALANCE_MAPS`, `BALANCE_PROFILES`, `BALANCE_VARIANTS`,
  `BALANCE_LOCK_ADDONS`, `BALANCE_MAX_WAVE`, `BALANCE_DIFFICULTY_TICK`). `BALANCE_SEEDS=8` plays each cell with eight
  sets of waves (the first is the map's own) and adds a row with the mean, median, lowest, and highest wave reached.
- `npm run balance:sweep "<profiles>" "<maps>"` shards the matrix across processes.
- `npm run balance:campaign` plays the first region as a new player meets it: map 1 with nothing unlocked, each map
  once in order (replayed until it reaches the wave-15 milestone, up to four tries), and the gems from each run spent
  before the next on the cheapest unlock among the three most-used tower types, the base, and tier-1 general add-ons.
  `BALANCE_CAMPAIGN_TOWERS=sniper` plays a player who leans on those types.

## Targets (owner's direction, difficulty 0)

- **Wave 50 is the in-run goal.** Challenging but doable in one play-through, with enough gems from the first region
  for upgrades to start reaching 50 by about map 12.
- **Wave 100 is "come back later",** after unlocking more of the tree.
- **The first milestone (wave 15) is reachable fresh,** since it unlocks the next map; the first boss is doable
  without upgrades.
- **Later waves stay engaging to the end.** A run should not coast once it passes the 30–40 squeeze.

| Profile | Meaning | Target |
|---|---|---|
| fresh | tower levels 1–2, base 1–2 | 20–35 on map 1 |
| campaign | what one pass through maps 1–11 buys | about 50 on map 12 |
| late | every tower and base level, tier-1 general add-ons | 60–80; the run ends somewhere in the last stretch |
| full | the whole tree | wins wave 100 |

## Measured (this pass)

| Profile | Map 1 | Map 12 |
|---|---|---|
| fresh (greedy / basic / sniper / lightning) | 20 / 20 / 33 / 31 | 11 / 11 / 31 / 11 |
| late (greedy / basic Heavy / basic Rapid / sniper / lightning) | 68 / 70 / 72 / 67 / 61 | 62 / 71 / 97 / 70 / 31 |
| full (greedy) | 100 | 100 |

Campaign, wave reached per map:

| Player | Maps 1–6 | Maps 7–12 | First 50 |
|---|---|---|---|
| sniper-led | 36, 50, 44, 20, 31, 44 | 51, 61, 31, 58, 22, 50 | map 2 |
| lightning + sniper | 33, 49, 43, 20, 31, 44 | 51, 59, 31, 31, 22, 50 | map 7 |
| greedy (leans on basic) | 20, 26, 20, 20, 21, 21 | 20, 26, 21, 21, 19, 21 | never |

Read again in December 2026, after the walk mesh, base door, and wave 100 fixes. Exact mesh outlines give enemies 1–9%
shorter paths. On 30 wave seeds, the fresh greedy bot on map 1 went from a mean of wave 24.1 to 22.3 (median 25 to
21), ending mostly on the wave-20 boss. Of 24 mid, late, and full cells, 23 moved by a wave or less. One run per cell
overstates a small change: the table's own cell went from 25 to 20.

Basic and sniper specializations, late profile, on the code after the December 2026 decisions. Mean wave reached over
eight wave seeds, wins of eight in brackets:

| Specialization | Map 1 | Map 6 | Map 12 | Map 13 | Map 21 |
|---|---|---|---|---|---|
| basic Rapid (damage ×0.6) | 72 | 99 (7) | 80 | 87 | 68 (3) |
| basic Heavy | 70 | 86 | 72 | 84 | 48 |
| sniper Marksman | 66 | 69 | 69 | 70 | 45 |
| sniper Piercer | 67 | 95 (7) | 100 (8) | 97 (7) | 47 |

Candidate values, tried in a copy of the pack. The owner chose Rapid ×0.5 and Piercer `pierceFalloff` 0.5:

| Candidate | Map 1 | Map 6 | Map 12 | Map 13 |
|---|---|---|---|---|
| Rapid damage ×0.5 | 69 | 86 | 72 | 85 |
| Rapid damage ×0.42 | 68 | 72 | 67 | 76 |
| Marksman damage ×1.15 | 66 | 68 | 69 | 75 |
| Marksman damage ×1.3 | 66 | 76 (1) | 73 | 79 |
| Piercer pierces 2 instead of 3 | 66 | 80 (3) | 72 | 79 (2) |
| Piercer `pierceFalloff` 0.5 | 66 | 69 | 70 | 71 |

With the chosen values together, the stun cap at 0.5 s (was 0.7), and Last Stand exempt from it, eight wave seeds:

| Build, late profile | Map 1 | Map 6 | Map 9 | Map 12 | Map 13 |
|---|---|---|---|---|---|
| basic Rapid | – | 86 | – | 72 | 85 |
| sniper Marksman | – | – | – | – | 70 |
| sniper Piercer | – | 75 (1) | – | 71 | 70 |
| lightning | 61 | – | 62 | 63 | 57 |
| balanced | 64 | – | – | – | 60 |
| greedy | 68 | – | – | – | 64 |

The mixed bots end where they did before the December 2026 decisions (balanced 64 and 59, greedy 68 and 64). On Map 1
the greedy bot reaches wave 23 fresh and 55 mid, and the balanced bot 44 mid.

Map 21 (region 2, level 9) decides most runs early, whatever the specialization: they end on the bosses of wave 18 or 33.

With every wave spawned within 60 s, the fully unlocked greedy bot clears each wave from 60 to 100 before its 90 s timer
on Maps 1 and 13. Before, 123 of its 160 waves from 90 to 99 ran out of time. Wave 100 takes 61 s instead of about 120. The
wave a late run ends on did not move.

Players who read the board (snipers for armored bosses, a tower on the base approach for flyers) land where the
targets ask. The greedy bot is the floor: it keeps buying level-3 basics, which bosses and armored waves outlast.
Map 11 (bastion, level 11) and map 9's serpentine are the hardest boards of the region for every strategy.

## Levers and why they sit where they do

- **Map level eases in.** Every board ramps its map level from 1 to the real level over waves 1–15
  (`rampedEnemyLevel`), as progressive boards already did. Without it a level-10 or level-12 board opened on
  level-10 enemies against level-1 starting gold and every bot died before wave 12.
- **Bounty: the map pays, the wave does not run away.**
  - The bounty level factor is `1 + bountyLevelGrowth·(level − 1) + bountyMapLevelGrowth·(mapLevel − 1)`, with the
    map's part of the level recovered as `level − floor(wave / 3)`.
  - `bountyLevelGrowth` (0.12) covers the wave's own level growth. Raising it to 0.3 made map 12 playable but
    paid 3k gold a wave by wave 100 on map 1, and every build coasted to the end.
  - `bountyMapLevelGrowth` (0.2) pays a level-12 map about 3.2× per kill, close to its extra HP.
  - `laterWaveBountyMult` (0.4) applies after wave 10.
- **Late HP curve.** `lateHpMult = 1 + 0.04·p + 0.0035·p²`, `p = max(0, wave − 45)`: ×1.75 at 55, ×3 at 69, ×6.7 at
  80, ×13 at 99.
  - The owner's history: an exponential factor was too weak early and too strong by 100; a linear one was close.
  - A linear factor from wave 30 either walled the campaign at 30–50 or, gentle enough for the campaign, let gold
    and tower levels outgrow it after wave 70: the HP-to-DPS ratio peaked near 60 at wave 69 and fell to 45–50 by 99.
  - The quadratic term keeps 45–60 gentle and makes the ratio climb from about 60 at wave 69 to about 87 at 99.
- **Wave clear gold** is `10 + 2·wave` on full clears only. An early call pays 1.5 clears' worth, scaled by the
  timer left.
- **Build surcharge.** Each owned non-wall tower adds 4 gold to the next build, so filling the board is not free.
- **Armor** is flat per hit: tank 3, mender 2, skyhold 3, boss 4, scaled by `levelArmorMult` (slope 0.2) and
  floored at 20% of the hit. At slope 0.3 a level-12 boss carried armor 29 by wave 30 and shrugged off level-4 basics.
- **Base.** Turret tiers sit near tower parity per gold, base health grows ×1.4 per level, and leaks cost
  `attackDamage × difficulty`, so base health counts leaks on every map.

### Tower parity

- **Rate past the cap becomes damage** (`foldRateOverflow`). The 7/s ceiling stays, but a tower at it keeps the
  value of every later rate bonus. Before this, Rapid sat at the cap by level 7 and lost every Quick Hands card,
  building, and milestone rate bonus, which was the real reason Basic Heavy led late (628k vs 120k paper DPS on the
  same gold).
- **Heavy** is ×0.5 rate, ×2.0 damage (was 2.2), 0.35 armor pierce: equal DPS to plain, built for armor. Rapid is
  ×2 rate, ×0.5 damage (was 0.6), ×2.5 against shields: equal DPS to plain, weak to armor. Late Rapid and Heavy now
  end within a wave of each other.
- **Piercer** halves its damage with every enemy the bullet passes. With full damage on all three hits, a late
  Piercer-only build won most runs on Maps 6, 12, and 13. The falloff follows the order of the hits, not the target.
- **Stun** is capped at 0.5 s a second (was 0.7). Since overlapping stuns charge only the time they add, lightning held
  the crowd and the bosses past the 90 s wave timer and waves piled up. No tower stun is longer than the cap; keep it
  so, or the rest of the stun is lost.
- **Bounce Shot** bounces at 50% damage (was 80%). With 80% it was nearly ×1.8 of basic's late output; locking it
  alone dropped a late basic run from wave 100 to 62.
- **Gold Rush** pays half the bounty on a critical kill (was the full bounty, about +20% income on a basic board).
- **Sniper** fires 0.6/s (back to the owner's value) and costs 45. At 0.7/s and 40 gold a sniper-only player
  reached wave 50 on map 2 with level-3 towers.
- **Lightning** costs 70 (back to the owner's value); at 60 it led every fresh run.
- **Basic** deals 18 (was 16), so its small hits keep some bite against early boss armor.

## Known gaps

- The greedy bot is a weak player (basics over snipers against bosses), so the low end of the campaign spread is
  probably lower than any real player.
- Lightning-only falls off on large high-level boards (map 12, late profile: wave 32), where chains spread over
  long, wide corridors and the level-12 armor eats its smaller hits.
- Ground-only single-type bots (cannon, railgun) die when flyers arrive at wave 12. That is a correct constraint.
- A boss leak is still the main variance in a run.
- Late Rapid and Heavy still pass the 60–80 target on Maps 6 and 13, by about five waves.
- Lightning-only on Map 13 ends at wave 57 (runs from 49 to 64). It was 63 before overlapping stuns charged only the
  time they add, and 52 before the cap went down to 0.5 s.
