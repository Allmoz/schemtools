from collections import defaultdict
from pathlib import Path
from typing import List, Tuple, Self

from nbt.nbt import NBTFile, TAG_Compound, TAG_List

import config
from ui import ok, err, Log

type Block = TAG_Compound
type Entity = TAG_Compound
type State  = TAG_Compound
type BlockList = TAG_List[Block]
type EntityList = TAG_List[Entity]
type StateList = TAG_List[State]


class Schematic(NBTFile):

    def __init__(self, file_path: Path) -> None:
        super().__init__(str(file_path))
        self.file_path: Path = file_path

    @property
    def x(self) -> int:
        return self['size'][0].value


    @x.setter
    def x(self, value: int) -> None:
        self['size'][0].value = value


    @property
    def y(self) -> int:
        return self['size'][1].value


    @y.setter
    def y(self, value: int) -> None:
        self['size'][1].value = value


    @property
    def z(self) -> int:
        return self['size'][2].value


    @z.setter
    def z(self, value: int) -> None:
        self['size'][2].value = value


    @property
    def blocks(self) -> BlockList:
        return self['blocks']


    @blocks.setter
    def blocks(self, value: BlockList) -> None:
        self['blocks'] = value


    @property
    def entities(self) -> EntityList:
        return self['entities']


    @entities.setter
    def entities(self, value: EntityList) -> None:
        self['entities'] = value


    @property
    def palette(self) -> StateList:
        return self['palette']


    @palette.setter
    def palette(self, value: StateList) -> None:
        self['palette'] = value


    @property
    def file_size(self) -> int:
        return self.file_path.stat().st_size // 1024


    def suffix_path(self, suffix: str, sub_path: Path = Path('')) -> Path:
        return self.file_path.parent / sub_path / (self.file_path.stem + suffix)


    @property
    def split_path(self) -> Path:
        return self.suffix_path('_split')


    @property
    def total_blocks(self) -> int:
        return len(self.blocks)


    @property
    def total_items(self) -> int:
        return sum([c for _, c in self.item_palette])


    def get_block_id(self, block: Block) -> str:
        return self.palette[block['state'].value]['Name'].value


    @property
    def block_palette(self) -> List[Tuple[str, int]]:
        block_id_count = defaultdict(int)

        for block in self.blocks:
            block_id = self.get_block_id(block)
            block_id_count[block_id] += 1

        return sorted([(n, c) for n, c in block_id_count.items()], key=lambda b: (-b[1], b[0]))


    @property
    def item_palette(self) -> List[Tuple[str, int]]:
        block_id_count = defaultdict(int)

        item_holders_ids = config.cached_item_holders_ids()

        for block in self.blocks:
            block_id = self.get_block_id(block)
            block_id_count[block_id] += 1
            if block_id in item_holders_ids:
                content_block_id = block['nbt']['Item']['id'].value
                block_id_count[content_block_id] += 1

        return sorted([(n, c) for n, c in block_id_count.items()], key=lambda b: (-b[1], b[0]))


    def full_copy(self) -> Tuple[Self | None, Log]:
        try:
            return Schematic(self.file_path), []
        except IOError:
            return None, [err(f'file "{self.filename}" could not be loaded')]


    def empty_copy(self) -> Tuple[Self | None, Log]:
        copy, log = self.full_copy()

        if copy is not None:
            copy.blocks.clear()
            copy.entities.clear()

        return copy, log


    def save(self, folder: Path = Path(''), modifier: str = '') -> Log:
        file_path = self.suffix_path(modifier + '.nbt', folder)

        try:
            self.write_file(str(file_path))
        except IOError:
            return [err(f'folder or file "{file_path}" could not be written')]

        self.file_path = file_path
        return [ok(f'"{file_path}" saved, {self.total_blocks} blocks')]
