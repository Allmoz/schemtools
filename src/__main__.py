import os
import shutil
import sys
import traceback
from pathlib import Path
from typing import Optional, Tuple

import config
import ui
from common import REPLACEMENTS_PATH, MAP_COLORS_PATH, CONFIG_PATH
from schematic import Schematic, bom, replace, split, tile, image
from ui import request_file, ok, err, Log


# Menus
def menu_image(schematic: Schematic, context: str = '') -> Log:
    log = []
    path = Path(CONFIG_PATH) / Path(MAP_COLORS_PATH)

    file_data = {
        'title': 'Select Color Map',
        'content': ['Select the color map file you wish to use'],
        'log': [],
        'path': Path(path),
        'pattern': '*.csv'
    }

    empty, file = request_file(**file_data)
    if empty:
        log.append(err(f'no color map file found in {path}'))
        log.extend(config.create_default_map_colors(path))
        return log
    elif not file:
        return []

    missing, extra_log = image.from_top(schematic, file)
    log.extend(extra_log)
    if missing is None:
        return log

    option = -1
    while option != 0:
        menu_data = {
            'title': context + ' > ' + 'Image',
            'content': [f'Missing color for "{m}"' for m in missing],
            'options': [],
            'log': log,
            'cancel': 'Return',
        }
        option = ui.request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))

    return []


def menu_delete_folder(folder_path: Path, context: str = '') -> Log:
    log = []

    option = -1
    while option != 0:
        match option:
            case 1:
                return []

        menu_data = {
            'title': context + ' > ' + 'Delete Folder',
            'content': [f'folder "{folder_path}" already exists',
                        'do you want to delete it with all its content?'],
            'options': ['Yes'],
            'log': log,
            'cancel': 'No',
        }
        option = ui.request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))

    return [err(f'deletion of folder "{folder_path}" was canceled')]


def menu_palette(schematic: Schematic, context: str = '') -> Log:
    log = []

    palette = schematic.item_palette
    n_width, c_width = list(map(max, zip(*[(len(n), len(str(c))) for n, c in palette])))

    option = -1
    while option != 0:
        match option:
            case 1:
                extra_log = bom.write(schematic)
                log.extend(extra_log)
            case 2:
                extra_log = bom.write_formatted(schematic)
                log.extend(extra_log)
            case 3:
                extra_log = menu_image(schematic, context)
                log.extend(extra_log)

        menu_data = {
            'title': context + ' > ' + 'Item Palette',
            'content': [f'{n:<{n_width}} │ {c:>{c_width}}' for n, c in palette],
            'options': ['Save Raw BOM', 'Save Formatted BOM', 'Make Image'],
            'log': log,
            'cancel': 'Return',
        }
        option = ui.request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))

    return []


def menu_replace(schematic: Schematic) -> Log:
    log = []
    path = Path(CONFIG_PATH) / Path(REPLACEMENTS_PATH)

    file_data = {
        'title': 'Select Replacement',
        'content': ['Select the replacement file you wish to use'],
        'log': [],
        'path': Path(path),
        'pattern': '*.csv'
    }

    empty, file = request_file(**file_data)
    if empty:
        log.append(err(f'no replacements file found in {path}'))
        log.extend(config.create_default_replacements(path))
        return log
    elif not file:
        return []

    replaced_schematic, extra_log = schematic.full_copy()
    log.extend(extra_log)
    if replaced_schematic is None:
        return log

    amount, extra_log = replace.blocks_types(replaced_schematic, file)
    log.extend(extra_log)
    if amount is None:
        return log

    option = -1
    while option != 0:
        match option:
            case 1:
                log.extend(menu_palette(replaced_schematic, 'Replaced'))

        menu_data = {
            'title': 'Replaced Schematic',
            'content': [f'name: {replaced_schematic.filename} ({replaced_schematic.file_size} kb)',
                        f'size: {replaced_schematic.total_items} items '
                        f'({replaced_schematic.x}, {replaced_schematic.y}, {replaced_schematic.z})',
                        f'{amount} items replaced'],
            'options': ['Block Palette'],
            'log': log,
            'cancel': 'Return',
        }
        option = ui.request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))

    return []


def menu_split(schematic: Schematic) -> Log:
    log = []

    folder_path: Path = schematic.split_path
    try:
        if folder_path.exists():
            log.extend(menu_delete_folder(folder_path, 'Split'))
            if not log:
                shutil.rmtree(folder_path)
                log.append(ok(f'"{folder_path}" and its content was deleted'))
            else:
                return log
        folder_path.mkdir(parents=True, exist_ok=True)
    except IOError:
        return [err(f'folder "{folder_path}" could not be created')]

    option = -1
    while option != 0:
        match option:
            case 1:
                end = schematic.total_blocks
                amount = ui.request_number('the amount of blocks per schematic', 1, end)
                return split.by_amount(schematic, amount)
            case 2:
                end = schematic.block_palette[0][1]  # top 1 count
                minimum = ui.request_number('the minimal amount of blocks per schematic', 1, end)
                return split.by_type(schematic, minimum)
            case 3:
                end = schematic.y
                layers = ui.request_number('the amount of layers per schematic', 1, end)
                return split.by_layers(schematic, layers)
            case 4:
                end = schematic.total_blocks
                amount = ui.request_number('the amount of blocks per schematic', 1, end)
                return split.by_amount(schematic, amount, True)
            case 5:
                end = schematic.y
                layers = ui.request_number('the amount of layers per schematic', 1, end)
                return split.by_layers(schematic, layers, True)
            case 6:
                end = max(schematic.x, schematic.z)
                amount = ui.request_number('the amount of horizontal blocks per schematic', 1, end)
                return split.horizontal(schematic, amount)

        menu_data = {
            'title': 'Split Schematic',
            'content': [f'name: {schematic.filename} ({schematic.file_size} kb)',
                        f'size: {schematic.total_items} items '
                        f'({schematic.x}, {schematic.y}, {schematic.z})'],
            'options': [
                'by Block Amount',
                'by Block Type',
                'by Layer Amount',
                'by Amount, Negative',
                'by Layer Amount, Negative',
                'by Horizontal Length',
            ],
            'log': log,
            'cancel': 'Return',
        }
        option = ui.request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))

    return []


