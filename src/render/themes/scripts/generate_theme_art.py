#!/usr/bin/env python3
"""Draws the theme art and writes it into the theme files. MapThemeHowTo.md explains the rules.

  generate_theme_art.py                                writes every world
  generate_theme_art.py aftermath --only towers        writes one section
  generate_theme_art.py aftermath --only towers --preview [--unit basic,ice]
                                                       renders PNG files to tmp/art/, writes no data
  generate_theme_art.py aftermath --scene 0           renders a game scene in region 0 at three zooms
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from theme_art import worlds
from theme_art.budgets import size_lines
from theme_art.chrome import render_pages
from theme_art.contact_sheet import section_pages
from theme_art.scene import scene_pages
from theme_art.validation import fragment_problems, palette_problems
from theme_art.writer import (ArtRejected, build_fragments, build_surroundings, merged_theme_text,
                              write_fragments)


def comma_list(allowed: tuple[str, ...]):
    def parse(text: str) -> tuple[str, ...]:
        names = tuple(name for name in text.split(",") if name)
        unknown = [name for name in names if name not in allowed]
        if unknown:
            raise argparse.ArgumentTypeError(f"{', '.join(unknown)} not in {', '.join(allowed)}")
        return names

    return parse


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("world", nargs="?", choices=tuple(worlds.WORLDS), help="all worlds when left out")
    parser.add_argument("--only", type=comma_list(worlds.SECTIONS), default=worlds.SECTIONS,
                        help=f"comma-separated sections: {', '.join(worlds.SECTIONS)}")
    unit_names = (*worlds.tower_names(), *worlds.enemy_draw_sizes())
    parser.add_argument("--unit", type=comma_list(unit_names), default=(),
                        help="comma-separated tower or enemy ids, for a faster preview")
    parser.add_argument("--preview", action="store_true", help="render PNG files, write no data")
    parser.add_argument("--scene", type=int, choices=range(worlds.REGION_COUNT), metavar="REGION",
                        help="render towers, enemies and sites on a map of region 0 to 2, write no data")
    parser.add_argument("--data-folder", type=Path, default=worlds.DATA_FOLDER,
                        help="where the theme files are, for example a copy under tmp/")
    parser.add_argument("--preview-folder", type=Path, default=worlds.PREVIEW_FOLDER)
    return parser.parse_args(arguments)


def report(problems: list[str]) -> None:
    for problem in problems:
        print(f"PROBLEM {problem}", file=sys.stderr, flush=True)


def preview_world(world: worlds.World, options: argparse.Namespace) -> bool:
    fragments = build_fragments(world, options.only, frozenset(options.unit))
    problems = palette_problems(world)
    for section, fragment in fragments.items():
        problems += fragment_problems(world, section, fragment)
        print("\n".join(size_lines(fragment)))
    # Before anything is drawn, because a badly broken fragment stops the drawing.
    report(problems)
    raw_text = (options.data_folder / world.theme_file).read_text(encoding="utf-8")
    pages = []
    # The sentries on a base are towers, so its preview shows the newest turrets too.
    towers = build_surroundings(world, ("towers",)) if "bases" in fragments else {}
    theme = json.loads(merged_theme_text(raw_text, {**towers, **fragments}))
    for section, fragment in fragments.items():
        output_folder = options.preview_folder / world.folder / section
        pages += section_pages(world, section, fragment, theme, output_folder)
    for path in render_pages(pages):
        print(path)
    if not fragments:
        print(f"{world.folder}: no art yet in {', '.join(options.only)}")
    return not problems


def render_scene(world: worlds.World, options: argparse.Namespace) -> bool:
    output_folder = options.preview_folder / world.folder / "scene"
    for path in render_pages(scene_pages(world, options.scene, output_folder)):
        print(path)
    return True


def write_world(world: worlds.World, options: argparse.Namespace) -> bool:
    fragments = build_fragments(world, options.only, frozenset(options.unit))
    if not fragments:
        print(f"{world.folder}: no art yet in {', '.join(options.only)}")
        return True
    problems = palette_problems(world)
    if not problems:
        try:
            print("\n".join(write_fragments(world, fragments, options.data_folder)))
        except ArtRejected as rejected:
            problems = rejected.problems
    report(problems)
    return not problems


def main(arguments: list[str]) -> int:
    options = parse_arguments(arguments)
    selected = [worlds.WORLDS[options.world]] if options.world else list(worlds.WORLDS.values())
    handle_world = write_world
    if options.scene is not None:
        handle_world = render_scene
    elif options.preview:
        handle_world = preview_world
    # A list, so that a problem in one world does not keep the others from being handled.
    return 0 if all([handle_world(world, options) for world in selected]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
