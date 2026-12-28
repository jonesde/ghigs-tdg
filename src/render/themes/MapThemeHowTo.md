# Theme Art Specification

A theme (a "world") replaces the look of towers, enemies, shots, effects, ground, bases, map sites, region maps and the
main menu. It changes no gameplay value. The one exception is the optional `maps` block, which gives a world its own
level catalog and is maintained by hand.

This file is the single specification for theme art. The art is drawn by the Python package `scripts/theme_art/`, never
by editing `data/*.json`.

Three shipped worlds:

| World folder | Theme id | Theme file | Menu file |
|---|---|---|---|
| `polymath` | `default` | `default-map-theme.json` | `default-menu.json` |
| `aftermath` | `the-aftermath` | `the-aftermath.json` | `the-aftermath-menu.json` |
| `chrithmath` | `chrithmath` | `chrithmath.json` | `chrithmath-menu.json` |

## The style in one paragraph

Units are small painted models seen from exactly above. Soft gradients show height, a thin dark outline closes every
shape, and the renderer casts all unit shadows in one fixed direction. No part of a unit is ever drawn from the front or
from the side. The owner wants restraint: no red hit flash, small glows, no text in the art.

## JSON shape

```json
{
  "id": "the-aftermath",
  "label": "Aftermath",
  "maps": {},
  "menuBackground": "<svg ...>",
  "towers": {
    "basic": {
      "name": "Ten-Miss Blaster", "color": "#b87333", "icon": "▪",
      "defs": "<linearGradient id=\"aftermath-basic-pipe\" ...>",
      "mount": "<svg viewBox=\"0 0 36 36\">...</svg>",
      "animation": { "duration": 0.3, "frames": [{ "image": "<svg viewBox=\"-16 -16 32 32\">...</svg>" }] },
      "shot": "<svg viewBox=\"-16 -16 32 32\">...</svg>"
    }
  },
  "enemies": {
    "minion": {
      "name": "Bad Bug", "color": "#a9bf45", "shape": "●",
      "defs": "...",
      "walking": { "duration": 0.8, "frames": [] },
      "attack": { "duration": 0.2, "frames": [] }
    }
  },
  "regions": [
    {
      "id": 0, "name": "Rustbloom Wastes",
      "ground": {
        "surfaces": { "path": { "fill": "#3a302b", "detail": "<svg ...>", "decorations": ["<svg ...>"] } },
        "tone": "<svg ...>",
        "cliff": "#4a2a1c", "rim": "#e6c9a8", "track": "#42362f", "void": "#120d0a"
      },
      "base": "<svg ...>", "mapImage": "<svg ...>", "mapLayout": {}
    }
  ],
  "sites": { "buildings": {}, "caches": {}, "supplyDrop": "<svg ...>" },
  "spawns": { "closed": "<svg ...>", "open": "<svg ...>", "transition": "<svg ...>" },
  "effects": { "defs": "...", "chips": ["<svg ...>"], "death": { "duration": 0.4, "frames": [] } }
}
```

- `towers`: `basic`, `ice`, `sniper`, `cannon`, `lightning`, `railgun`, `sturdyWall`, `shotgunTank`.
- `enemies`: `minion`, `runner`, `tank`, `shielded`, `healer`, `mender`, `boss`, `flyer`, `jet`, `aegis`, `skyhold`,
  `broodwing`.
- `ground.surfaces`: `path`, `terrain1` to `terrain4`. Terrain 1 is the lowest ground and terrain 4 the highest.
- `sites.buildings`: `armory`, `magazine`, `beacon`, `foundry`, `clocktower`, `aviary`. `sites.caches`: `sealed`,
  `unlocked`, `broken`.
- `defs` holds the gradients and shapes that all pictures of one unit share. `normalize.ts` puts a copy in front of each
  frame, so the file carries them once.
- `animation: null` is allowed only for `sturdyWall`, which never aims. It then needs a mount.
- `name`, `icon`, `shape`, `id`, `label`, `maps`, `mapLayout` and the clip durations belong to the file. The toolkit never
  writes them. `RawMapThemeSchema` in `src/content/schemas/theme.ts` checks the whole file.

## Boxes and drawn sizes

One world unit is 1/36 of a tile. At the highest zoom one unit covers about 6.6 pixels, or 13 on a dense screen.

