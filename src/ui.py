import os
from pathlib import Path
from re import compile as compile_regex
from typing import List, Tuple

from common import VERSION

type Log = List[str]


def ok(text: str) -> str:
    return f'[\033[92m\u2713\033[0m] {text}'


def err(text: str) -> str:
    return f'[\033[91m\u2717\033[0m] {text}'


def request_number(title: str, start: int = 0, end: int = 100) -> int:
    request = f'Enter {title}, from {start} to {end}: '

    while not ((number := input(request)).strip().isdigit() and (start <= (number := int(number)) <= end)):
        print(err(f'{number} is not valid'))

    return number


def request_text(title: str, regex_pattern: str) -> str:
    regex = compile_regex(regex_pattern)
    question = f'Enter {title}: '

    while not regex.match(text := input(question)):
        print(err(f'"{text}" is not valid'))

    return text


def request_option(title: str, options: List[str], content: List[str], log: Log, cancel: str = 'Cancel') -> int:
    os.system('cls') if os.name == 'nt' else os.system('clear')

    width = max([len(max([title] + options + content, key=len)) + 2, 50])
    o_width = str(len(str(len(options))))

    print()
    print(*log, sep='\n')

    print(f'╔{'':═^{width}}╗')
    print(f'║{f' {title} {f'SchemTools {VERSION}':>{width - len(title) - 3}} '}║')
    print(f'╠{'':═^{width}}╣')

    if content:
        print(*[f'║ {c:<{width - 1}}║' for c in content], sep='\n')
        print(f'╠{'':═^{width}}╣')

    if options:
        print(*[f'║{f' [{i + 1:{o_width}}] {t}':<{width}}║' for i, t in enumerate(options)], sep='\n')
    print(f'║{f' [{0:{o_width}}] {cancel}':<{width}}║')

    print(f'╚{'':═^{width}}╝')

    request = f'Enter the number of an option, from 0 to {len(options)}: '
    while not (option := input(request).strip()).isdigit() or (option := int(option)) > len(options):
        return -1

    return option


def request_file(title: str, content: List[str], log: Log, path: Path, pattern: str) -> Tuple[bool, Path | None]:
    option = -1
    while option != 0:
        file_list = [x for x in path.glob(pattern) if x.is_file()]

        if not file_list:
            return True, None

        menu_data = {
            'title': title,
            'content': content,
            'options': [f.name for f in file_list],
            'log': log,
            'cancel': 'Return',
        }
        option = request_option(**menu_data)
        log.clear()
        if option == -1:
            log.append(err('option is not valid'))
        elif option != 0:
            return False, file_list[option - 1]
    return False, None
