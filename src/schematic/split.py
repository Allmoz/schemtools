import math
from collections import defaultdict
from re import compile as compile_regex
from typing import List, Set, Dict

from nbt.nbt import TAG_List

import config
from schematic import Schematic, BlockList
from ui import Log


def __exclude_blocks_by_ids(schematic: Schematic, blocks: BlockList, ids: Set[str]) -> BlockList:
    (result := TAG_List()).extend([b for b in blocks if schematic.get_block_id(b) not in ids])
    return result


def __negative_groups(schematic: Schematic, blocks_groups: List[BlockList], ids: Set[str]) -> List[BlockList]:
    result = list()

    for ng in blocks_groups:
        block_list = TAG_List()
        for g in blocks_groups:
            block_list.extend(__exclude_blocks_by_ids(schematic, g, ids) if g is ng else g)
        result.append(block_list)

    return result


def by_amount(schematic: Schematic, amount: int, is_negative: bool = False) -> Log:
    log = []

    blocks_groups = []
    for i in range(0, schematic.total_blocks, amount):
        (block_list := TAG_List()).extend(schematic.blocks[i:i + amount])
        blocks_groups.append(block_list)

    if is_negative:
        blocks_groups = __negative_groups(schematic, blocks_groups, config.cached_air_placeholders_ids())

    for i, blocks in enumerate(blocks_groups):
        split, extra_log = schematic.empty_copy()
        log.extend(extra_log)
        if split is None:
            return log
        split.blocks.extend(blocks)
        modifier = '_neg' if is_negative else ''
        modifier += f'_set_{i}'
        log.extend(split.save(schematic.split_path, modifier))

    return log


def by_layers(schematic: Schematic, layers_number: int, is_negative: bool = False) -> Log:
    log = []

    n = math.ceil(schematic.y / layers_number)
    groups: Dict[int, BlockList] = defaultdict(TAG_List)
    for b in schematic.blocks:
        groups[b['pos'][1].value // layers_number].append(b)

    blocks_groups = [groups[i] for i in range(0, n)]

    if is_negative:
        blocks_groups = __negative_groups(schematic, blocks_groups, config.cached_air_placeholders_ids())

    layers_groups = [range(0, schematic.y)[i:i + layers_number] for i in range(0, schematic.y, layers_number)]
    for i, layers in enumerate(layers_groups):
        split, extra_log = schematic.empty_copy()
        log.extend(extra_log)
        if split is None:
            return log
        split.blocks.extend(blocks_groups[i])
        modifier = '_neg' if is_negative else ''
        modifier += '_layer' + (f'_{min(layers)}' if len(layers) == 1 else f's_{min(layers)}_to_{max(layers)}')
        log.extend(split.save(schematic.split_path, modifier))

    return log


def by_type(schematic: Schematic, minimum: int) -> Log:
    log = []

    sanitize = compile_regex(r'[^\w_.)( -]')

    for i, (block_id, block_count) in enumerate(schematic.block_palette):
        if block_count < minimum:
            return log
        split, extra_log = schematic.empty_copy()
        log.extend(extra_log)
        if split is None:
            return log
        blocks = [b for b in schematic.blocks if schematic.palette[b['state'].value]['Name'].value == block_id] # id
        split.blocks.extend(blocks)
        modifier = '_' + sanitize.sub('_', block_id)
        log.extend(split.save(schematic.split_path, modifier))

    return log


def horizontal(schematic: Schematic, length: int) -> Log:
    log = []

    schem_copy, extra_log = schematic.full_copy()
    log.extend(extra_log)
    if schem_copy is None:
        return log

    for i in range(0, schem_copy.x, length):
        for j in range(0, schem_copy.z, length):
            split, extra_log = schem_copy.empty_copy()
            log.extend(extra_log)
            if split is None:
                return log
            print(f'Processing chunk \033[96m[x {i}, z {j}]\033[0m', end='\r', flush=True)

            blocks = []
            for b in schem_copy.blocks:
                if i > b['pos'][0].value or b['pos'][0].value >= i + length:  # x
                    continue
                if j > b['pos'][2].value or b['pos'][2].value >= j + length:  # z
                    continue
                b['pos'][0].value -= i  # x
                b['pos'][2].value -= j  # z
                blocks.append(b)

            split.x = min(length, schem_copy.x - i)
            split.z = min(length, schem_copy.z - j)

            split.blocks.extend(blocks)
            modifier = f'_chunk_x_{i}_z_{j}'
            log.extend(split.save(schem_copy.split_path, modifier))

    return log