| Picture | Box | Drawn at |
|---|---|---|
| Tower `mount` | `0 0 36 36` | 36 units, the whole tile |
| Tower `animation` (turret) | `-16 -16 32 32` | 32.4 units. The base sentries draw the `basic` and `sniper` turrets at 18 |
| Tower `shot` | `-16 -16 32 32` | 4 times the projectile radius, about 12 units and 20 for the cannon |
| Enemy frame | `-1 -1 2 2` | per type, see below |
| Chip | `-1 -1 2 2` | a few units |
| Death frame | `-1 -1 2 2` | 1.05 times the size of the enemy that died |
| Building, cache, supply drop | `0 0 36 36` | 30 units |
| Spawn, ground decoration | `0 0 36 36` | 36 units |
| Ground `detail` | `0 0 180 180` | repeats every 5 tiles |
| Ground `tone` | `0 0 252 252` | repeats every 7 tiles |
| Region `base` | `0 0 108 108` | 108 units, 3 by 3 tiles |
| `mapImage` | `0 0 1100 700` | fills the map screen |
| `menuBackground` | `0 0 1600 900` with `preserveAspectRatio="xMidYMid slice"` | fills the menu, and a low, wide card |

Enemy sizes in world units, from `src/render/enemyDrawSize.ts`: minion 24, runner 28, tank 34, shielded 29, healer 27,
mender 34, boss 45, flyer 27, jet 28, aegis 31, skyhold 38, broodwing 38.

- The box cuts off everything outside it.
- Draw enemies in world units. `enemy_image` scales them into the box, so a line of width 1 looks equally thick on every
  enemy.
- A lane is 36 units wide. Ground enemies stay within 34 units across the Y axis, the boss too.
- A bigger or smaller unit is a change in `enemyDrawSize.ts`. The drawing always fills its box.

## What rotates, and the light

| Rotates to any heading | Never rotates |
|---|---|
| Turrets, shots, enemies, chips, death frames | Mounts, bases, sites, spawns, decorations, ground, region maps, menu |

**Parts that rotate**

- Facing is +X. One clear mark there (muzzle, snout, ram) shows the front.
- They are symmetric about the X axis, in shape and in brightness.
- They are shaded by height: raised parts light, the rim and low parts dark. There is no lit side. A highlight on one side
  would turn with the unit.
- Nothing implies gravity: no standing figure, no face to be read upright, no legs below a body.
- Every tower rests at -45 degrees until it sees a target. Judge it at that heading as well.

**Parts that never rotate**

- Light comes from the north-west. North and west edges are light, south and east edges dark.
- They are still seen from exactly above. A roof shows its ridge and slopes. A front wall, a door or a horizon is wrong.

**Shadows and height**

- The renderer casts the shadow of every unit, mount and turret. Never paint one into a unit frame.
- Inside a picture that never rotates, one part may cast a painted shadow on another, to the south-east (`painted_shadow`).
- Flyers are drawn at full size and at their true position. Height shows only in the distance of the cast shadow, so do
  not shrink or shift the drawing.
- Hits are shown by a short scale dip in the renderer. There are no hit frames.

## Outline and shading

- Ink outline: the world's `INK`, about 1 world unit wide.
- On the dark lanes ink has almost no contrast. Every unit therefore carries a thin light line directly inside the ink,
  all the way round (`edged_outline`, `edged_ellipse`, `edged_rect`).
- Materials are ramps of shadow, mid and light in the world's `palette.py`. Use them, do not invent new browns.
- The declared `color` of a unit is a paint of its art, because the minimap, bars and shot glow use it.
- Polymath enemies are faceted solids: top facets lighter by 20%, main facets the declared color, outer facets 15% darker,
  rear facets 25% darker, light edge line all round (`FacetColors`).

**Gradients and ids**

- Linear and radial gradients are allowed and wanted. `<filter>` is not.
- An id is `{world}-{unit}-{name}` with the world folder name, for example `aftermath-basic-pipe`. `UnitDefs` builds it.
  The page holds all units of a theme at once, so two pictures must never share an id for different content.
- Unit names in ids: the tower or enemy id, `site-armory`, `cache-sealed`, `supply-drop`, `spawn-open`, `ground0-path`
  (region 0, surface), `ground0-tone`, `base0`, `map0`, `effects`, `menu`.
- Every `url(#id)` and `href="#id"` resolves inside the unit: its `defs`, or the picture itself.
- Gradients need literal colors. `currentColor` and `var(...)` do not resolve there.
- Towers, enemies and effects put their gradients into the `defs` field. All other pictures carry a `<defs>` inside the
  image (the `defs` argument of the wrappers).

## Towers

