
from nbt.nbt import TAG_Compound, TAG_List, TAG_Int, TAG_Double

from schematic import Schematic
from ui import Log


def three_axis(schematic: Schematic, directions: str, repetitions: int) -> Log:
    xyz = tuple([schematic['size'][i].value if c in directions else 0 for i, c in enumerate('xyz')])

    if repetitions < 2 or sum(xyz) == 0:
        return []

    additional_blocks = []
    additional_entities = []

    for r in range(1, repetitions):
        for block in schematic.blocks:
            (b := TAG_Compound()).update(block)
            b['pos'] = TAG_List(TAG_Int())
            b['pos'].extend([TAG_Int(tag.value + r * xyz[i]) for i, tag in enumerate(block['pos'])])
            additional_blocks.append(b)

        for entity in schematic.entities:
            (e := TAG_Compound()).update(entity)
            e['pos'] = TAG_List(TAG_Double())
            e['pos'].extend([TAG_Double(tag.value + r * xyz[i]) for i, tag in enumerate(entity['pos'])])
            e['blockPos'] = TAG_List(TAG_Int())
            e['blockPos'].extend([TAG_Int(tag.value + r * xyz[i]) for i, tag in enumerate(entity['blockPos'])])
            additional_entities.append(e)

    schematic.blocks.extend(additional_blocks)
    schematic.entities.extend(additional_entities)

    for i in range(3):
        if xyz[i]:
            schematic['size'][i].value *= repetitions

    return []