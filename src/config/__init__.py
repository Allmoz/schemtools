import csv
from functools import cache
from importlib.resources import files
from pathlib import Path
from typing import List, Set, Tuple

from common import CONFIG_PATH
from ui import Log, err, ok


def __read_csv(path: Path) -> List[List[str]]:
    with path.open(encoding="utf-8") as file:
        lines = [s for line in file if (s := line.strip()) and not s.startswith("#")]
    return [[col.strip() for col in row] for row in csv.reader(lines, delimiter=",", quotechar='"', skipinitialspace=True)]


def __create_default(default_name: str, target: Path) -> Log:
    log: Log = []
    if not target.parent.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        log.append(ok(f"{target.parent.name} folder created"))

    data = files(__package__).joinpath("default", default_name).read_text(encoding="utf-8")
    target.write_text(data, encoding="utf-8")
    log.append(ok(f"{target.name} file created"))
    return log


def __load_id_set(filename: str) -> Tuple[Set[str], Log]:
    path = Path(CONFIG_PATH) / filename
    log = __create_default(filename, path) if not path.exists() else []
    return {row[0] for row in __read_csv(path) if row}, log


@cache
def cached_air_placeholders_ids() -> Set[str]:
    return __load_id_set("air_placeholders.csv")[0]


@cache
def cached_item_holders_ids() -> Set[str]:
    return __load_id_set("item_holders_ids.csv")[0]


def load_map_transparent() -> Tuple[Set[str], Log]:
    return __load_id_set("map_transparent.csv")


def load_map_colors(path: Path) -> Tuple[List[Tuple[str, Tuple[int, int, int]]], Log]:
    color_maps = []
    for row in __read_csv(path):
        if len(row) == 4 and all(v.isdigit() and 0 <= int(v) <= 255 for v in row[1:4]):
            color_maps.append((row[0], (int(row[1]), int(row[2]), int(row[3]))))
            continue
        return [], [err('malformed csv')]
    return color_maps, []


def create_default_map_colors(path: Path) -> Log:
    return __create_default("map_colors.csv", path / "default.csv")


def load_replacements(path: Path) -> Tuple[List[Tuple[str, str, float]], Log]:
    replacements = []
    for row in __read_csv(path):
        if len(row) == 3 and row[2].replace('.', '', 1).isdigit() and 0.0 <= (chance := float(row[2])) <= 1.0:
            replacements.append((row[0], row[1], chance))
            continue
        return [], [err('malformed csv')]
    return replacements, []


def create_default_replacements(path: Path) -> Log:
    return __create_default("replacements.csv", path / "example.csv")