- **Mount:** the pad under the turret, fixed, lit from the north-west. It has a contrasting edge, so it stands out on every
  terrain. Mounts use the world's tower material (slate, dark steel plate, dark chocolate). Sites use the world's site
  material (limestone, concrete, flagstone). This difference tells the two apart, so never mix them.
- The ground cuts terrain corners that face the path. A mount other than the wall looks best when its own corners are cut
  or rounded.
- **Turret:** three frames, `rest`, `discharge`, `settle`. All ink lies inside a circle of radius 16 around the center, so
  a turning turret stays off the neighbor tile. The muzzle ends at about (16, 0), where the shot starts.
- The renderer plays discharge, settle, rest, each for a third of the duration in the theme file. Flames and flashes
  belong in `discharge` only.
- `basic` and `sniper` must also read at 18 units, without a mount.
- `sturdyWall` is one full-tile mount. All four of its edges are the same, so rows of walls join.
- **Shot:** faces +X. Needed for every tower except `lightning` (drawn as a bolt) and `sturdyWall`. At 12 units only a bold
  shape survives. The edge sentries of the base fire the `sniper` shot.
- The level pips are drawn over the mount at y + 12. Keep important marks out of the bottom center of a mount.

## Enemies

- Eight walking frames that differ from each other and loop without a jump, three attack frames: windup, strike toward +X,
  recovery.
- The walk advances with distance. One loop covers `walking.duration` times the speed in tiles times 36 units.
- Give the two sides of a walking body a step lag that is not 180 degrees, or frames 0 and 4 are equal (`Pose.stride`).
- Do not sway the body sideways or scale the whole body in the walk. Legs, plates, rotors and wings move.
- Healer and mender carry the same badge: a light cross on a dark disc.

## Ground

The renderer traces the map into continuous areas and fills them. The art supplies colors, textures and props, never
cells.

- `fill`: the flat color of the surface. Everything that shows a surface as one color reads it, such as the placement
  preview.
- `detail`: a transparent texture over the fill. Keep it faint, within about 8% of the lightness of the fill, so that the
  height steps stay clear and units stand out.
- `tone`: one transparent texture over the whole board, for large, very soft light and dark areas. It carries no detail.
  Detail repeats every 5 tiles and tone every 7, so the pair repeats every 35.
- `cliff` is the bank below a height step, `rim` its lit edge, `track` the worn middle of the path, `void` the area around
  the board. The renderer draws all four. It mixes the lit bank from `cliff` and `rim`, for each pair of surfaces the
  nearest mix with a contrast of 1.3 to both. So `cliff` has to be darker than terrain 4, and `rim` clearly lighter than
  terrain 3. `tests/unit/map-theme.test.ts` checks every step.
- An empty string draws nothing.

**Edges.** Opposite edges of a texture have to fit. A mark that crosses an edge is repeated at the opposite edge, and at
all four corners when it crosses a corner. `SeamlessTexture.stamp` does this. A line across the whole texture has a whole
number of waves (`SeamlessTexture.wave`). Marks should differ in size and spacing, because a striking single mark shows the
repeat.

**Decorations.** Each is one prop in a tile box, lit from the north-west, with its own small painted shadow. It appears on
about one of seven free cells, and disappears when a tower or site takes the cell. It must not look like something to
click: smaller than 24 units, muted colors, no frame, no pad. Keep it near the middle of its box: terrain corners that
face the path are cut off by 13 units, and nothing clips a prop there. Path and terrain can both have them.

## Bases, sites, spawns

- **Base:** 3 by 3 tiles. It has eight round pads of about 20 units for the sentries, centered on 18, 54 and 90 in both
  directions, without the middle. Corner sentries always stand there. Edge sentries come at base level 4, so the four edge
  pads must look finished when empty. The landmark itself fits into the middle, about 44 to 50 units.
- **Sites:** 30 units on the map. Six buildings and three cache states have to differ in outline, not only in color. A
  broken cache still holds its reward, so the reward must be visible. The renderer grays out unpowered buildings and adds
  the pulsing ring of a supply drop, which needs a clear margin.
- **Spawns:** `closed`, `transition` and `open` show the same hatch in the path, and differ without relying on color.

## Effects

- `chips`: white or light gray particle shapes. The renderer tints, rotates and picks them.
- `death`: one clip per world, played once over the spot where an enemy died, turned to its last heading. No red.

## Region maps and menu

- `mapImage` is a background for the level markers of `RegionMap.vue`. Keep it low in contrast and leave room around the
  nodes. Nodes in `mapLayout` never move. Read them with `region_node_positions` and draw the road through them.
