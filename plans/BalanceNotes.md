# Balance Notes

Readings from the headless balance runner (`tests/balance/balanceRunner.ts`, `npm run balance`,
`npm run balance:sweep`). It drives a real `GameEngine` through `applyCommand`, so a bot can only do what a player
can do. Its bots are a floor on player skill. They place on the best-coverage terrain tile and buy the best
expected-damage-per-gold option. They do not maze, aim railguns, or plan around buildings.

## Targets (region 0, difficulty 0, greedy bot)

| Unlock profile | Meaning | Target final wave |
|---|---|---|
| fresh | tower levels 1–2, base 1–2 | 20–35 (the first milestone at 15 unlocks the next map) |
| mid | levels 1–5, first specialization tier, base 1–5 | 40–70 |
| full | everything | wins wave 100 |

Region and difficulty multipliers push the wall earlier, and gem multipliers reward that. A player who mazes and uses
buildings should beat these numbers.

## Measured after the phase 2b/3 pass (maps 0–2)

| Profile | Final wave (greedy / no-base / best single type) |
|---|---|
| fresh | 20–25 / 20–25 / up to 41 (lightning) |
| mid | 41–48 / 41–50 / up to 70 (basic) |
| full | 71–100 / 71–100 / 100 (basic) |

Cumulative gold by wave 100: 66k–90k.

## Levers and why they sit where they do

- **Bounty**
  - `bountyLevelGrowth` is 0.12 and `laterWaveBountyMult` is 0.5.
  - The old values were 0.4 and 0.25. The 0.25 cut after wave 10 starved waves 10–30, and the 0.4 growth paid
    ~370k by wave 100, enough to fill every tile.
- **Wave clear gold**
  - `waveClearGold` is 10 + 2·wave, paid only on a full clear.
  - An early call pays `earlyCallClearGoldMult` (1.5) clears' worth, scaled by the fraction of the wave timer
    still left.
- **Build surcharge**
  - `buildCostEscalation.goldPerTower` is 4 gold per owned non-wall tower.
  - A flat surcharge, not a percentage, so late builds cost about the same for every type and filling the board
    with 20-gold towers stops being free.
- **HP curve**
  - `waveHpMult` is 0.5 (was 0.7) and `lateWaveHpGrowth` is 0.06.
  - The late factor is now `1 + g·(w − 30)`. It was `max(1, 1.7·(w − 30))`, which jumped ×1.7 at wave 31 and
    reached ×119 at wave 100: the "weak then really strong" cliff.
- **Base**
  - Turret tiers are cut to roughly tower parity per gold. The old level 3→4 step bought ~4,000 paper DPS for
    200 gold, which made "upgrade the base, add walls" dominant.
  - Base health per level is ×1.4 (was ×3).
  - Damage to the base uses the enemy's *unscaled* attack × difficulty × region, so base health reads as a count
    of leaks. Previously one leaked wave-20 boss dealt ~700 damage a hit to a 100 HP base.
- **Armor**
  - Flat per hit: tank 3, mender 2, skyhold 3, boss 4. It is scaled by `levelArmorMult` (slope 0.3) and floored
    at 20% of the hit.
  - Slope 0.6 made the first boss un-hittable by un-upgraded towers, which broke the "first boss doable without
    upgrades" rule.
- **Gold Rush**
  - A critical hit that *kills* now pays the bounty again.
  - It was +1 gold per crit, which with 80+ basics paid ~3,000 gold per wave and fed the board-filling loop.

## Regions (after the region pass)

- **Region HP ramp.** A later region's HP multiplier (1 + 2.5 × region) eases in over its first
  `regionRampWaves` (20) waves. Applied in full from wave 1, region 2 killed every profile by wave 6.
- **Leak damage.** Base hits scale with difficulty only, not region, so base health means the same thing on
  every map.
- **Region bounty.** Kill gold scales by (region HP factor)^`regionBountyExponent` (0.4).

| Map | fresh | mid | full |
|---|---|---|---|
| 0 (region 0, level 1) | 20–30 | 40–43 | 51–100 |
| 12 (region 1, level 1) | 17–20 | 16–32 | 17–100 |
| 24 (region 2, level 1) | 4–16 | 4–16 | 51–100 |

Single-type bots are bimodal: a run that survives the wave 30–40 squeeze usually snowballs to 100. The
HP-to-paper-DPS ratio climbs from about 5 at wave 10 to 60–80 around waves 60–80 and eases near the end.

## Known gaps

- Ground-only single-type bots (cannon, railgun) die when flyers arrive at wave 12. That is a correct constraint,
  but it means those rows measure air coverage, not tower strength.
- Basic Heavy still takes most of the greedy bot's damage. Part of that is the bot's valuation: it does not see the
  sniper's range or execute, or the lightning chain against packed waves.
- A boss leak is still the main variance in a run. The `greedy` bot's base-level floor is the stand-in for a player
  topping up the base before boss waves.
