import csv
from datetime import datetime
from io import StringIO
import json
from math import isfinite
from pathlib import Path
import re

from config import GAME_LOG, LEVEL_PATH, ROOT

CSV_FIELDS = ["name", "time_seconds", "dynamic_blocks"]
MAX_ROWS = 1000


def result(name: str, seconds: str, blocks: str) -> dict:
    name = name.strip()
    if not 1 <= len(name) <= 50 or any(not char.isprintable() for char in name):
        raise ValueError("Имя должно содержать 1–50 печатных символов.")
    if len(seconds) > 24 or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", seconds):
        raise ValueError("Время указывается числом с точкой.")
    duration = float(seconds)
    if not isfinite(duration) or not 0 < duration <= 86400:
        raise ValueError("Время должно быть больше 0 и не больше 86400 секунд.")
    if not re.fullmatch(r"[0-9]{1,6}", blocks):
        raise ValueError("Блокировки указываются целым неотрицательным числом до 999999.")
    return {"name": name, "time_seconds": duration, "dynamic_blocks": int(blocks)}


def parse_csv(content: bytes) -> list[dict]:
    try:
        reader = csv.DictReader(StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        if reader.fieldnames != CSV_FIELDS:
            raise ValueError("Заголовок CSV должен быть name,time_seconds,dynamic_blocks.")
        rows = []
        for row in reader:
            if len(rows) == MAX_ROWS:
                raise ValueError(f"В файле больше {MAX_ROWS} результатов.")
            if set(row) != set(CSV_FIELDS) or any(value is None for value in row.values()):
                raise ValueError(f"Строка {reader.line_num}: ожидаются ровно три поля.")
            try:
                rows.append(result(*(row[field].strip() for field in CSV_FIELDS)))
            except ValueError as error:
                raise ValueError(f"Строка {reader.line_num}: {error}") from error
    except UnicodeError as error:
        raise ValueError("Сохрани CSV в UTF-8.") from error
    except csv.Error as error:
        raise ValueError("Неверная структура CSV.") from error
    if not rows:
        raise ValueError("В CSV нет результатов.")
    return rows


def read_game_log(path: Path = GAME_LOG) -> list[dict]:
    records = []
    try:
        with path.open(encoding="utf-8") as source:
            for line in source:
                try:
                    stamp, duration, blocks = line.rstrip().split(" | ")
                    datetime.fromisoformat(stamp)
                    if duration.startswith("time_seconds=") and blocks.startswith("dynamic_blocks="):
                        records.append(result("Прохождение ЛР №2", duration.split("=", 1)[1],
                                              blocks.split("=", 1)[1]))
                except ValueError:
                    continue
    except FileNotFoundError:
        return []
    return records


def describe_map() -> str:
    path = LEVEL_PATH if LEVEL_PATH.is_file() else ROOT / "light_maze.json"
    try:
        level = json.loads(path.read_text(encoding="utf-8"))
        return f"Карта: {len(level['grid'][0])}×{len(level['grid'])}, подвижных стен: {len(level['routes'])}."
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        return "Не удалось прочитать карту."


def top(rows: list[dict]) -> str:
    ordered = sorted(rows, key=lambda row: (row["time_seconds"], row["dynamic_blocks"], row["name"].casefold()))
    return "\n".join(f"{i}. {row['name']} — {row['time_seconds']:.2f} с, блокировки: {row['dynamic_blocks']}"
                     for i, row in enumerate(ordered[:10], 1)) or "Пока нет результатов."


def stats(rows: list[dict]) -> str:
    if not rows:
        return "Пока нет результатов."
    counts = [row["dynamic_blocks"] for row in rows]
    fastest = min(row["time_seconds"] for row in rows)
    return (f"Прохождений: {len(rows)}\nБлокировок всего: {sum(counts)}\n"
            f"Среднее: {sum(counts) / len(counts):.1f}\nЛучшее время: {fastest:.2f} с")


def achievements(rows: list[dict]) -> str:
    earned = []
    if rows: earned.append("Первый маршрут — первое прохождение.")
    if any(row["dynamic_blocks"] == 0 for row in rows): earned.append("Тихий ход — ни одной блокировки.")
    if any(row["time_seconds"] <= 30 for row in rows): earned.append("Быстрый выход — не дольше 30 секунд.")
    if len(rows) >= 5: earned.append("Картограф — пять прохождений.")
    return "\n".join(earned) or "Загрузи CSV со своими результатами или пройди лабиринт."