- `menuBackground` stays empty in the middle, where the menu card lies. The writer copies it into the menu file, which the
  world cards load without the theme.

## Frame counts and durations

| Clip | Frames | Duration |
|---|---|---|
| Turret fire | 3 | in the theme file, 0.25 to 0.6 s |
| Enemy walking | 8 | in the theme file, 0.45 to 1.5 s |
| Enemy attack | 3 | 0.2 s |
| Death | any number, 5 to 8 work well | set by the effects module, about 0.4 s |

## Palette rules

`palette.py` holds the region fills, the materials and the declared colors. After the style sheet step it changes only
together with a new look at everything drawn with it. `palette_problems` checks:

- The path is the darkest surface of its region, at a luminance of 0.030 to 0.040. That is dark enough for enemies and
  light enough for a shadow to show.
- Terrain gets darker with height, by at least 0.06 in luminance per step.
- The track lies between the path and terrain 4.
- Every ground enemy color reaches at least 3:1 on every path and track of its world.

Flyers cross all surfaces, so no single color can stand out everywhere. They combine a light and a dark material.

## Budgets and banned markup

- 3 KB per frame, mount, shot, chip and decoration. 6 KB per `defs` field, site or spawn. 20 KB per ground texture.
  900 KB per theme file, because Biome silently skips files over 1 MiB.
- The cheapest way to stay inside: put the unchanged body into `defs` with `UnitDefs.shape` and place it with `svg.use`.
- Not allowed: `<filter>`, text, images, scripts, style sheets, SVG animation, references to anything outside the picture.
- Strokes need round joins and caps. The wrappers in `images.py` set them.

## The toolkit

```
src/render/themes/scripts/
  generate_theme_art.py      command line
  theme_field_patch.py       replaces values in the raw text of a theme file
  theme_art/
    worlds.py                worlds, sections, data paths, draw sizes
    color.py svg.py outline.py   color arithmetic, SVG primitives, point lists for shapes
    shading.py               UnitDefs, height_* and lit_* gradients, outlines, bevels
    images.py                one wrapper per kind of picture
    frames.py                Pose, tower_record, enemy_record, effects_record
    texture.py               SeamlessTexture
    ink_bounds.py            where ink lands, computed from the markup
    validation.py            all rules above that need no pixels
    contact_sheet.py chrome.py   preview pages, headless Chrome
    writer.py                merges fragments into the theme files
    polymath/ aftermath/ chrithmath/
      palette.py towers.py enemies.py ground.py sites.py bases.py effects.py region_maps.py menu.py
```

Only the Python standard library is used. Previews need `/usr/bin/google-chrome`.

```
cd src/render/themes/scripts
python3 generate_theme_art.py aftermath --only towers --preview               PNG files, no data written
python3 generate_theme_art.py aftermath --only towers --preview --unit basic  one tower, faster
python3 generate_theme_art.py aftermath --only towers                         writes the theme file
python3 generate_theme_art.py                                                 writes everything
```

- `--data-folder PATH` reads and writes copies of the theme files. `--preview-folder PATH` moves the PNG files.
- Preview files go to `tmp/art/<world>/<section>/`: `sheet-*` (24, 32, 60 and 160 pixels on all path and terrain colors),
  `rotation-*` (eight headings), `frames-*`, `old-new-*` (same zoom, old art from commit `5bb0e69`) and `blind-*` (the same
  rows with the sides swapped at random). Ground, bases, effects, maps and menus have pages of their own.
- Broken rules are printed as `PROBLEM`. A preview still renders then. The writer writes nothing.

**A section module** has one function, `build()`, that returns a part of the theme JSON, or `None` while it has no art. It
may name only the units that are drawn; everything else in the file keeps its bytes.

| Module | `build()` returns |
|---|---|
| `towers` | `{"towers": {"basic": tower_record(...)}}` |
| `enemies` | `{"enemies": {"minion": enemy_record(...)}}` |
| `ground` | `{"regions": [{"id": 0, "ground": {...}}]}` |
| `bases` | `{"regions": [{"id": 0, "base": base_image(...)}]}` |
| `region_maps` | `{"regions": [{"id": 0, "mapImage": map_image(...)}]}` |
| `sites` | `{"sites": {"buildings": {...}, "caches": {...}, "supplyDrop": tile_image(...)}, "spawns": {...}}` |
| `effects` | `{"effects": effects_record(...)}` |
| `menu` | `{"menuBackground": menu_image(...)}` |