def menu_tile(schematic: Schematic) -> Log:
    log = []

    tiled_schematic, extra_log = schematic.full_copy()
    log.extend(extra_log)
    if tiled_schematic is None:
        return log

    modifier = ''
    axis = [False, False, False]
    directions = ''
    repetitions = 1
    instances = 1

    option = -1
    while option != 0:
        match option:
            case 1:
                if repetitions <= 1 or directions == '':
                    log.extend([err(f'{repetitions} times in "{directions}" is not a valid configuration')])
                else:
                    log.extend(tile.three_axis(tiled_schematic, directions, repetitions))
                    modifier += f'_{repetitions}{directions}'
                    instances *= repetitions
                    axis = [False, False, False]
                    repetitions = 1

            case 2:
                repetitions = ui.request_number('the amount of repetitions', 1)
            case 3:
                axis[0] = not axis[0]
            case 4:
                axis[1] = not axis[1]
            case 5:
                axis[2] = not axis[2]
            case 6:
                log.extend(menu_palette(tiled_schematic, 'Tiled'))
            case 7:
                return tiled_schematic.save(Path(''), f'_tiled{modifier}')

        directions = ''.join([c for c, b in zip('xyz', axis) if b])

        menu_data = {
            'title': 'Tile Schematic',
            'content': [
                f'name: {tiled_schematic.filename} ({tiled_schematic.file_size} kb)',
                f'size: {tiled_schematic.total_items} items '
                f'({tiled_schematic.x}, {tiled_schematic.y}, {tiled_schematic.z})',
                f'modifier: {modifier}',
                f'instances: {instances}',
            ],
            'options': [
                f'Tile Schematic {repetitions} times in "{directions}"',
                'Set Amount of Repetitions',
                f'{'Unset' if axis[0] else 'Set'} X Axis',
                f'{'Unset' if axis[1] else 'Set'} Y Axis',
                f'{'Unset' if axis[2] else 'Set'} Z Axis',
                'Block Palette',
                'Save Schematic',
            ],
            'log': log,
        }
        option = ui.request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))

    return []


def menu_load_schematic(schematic: Optional[Schematic]) -> Tuple[Optional[Schematic], Log]:
    file_data = {
        'title': 'Load Schematic',
        'content': ['Select the schematic file you wish to load'],
        'log': [],
        'path': Path(''),
        'pattern': '*.nbt'
    }

    empty, file = request_file(**file_data)
    if empty:
        return schematic, [err('no schematic found')]
    elif file:
        try:
            return Schematic(file), [ok(f'"{file.name}" loaded')]
        except IOError:
            return schematic, [err(f'"{file}" could not be loaded')]
    return schematic, []


def menu_main() -> int:
    log = []

    schematic: Optional[Schematic] = None

    option = -1
    while option != 0:
        match option:
            case 1:
                schematic, extra_log = menu_load_schematic(schematic)
                log.extend(extra_log)
            case 2:
                if schematic is not None:
                    log.extend(menu_palette(schematic, 'Main'))
            case 3:
                if schematic is not None:
                    log.extend(menu_replace(schematic))
            case 4:
                if schematic is not None:
                    log.extend(menu_split(schematic))
            case 5:
                if schematic is not None:
                    log.extend(menu_tile(schematic))

        if schematic is None:
            options = ['Load Schematic']
            content = [
                'Schematics need to be placed in the',
                'same folder as the script.',
            ]
        else:
            options = [
                'Load Schematic',
                'Block Palette',
                'Replace Blocks',
                'Split Schematic',
                'Tile Schematic',
            ]
            content = [
                f'name: {schematic.filename} ({schematic.file_size} kb)',
                f'size: {schematic.total_items} items '
                f'({schematic.x}, {schematic.y}, {schematic.z})',
            ]

        menu_data = {
            'title': 'Main Menu',
            'content': content,
            'options': options,
            'log': log,
            'cancel': 'Exit',
        }
        option = ui.request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))

    return 0


if __name__ == '__main__':
    try:
        os.chdir(Path(__file__).resolve().parent.parent)
        if os.name == 'nt':
            os.system('')
        config.cached_item_holders_ids()
        config.cached_air_placeholders_ids()
        sys.exit(menu_main())
    except Exception:
        traceback.print_exc()
        input('press enter to exit')
