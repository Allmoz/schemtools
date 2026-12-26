from functools import cache
from pathlib import Path
from re import compile as compile_regex
from typing import Tuple, Set, Optional

from PIL import Image

import config
from schematic import Schematic
from ui import ok, Log, err


def from_top(schematic: Schematic, file: Path) -> Tuple[Optional[Set[str]], Log]:
    log = []

    missing = set()

    try:
        color_map_entries, extra_logs = config.load_map_colors(file)
        log.extend(extra_logs)
        if not color_map_entries:
            return None, log
        log.append(ok(f'"{file.name}" color map loaded'))
    except IOError:
        return None, [err(f'"{file}" color map could not be loaded')]
    try:
        transparent_map_entries, extra_logs = config.load_map_transparent()
        log.extend(extra_logs)
    except IOError:
        return None, [err('"map_transparent.csv" could not be loaded')]

    color_expressions = [(compile_regex(find), color) for find, color in color_map_entries]
    transparent_expressions = [compile_regex(find) for find in transparent_map_entries]

    @cache
    def id_to_color(b_id: str) -> Optional[Tuple[int, int, int]]:
        if any(reg.search(b_id) for reg in transparent_expressions):
            return None
        for reg, color in color_expressions:
            if reg.search(b_id):
                return color
        missing.add(b_id)
        return None

    @cache
    def state_to_color(state: int) -> Optional[Tuple[int, int, int]]:
        return id_to_color(schematic.palette[state]['Name'].value)

    blocks = sorted(schematic.blocks, key=lambda b: b['pos'][1].value)  # y
    pixels = (img := Image.new('RGB', (schematic.x, schematic.z), 'black')).load()
    for b in blocks:
        color = state_to_color(b['state'].value)
        if color is not None:
            pixels[b['pos'][0].value, b['pos'][2].value] = color

    file_path = schematic.suffix_path('.png')

    try:
        img.save(file_path)
        log.append(ok(f'{file_path} saved, {img.width}x{img.height} pixels'))
    except OSError:
        return None, [err(f'file "{file_path}" could not be written')]
    return missing, log
