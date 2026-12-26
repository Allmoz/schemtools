from common import VERSION
from schematic import Schematic
from ui import ok, err, Log


def write(schematic: Schematic) -> Log:
    file_path = schematic.suffix_path('_bom.txt')

    try:
        with open(file_path, 'w', encoding='utf-8') as file:
            file.writelines([f'{block}\t{quantity}\n' for block, quantity in schematic.item_palette])
    except IOError:
        return [err(f'folder or file "{file_path}" could not be written')]

    return [ok(f'saved bill of materials to "{file_path}"')]


def write_formatted(schematic: Schematic) -> Log:
    palette = schematic.item_palette
    n_width, c_width = list(map(max, zip(*([(len(n), len(str(c))) for n, c in palette] + [(30, 4)]))))
    n_width, c_width = n_width + 2, c_width + 2
    width = n_width + c_width + 1
    file_path = schematic.suffix_path('_bom.txt')

    try:
        with open(file_path, 'w', encoding='utf-8') as file:
            lines = [
                f'╔{'':═^{width}}╗',
                f'║{f'Bill of materials SchemTools {VERSION}':^{width}}║',
                f'║{schematic.filename:^{width}}║',
                f'╠{'':═^{width}}╣',
                f'║{f'   File size: {schematic.file_size} kb':<{width}}║',
                f'║{f'   Number of items: {schematic.total_items}':<{width}}║',
                f'╠{'':═^{n_width}}╦{'':═^{c_width}}╣',
                f'║{' Block/Item':<{n_width}}║{'Qty.':^{c_width}}║',
                f'╠{'':═^{n_width}}╬{'':═^{c_width}}╣',
            ]
            lines.extend([f'║ {n:<{n_width-1}}║{c:^{c_width}}║' for n, c in palette])
            lines.append(f'╚{'':═^{n_width}}╩{'':═^{c_width}}╝')
            file.writelines([f'{ln}\n' for ln in lines])
    except IOError:
        return [err(f'folder or file "{file_path}" could not be written')]

    return [ok(f'saved bill of materials to "{file_path}"')]
