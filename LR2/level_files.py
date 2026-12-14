import json
from datetime import datetime
from pathlib import Path

from constants import COLUMNS, ROWS
from maze import Level, Point

PROJECT_DIR = Path(__file__).resolve().parent
LEVEL_PATH = PROJECT_DIR / "light_maze.json"
LOG_PATH = PROJECT_DIR / "maze_analytics.log"


def coordinates(value: object, label: str) -> Point:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{label}: ожидается пара координат [x, y].")
    x, y = value
    if type(x) is not int or type(y) is not int:
        raise ValueError(f"{label}: координаты должны быть целыми числами.")
    return x, y


def parse_level(data: object) -> Level:
    if not isinstance(data, dict):
        raise ValueError("Корень JSON должен быть объектом.")
    grid = data.get("grid")
    if not isinstance(grid, list) or len(grid) != ROWS:
        raise ValueError(f"Матрица grid должна содержать {ROWS} строк.")
    for row in grid:
        if not isinstance(row, str) or len(row) != COLUMNS or set(row) - {".", "#"}:
            raise ValueError(f"В каждой строке grid должно быть {COLUMNS} символов: . или #.")

    start = coordinates(data.get("start"), "Старт")
    finish = coordinates(data.get("finish"), "Финиш")
    geometry = Level(tuple(grid), start, finish, ())
    if start == finish or not geometry.free_tile(start) or not geometry.free_tile(finish):
        raise ValueError("Старт и финиш должны быть на разных свободных клетках.")

    raw_routes = data.get("routes")
    if not isinstance(raw_routes, list) or not raw_routes:
        raise ValueError("Нужен непустой список траекторий routes.")
    routes = []
    used = {start, finish}
    for number, raw_route in enumerate(raw_routes, start=1):
        label = f"Траектория {number}"
        if not isinstance(raw_route, list) or len(raw_route) < 2:
            raise ValueError(f"{label}: укажи минимум две клетки.")
        route = tuple(coordinates(value, label) for value in raw_route)
        for cell in route:
            if cell in used or not geometry.free_tile(cell):
                raise ValueError(f"{label}: клетка {cell} занята или находится вне карты.")
            used.add(cell)
        for first, second in zip(route, route[1:]):
            distance = abs(first[0] - second[0]) + abs(first[1] - second[1])
            if distance != 1:
                raise ValueError(f"{label}: соседние точки должны иметь общую сторону.")
        routes.append(route)

    level = Level(tuple(grid), start, finish, tuple(routes))
    if not level.reachable():
        raise ValueError("В начальной расстановке нет прохода от старта к финишу.")
    return level


def load_level(path: Path = LEVEL_PATH) -> Level:
    try:
        with path.open(encoding="utf-8") as source:
            data = json.load(source)
    except FileNotFoundError as error:
        raise ValueError("Не найден light_maze.json рядом с main.py.") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Ошибка JSON в строке {error.lineno}, столбец {error.colno}.") from error
    except (OSError, UnicodeError) as error:
        raise ValueError("Не удалось прочитать light_maze.json в кодировке UTF-8.") from error
    return parse_level(data)


def save_result(seconds: float, blocks: int, path: Path = LOG_PATH) -> None:
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    with path.open("a", encoding="utf-8") as log:
        log.write(f"{timestamp} | time_seconds={seconds:.2f} | dynamic_blocks={blocks}\n")
