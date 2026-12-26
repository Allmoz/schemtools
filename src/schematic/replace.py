from collections import defaultdict
from pathlib import Path
from random import random
from re import compile as compile_regex
from typing import Tuple, List, Dict, Set, Optional

from nbt.nbt import TAG_String, TAG_Compound

import config
from schematic import Schematic
from ui import ok, Log, err


def blocks_types(schematic: Schematic, file: Path) -> Tuple[Optional[int], Log]:
    log = []

    amount = 0

    try:
        replacements, extra_logs = config.load_replacements(file)
        log.extend(extra_logs)
        if not replacements:
            return None, log
        log.append(ok(f'"{file.name}" replacements loaded'))
    except IOError:
        return None, [err(f'"{file}" replacements could not be loaded')]

    expressions = [(compile_regex(find), replace, chance) for find, replace, chance in replacements if chance > 0.0]

    non: Set[int] = set()
    fully: Set[int] = set()
    partial: Dict[int, List[Tuple[int, float]]] = defaultdict(list)

    block_ids = config.cached_item_holders_ids()

    for b in schematic.blocks:
        s = b['state'].value
        if (s in non) or (s in fully):
            continue

        if s in partial:
            for new_id, chance in partial[s]:
                if random() < chance:
                    b['state'].value = new_id
                    amount += 1
                    break
            continue

        b_id = schematic.palette[s]['Name'].value
        if b_id in block_ids:
            for reg, replace, chance in expressions:
                if reg.search(b['nbt']['Item']['id'].value) and random() < chance:
                    b['nbt']['Item']['id'].value = reg.sub(replace, b['nbt']['Item']['id'].value)
                    b['nbt']['Material']['Name'].value = reg.sub(replace, b['nbt']['Material']['Name'].value)
                    amount += 1
                    break
            continue

        b_p = schematic.palette[s]
        for reg, replace, chance in expressions:
            if reg.search(b_id):
                if s in partial or (0.0 <= chance < 1.0):
                    (p := TAG_Compound()).update(b_p)
                    p['Name'] = TAG_String()
                    p['Name'].value = reg.sub(replace, b_id)
                    schematic.palette.append(p)
                    new_id = len(schematic.palette) - 1
                    partial[s].append((new_id, chance))
                elif chance >= 1.0:
                    b_p['Name'].value = reg.sub(replace, b_id)
                    fully.add(s)
                    amount += [c['state'].value for c in schematic.blocks].count(s)
                    break
        else:
            if s in partial:
                for new_id, chance in partial[s]:
                    if random() < chance:
                        b['state'].value = new_id
                        amount += 1
                        break
            else:
                non.add(s)

    return amount, log + schematic.save(Path(''), '_replaced')