A tower in short:

```python
def pipe_gun() -> dict[str, Any]:
    defs = UnitDefs("aftermath", "basic")
    corners = regular_polygon((18, 18), 16, 8, 22.5)
    plate = defs.lit_plate("plate", palette.STEEL, (2, 2), (32, 32))
    mount = edged_outline(corners, plate, palette.INK, palette.MOUNT_EDGE, edge_width=palette.MOUNT_EDGE_WIDTH)

    copper = defs.height_barrel("pipe", palette.COPPER, 3)
    hopper = defs.shape("hopper", edged_ellipse((-6, 0), 7, 7, defs.height_dome("dome", palette.RUST, (-6, 0), 7),
                                                palette.INK, palette.RUST.light))

    def turret(state: str) -> str:
        recoil = {"rest": 0, "discharge": -3, "settle": -1}[state]
        flash = svg.circle(13, 0, 2.4, palette.HAZARD) if state == "discharge" else ""
        barrel = edged_rect((-4 + recoil, -3), (18, 6), copper, palette.INK, palette.COPPER.light, 1)
        return flash + barrel + svg.use(hopper)

    shot = edged_ellipse((0, 0), 12, 12, palette.HAZARD, palette.INK, "#fff", 2.4, 1.6)
    return tower_record(defs, palette.TOWER_COLORS["basic"], mount, turret, shot)
```

**Rules for several people or agents at once**

- One person edits one section module of one world. Shared modules and palettes stay as they are. A new helper goes into the
  own module.
- Drawing uses only `--preview`. One person per step runs the writer, the tests and the commit, because the sections of a
  world share one theme file.
- Random shapes come from `seeded_random(...)`, so every run gives the same bytes.

After writing: a second run reports `unchanged`, `npx biome check src/render/themes/data` passes, and
`npx vitest run tests/unit/map-theme.test.ts` passes.

## The gate

Every sprite passes two checks before it ships. A sprite gets at most three rounds. After that its best version ships and
is named in the report.

**Measured,** on renders at 24, 32 and 60 pixels. `tmp/art-tools/measure.py <world> [--section towers|enemies|ground]
[--unit ids]` prints a table with pass or FAIL. It needs numpy and PIL and is not part of the repository.

- Ink covers 35 to 80% of the box, and nothing is cut off at the edge of the box.
- The median brightness of a ground enemy reaches at least 3:1 on every path of its world.
- Two units of a set overlap by at most 0.80 in silhouette, or differ clearly in color.
- The halves on both sides of the X axis are equally bright, within 3%.
- Walk frames differ, and the step from the last to the first is no larger than the others.
- Ground textures show no edge, and the surfaces as drawn still get darker with height, path darkest.

**Judged,** by two reviewers who see only the pictures. Each scores 1 to 5, and every score is at least 4: it reads as its
concept, it is seen strictly from above at all eight headings, its shading, it is clear at 24 to 32 pixels, it fits its
world. Both also prefer the new version on the `blind-*` page.

## Ids the renderers create

| Picture | Id |
|---|---|
| Tower mount, turret frame, picture in the build bar | `tower-basic-mount`, `tower-basic-f0`, `tower-basic-portrait` |
| Enemy walking and attack frame | `enemy-minion-f0`, `enemy-minion-attack-f0` |
| Spawn | `spawn-closed`, `spawn-open`, `spawn-transition` |
| Sites | `site-building-armory`, `site-cache-sealed`, `site-supply-drop` |
| Ground texture and decoration of region 0 | `ground-r0-path`, `ground-r0-tone`, `ground-r0-path-decoration-0` |

Art ids start with the world folder name, so they never meet these.

## Adding a world

1. Create the theme file in `data/` with `id`, `label`, all fields above, and `maps` if the world has its own levels.
   Every `mapLayout` has the 12 level nodes, the 4 progressive nodes (levels 1, 5, 9, 12) and 15 connections. Its
   `viewBox` matches the `mapImage`.
2. Create the menu file, one JSON object with only `menuBackground`.
3. In `index.ts` add an entry to `MAP_THEME_MANIFEST` and call `registerThemeLoader` and `registerMenuBackgroundLoader`.
4. Add the world to `WORLDS` in `scripts/theme_art/worlds.py` and create its folder with the nine modules.
5. Draw, measure and judge as above, then write the files.
6. Start a map in each region. Check ground, towers, a mixed wave, build mode, sites with and without power, and the same
   with `?renderer=svg`.
