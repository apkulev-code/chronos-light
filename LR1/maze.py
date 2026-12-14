from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from math import atan2, cos, hypot, pi, radians, sin, tau

from constants import (
    COLUMNS, LAMP_TURN_MS, LIGHT_HALF_ANGLE, LIGHT_RADIUS, MAX_WALL_FRAME_MS,
    PLAYER_STEP_MS, ROWS, WALL_STEP_MS,
)

Point = tuple[int, int]
Position = tuple[float, float]
DIRECTIONS = ((0, -1), (0, 1), (-1, 0), (1, 0))
LIGHT_THRESHOLD = cos(radians(LIGHT_HALF_ANGLE))
WALL_LIGHT_SAMPLES = tuple((x, y) for x in (-0.36, 0, 0.36) for y in (-0.36, 0, 0.36))


def shifted(point: Point, direction: Point) -> Point:
    return point[0] + direction[0], point[1] + direction[1]


@dataclass(frozen=True)
class Level:
    grid: tuple[str, ...]
    start: Point
    finish: Point
    routes: tuple[tuple[Point, ...], ...]

    def free_tile(self, point: Point) -> bool:
        x, y = point
        return 0 <= x < COLUMNS and 0 <= y < ROWS and self.grid[y][x] == "."

    def reachable(self) -> bool:
        # Обход в ширину по клеткам, свободным в начальном состоянии.
        seen = {route[0] for route in self.routes}
        pending = deque([self.start])
        seen.add(self.start)
        while pending:
            current = pending.popleft()
            if current == self.finish:
                return True
            for direction in DIRECTIONS:
                target = shifted(current, direction)
                if target not in seen and self.free_tile(target):
                    seen.add(target)
                    pending.append(target)
        return False


@dataclass
class Wall:
    route: tuple[Point, ...]
    index: int = 0
    step: int = 1
    lit: bool = False
    target_index: int | None = None
    progress: float = 0.0

    @property
    def cells(self) -> tuple[Point, ...]:
        origin = self.route[self.index]
        if self.target_index is None:
            return (origin,)
        return origin, self.route[self.target_index]

    @property
    def position(self) -> Position:
        return self.position_at(self.progress)

    def position_at(self, progress: float) -> Position:
        x, y = self.route[self.index]
        if self.target_index is None:
            return x, y
        target_x, target_y = self.route[self.target_index]
        return x + (target_x - x) * progress, y + (target_y - y) * progress

    def update(self, blocked: set[Point], delta: int,
               illuminated: Callable[[Position], bool]) -> None:
        self.lit = illuminated(self.position)
        if self.lit or delta == 0:
            return
        if self.target_index is None:
            next_index = self.index + self.step
            if not 0 <= next_index < len(self.route):
                self.step *= -1
                next_index = self.index + self.step
            if self.route[next_index] in blocked:
                return
            self.target_index = next_index

        next_progress = min(1, self.progress + delta / WALL_STEP_MS)
        if illuminated(self.position_at(next_progress)):
            # Уточняем место входа в свет внутри кадра и сохраняем его до возобновления.
            start, end = self.progress, next_progress
            for _ in range(7):
                middle = (start + end) / 2
                if illuminated(self.position_at(middle)):
                    end = middle
                else:
                    start = middle
            next_progress = end
            self.lit = True

        self.progress = next_progress
        if self.progress >= 1:
            self.index = self.target_index
            self.target_index = None
            self.progress = 0.0


class Maze:
    def __init__(self, level: Level, now: int):
        self.level = level
        self.player = level.start
        self.departure = self.player
        self.move_ends = now
        self.position = self.player
        self.direction = (1, 0)
        self.heading = 0.0
        self.turn_started = now
        self.turn_from = 0.0
        self.turn_delta = 0.0
        self.light_vector = (1.0, 0.0)
        self.walls = [Wall(route) for route in level.routes]
        self.blocks = 0
        self.blocking_wall: Wall | None = None
        self.visited = {self.player}
        self.started = now
        self.finished: int | None = None
        self.last_wall_update = now
        self.refresh_light()

    def lit(self, point: Position) -> bool:
        dx = point[0] - self.position[0]
        dy = point[1] - self.position[1]
        distance = hypot(dx, dy)
        if distance == 0:
            return True
        # Скалярное произведение делим на длину вектора до клетки.
        cosine = (self.light_vector[0] * dx + self.light_vector[1] * dy) / distance
        return distance <= LIGHT_RADIUS and cosine > LIGHT_THRESHOLD

    def wall_lit(self, position: Position) -> bool:
        x, y = position
        return any(self.lit((x + dx, y + dy)) for dx, dy in WALL_LIGHT_SAMPLES)

    def refresh_light(self) -> None:
        for wall in self.walls:
            wall.lit = self.wall_lit(wall.position)

    def update_pose(self, now: int) -> None:
        # Маршрут проверяется по клеткам, а отрисовка использует дробную
        # позицию между центрами клеток и текущий угол поворота фонаря.
        remaining = max(0, self.move_ends - now)
        progress = 1 - remaining / PLAYER_STEP_MS
        x, y = self.departure
        self.position = (x + (self.player[0] - x) * progress,
                         y + (self.player[1] - y) * progress)
        if remaining == 0:
            self.departure = self.player
            self.visited.add(self.player)

        turn = min(1, (now - self.turn_started) / LAMP_TURN_MS)
        self.heading = (self.turn_from + self.turn_delta * turn) % tau
        self.light_vector = (cos(self.heading), sin(self.heading))
        self.refresh_light()

    def move(self, direction: Point, now: int) -> None:
        if now < self.move_ends or self.player == self.level.finish:
            return
        self.update_pose(now)
        if direction != self.direction:
            self.direction = direction
            self.turn_from = self.heading
            target_heading = atan2(direction[1], direction[0])
            # Выбираем короткий поворот, в том числе при переходе через 0°.
            self.turn_delta = (target_heading - self.heading + pi) % tau - pi
            self.turn_started = now
        target = shifted(self.player, direction)
        wall = next((wall for wall in self.walls if target in wall.cells), None)
        if wall is not None:
            if wall is not self.blocking_wall:
                self.blocks += 1
        elif self.level.free_tile(target):
            self.player = target
            self.move_ends = now + PLAYER_STEP_MS
        self.blocking_wall = wall

    def end_move(self) -> None:
        self.blocking_wall = None

    def update(self, now: int) -> None:
        self.update_pose(now)
        if self.player == self.level.finish and now >= self.move_ends:
            self.finished = self.move_ends
            return
        delta = min(MAX_WALL_FRAME_MS, max(0, now - self.last_wall_update))
        self.last_wall_update = now
        # Пока оба объекта проходят границу, начальная и конечная клетки заняты.
        occupied = {cell for wall in self.walls for cell in wall.cells}
        occupied.update((self.player, self.departure))
        for wall in self.walls:
            occupied.difference_update(wall.cells)
            wall.update(occupied, delta, self.wall_lit)
            occupied.update(wall.cells)

    def elapsed(self, now: int) -> float:
        end = now if self.finished is None else self.finished
        return (end - self.started) / 1000
