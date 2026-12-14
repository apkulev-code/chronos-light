from math import cos, hypot, radians, sin

import pygame

from constants import (
    COLUMNS, FPS, HUD_HEIGHT, LIGHT_HALF_ANGLE, LIGHT_RADIUS, PLAYER_STEP_MS,
    ROWS, TILE_SIZE, WINDOW_HEIGHT, WINDOW_WIDTH,
)
from maze import Level, Maze, Point

DIRECTION_KEYS = {
    pygame.K_w: (0, -1),
    pygame.K_a: (-1, 0),
    pygame.K_s: (0, 1),
    pygame.K_d: (1, 0),
}
INK = (9, 15, 23)
PANEL = (18, 29, 42)
LINE = (48, 66, 85)
TEXT = (234, 243, 241)
MUTED = (169, 192, 198)
ACCENT = (247, 198, 111)
EXIT = (108, 225, 181)
FLOOR = (48, 70, 80)
TRAIL = (68, 113, 113)
FIXED_WALL = (72, 106, 127)
MOVING_WALL = (142, 94, 43)


def center(point: tuple[float, float]) -> Point:
    x, y = point
    return round((x + 0.5) * TILE_SIZE), round((y + 0.5) * TILE_SIZE)


def cell(point: Point) -> pygame.Rect:
    x, y = point
    return pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)


class Game:
    def __init__(self, level: Level | None, load_error: str = "", save_result=None):
        self.level = level
        self.load_error = load_error
        self.save_result = save_result
        self.save_error = ""
        self.state = "error" if level is None else "menu"
        self.maze = None
        self.running = True
        self.held_keys: list[int] = []
        self.next_step = 0
        self.pending_key: int | None = None
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Chronos Light | Световой лабиринт")
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.SysFont("segoeui", 51, bold=True)
        self.font = pygame.font.SysFont("segoeui", 23)
        self.small = pygame.font.SysFont("segoeui", 18)
        self.key_font = pygame.font.SysFont("segoeui", 18, bold=True)
        self.backdrop = pygame.Surface(self.screen.get_size()).convert()
        for y in range(WINDOW_HEIGHT):
            glow = 1 - y / WINDOW_HEIGHT
            shade = tuple(color + round(extra * glow) for color, extra in zip(INK, (2, 6, 11)))
            pygame.draw.line(self.backdrop, shade, (0, y), (WINDOW_WIDTH, y))

    def start(self, now: int) -> None:
        if self.level is not None:
            self.maze = Maze(self.level, now)
            self.held_keys.clear()
            self.pending_key = None
            self.next_step = now
            self.save_error = ""
            self.state = "play"

    def step(self, key: int, now: int) -> None:
        self.maze.move(DIRECTION_KEYS[key], now)
        self.next_step = now + PLAYER_STEP_MS

    def finish(self, now: int) -> None:
        self.state = "finish"
        self.held_keys.clear()
        self.pending_key = None
        if self.save_result is not None:
            try:
                self.save_result(self.maze.elapsed(now), self.maze.blocks)
            except OSError:
                self.save_error = "Не удалось записать результат в журнал."

    def handle(self, event: pygame.event.Event, now: int) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.held_keys.clear()
            self.pending_key = None
            if self.maze is not None:
                self.maze.end_move()
        elif event.type == pygame.KEYUP and event.key in self.held_keys:
            active = event.key == self.held_keys[-1]
            self.held_keys.remove(event.key)
            if active:
                self.maze.end_move()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.running = False
            elif self.state in ("menu", "finish") and event.key == pygame.K_RETURN:
                self.start(now)
            elif self.state == "play" and event.key in DIRECTION_KEYS:
                if event.key not in self.held_keys:
                    # Последнее нажатие задаёт направление. Отпускание возвращает
                    # управление к предыдущей клавише, если она всё ещё удерживается.
                    self.held_keys.append(event.key)
                    self.maze.end_move()
                    if now < self.maze.move_ends:
                        self.pending_key = event.key
                    else:
                        self.pending_key = None
                        self.step(event.key, now)

    def update(self, now: int) -> None:
        if self.state != "play":
            return
        self.maze.update(now)
        if self.maze.finished is not None:
            self.finish(now)
        elif self.pending_key is not None and now >= self.maze.move_ends:
            key, self.pending_key = self.pending_key, None
            self.step(key, now)
        elif self.held_keys and now >= self.next_step:
            self.step(self.held_keys[-1], now)

    def label(self, value, x, y, color=TEXT, font=None):
        self.screen.blit((font or self.font).render(value, True, color), (x, y))

    def keycap(self, value, x, y, width):
        rect = pygame.Rect(x, y, width, 34)
        pygame.draw.rect(self.screen, INK, rect, border_radius=7)
        pygame.draw.rect(self.screen, LINE, rect, 1, border_radius=7)
        text = self.key_font.render(value, True, ACCENT)
        self.screen.blit(text, text.get_rect(center=rect.center))

    def draw_card(self) -> None:
        self.screen.blit(self.backdrop, (0, 0))
        pygame.draw.rect(self.screen, PANEL, (40, 67, 720, 465), border_radius=20)
        pygame.draw.rect(self.screen, LINE, (40, 67, 720, 465), 1, border_radius=20)
        pygame.draw.line(self.screen, LINE, (72, 429), (728, 429))
        if self.state == "menu":
            self.label("Световой лабиринт", 72, 113, font=self.title_font)
            self.label("Найди выход по компасу.", 76, 198)
            for index, key in enumerate("WASD"):
                self.keycap(key, 76 + index * 42, 262, 35)
            self.label("Удерживай для движения", 255, 268, MUTED, self.small)
            pygame.draw.rect(self.screen, ACCENT, (78, 330, 14, 14), border_radius=4)
            self.label("Луч останавливает подвижные стены.", 105, 323, TEXT, self.small)
            pygame.draw.circle(self.screen, EXIT, (85, 380), 8, 2)
            self.label("Зелёное кольцо отмечает выход.", 105, 371, TEXT, self.small)
            self.draw_menu_preview()
            self.keycap("Enter", 76, 454, 66)
            self.label("Начать", 155, 456)
        elif self.state == "finish":
            self.label("Выход найден", 72, 113, EXIT, self.title_font)
            self.label(f"{self.maze.elapsed(0):.2f} с", 76, 222, font=self.title_font)
            self.label("Время прохождения", 76, 285, MUTED)
            self.label(str(self.maze.blocks), 408, 222, font=self.title_font)
            self.label("Блокировки стенами", 408, 285, MUTED)
            if self.save_error:
                self.label(self.save_error, 76, 359, ACCENT)
            self.keycap("Enter", 76, 454, 66)
            self.label("Играть снова", 155, 456)
        else:
            self.label("Ошибка загрузки", 72, 113, ACCENT, self.title_font)
            line = ""
            y = 223
            for word in self.load_error.split():
                combined = f"{line} {word}".strip()
                if self.font.size(combined)[0] > 640:
                    self.label(line, 76, y, MUTED)
                    y += 32
                    line = word
                else:
                    line = combined
            self.label(line, 76, y, MUTED)
        self.keycap("Esc", 585, 454, 48)
        self.label("Выйти", 648, 456, MUTED)

    def draw_menu_preview(self) -> None:
        frame = pygame.Rect(512, 193, 216, 213)
        pygame.draw.rect(self.screen, INK, frame, border_radius=14)
        pygame.draw.rect(self.screen, LINE, frame, 1, border_radius=14)
        self.screen.set_clip(frame.inflate(-14, -14))
        self.draw_beam((557, 357), -0.57, radius=139)
        for x, y in ((590, 238), (619, 238), (648, 238), (677, 238),
                     (590, 267), (677, 296), (677, 325), (648, 354)):
            self.wall_tile(pygame.Rect(x, y, 24, 24), False)
        self.wall_tile(pygame.Rect(615, 299, 28, 28), True)
        pygame.draw.circle(self.screen, EXIT, (673, 270), 9, 2)
        pygame.draw.circle(self.screen, EXIT, (673, 270), 2)
        pygame.draw.circle(self.screen, ACCENT, (557, 357), 8)
        pygame.draw.circle(self.screen, TEXT, (557, 357), 8, 1)
        self.screen.set_clip(None)

    def draw_beam(self, origin: Point, heading: float, radius=LIGHT_RADIUS * TILE_SIZE) -> None:
        x, y = origin
        directions = [(cos(heading + radians(offset)), sin(heading + radians(offset)))
                      for offset in range(-LIGHT_HALF_ANGLE, LIGHT_HALF_ANGLE + 1, 2)]
        for band in range(12, 0, -1):
            distance = radius * band / 12
            glow = 12 - band
            shade = (21 + glow * 2, 37 + glow * 2, 49 + glow * 2)
            sector = [origin]
            sector.extend((x + round(distance * dx), y + round(distance * dy))
                          for dx, dy in directions)
            pygame.draw.polygon(self.screen, shade, sector)

    def wall_tile(self, rect: pygame.Rect, dynamic: bool) -> None:
        shade = MOVING_WALL if dynamic else FIXED_WALL
        edge = ACCENT if dynamic else (127, 166, 190)
        pygame.draw.rect(self.screen, (9, 15, 23), rect.move(0, 3), border_radius=6)
        pygame.draw.rect(self.screen, shade, rect, border_radius=6)
        pygame.draw.rect(self.screen, edge, rect, 1, border_radius=6)
        if dynamic:
            pygame.draw.rect(self.screen, (88, 60, 39), rect.inflate(-9, -9), border_radius=4)
            # Знак паузы появляется на янтарной стене в луче.
            for offset in (-4, 4):
                x = rect.centerx + offset
                pygame.draw.line(self.screen, edge, (x, rect.centery - 5), (x, rect.centery + 5), 2)
        else:
            pygame.draw.line(self.screen, edge, (rect.left + 5, rect.top + 5),
                             (rect.right - 6, rect.top + 5))

    def draw_hud(self, now: int) -> None:
        maze = self.maze
        y = WINDOW_HEIGHT - HUD_HEIGHT
        pygame.draw.rect(self.screen, PANEL, (0, y, WINDOW_WIDTH, HUD_HEIGHT))
        pygame.draw.line(self.screen, LINE, (0, y), (WINDOW_WIDTH, y))
        self.label(f"{maze.elapsed(now):.1f} с", 18, y + 8, TEXT, self.small)
        self.label(f"Блокировки: {maze.blocks}", 98, y + 8, MUTED, self.small)
        frozen = sum(wall.lit for wall in maze.walls)
        self.label(f"Замерли: {frozen}", 252, y + 8, ACCENT if frozen else MUTED, self.small)
        dx = maze.level.finish[0] - maze.position[0]
        dy = maze.level.finish[1] - maze.position[1]
        length = hypot(dx, dy)
        tip = (434 + round(dx / length * 10), y + 20 + round(dy / length * 10))
        pygame.draw.circle(self.screen, LINE, (434, y + 20), 13, 1)
        pygame.draw.line(self.screen, EXIT, (434, y + 20), tip, 3)
        pygame.draw.circle(self.screen, EXIT, tip, 2)
        self.label(f"Выход · {round(length)} кл.", 456, y + 8, EXIT, self.small)
        self.label("WASD     Esc", 675, y + 8, MUTED, self.small)

    def draw_maze(self, now: int) -> None:
        maze = self.maze
        self.screen.blit(self.backdrop, (0, 0))
        origin = center(maze.position)
        self.draw_beam(origin, maze.heading)
        for row in range(ROWS):
            for col in range(COLUMNS):
                point = (col, row)
                if maze.lit(point):
                    if maze.level.free_tile(point):
                        pygame.draw.rect(self.screen, FLOOR, cell(point).inflate(-2, -2), 1, border_radius=3)
                    else:
                        self.wall_tile(cell(point).inflate(-6, -6), False)
        for point in maze.visited:
            pygame.draw.circle(self.screen, TRAIL, center(point), 2)
        for wall in maze.walls:
            if wall.lit:
                rect = pygame.Rect(0, 0, TILE_SIZE - 6, TILE_SIZE - 6)
                rect.center = center(wall.position)
                self.wall_tile(rect, True)
        if maze.lit(maze.level.finish):
            exit_center = center(maze.level.finish)
            pulse = round(2 * (1 + sin(now / 180)))
            pygame.draw.circle(self.screen, (38, 105, 94), exit_center, 15 + pulse, 1)
            pygame.draw.circle(self.screen, (25, 83, 72), exit_center, 14)
            pygame.draw.circle(self.screen, EXIT, exit_center, 13, 2)
            pygame.draw.circle(self.screen, EXIT, exit_center, 3)
        pygame.draw.circle(self.screen, (53, 51, 43), origin, 14)
        pygame.draw.circle(self.screen, ACCENT, origin, 10)
        pygame.draw.circle(self.screen, TEXT, origin, 10, 1)
        self.draw_hud(now)

    def draw(self, now: int) -> None:
        if self.state == "play":
            self.draw_maze(now)
        else:
            self.draw_card()
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            now = pygame.time.get_ticks()
            for event in pygame.event.get():
                self.handle(event, now)
            self.update(now)
            self.draw(now)
            self.clock.tick(FPS)


def run_game(level: Level | None, load_error: str = "", save_result=None) -> None:
    pygame.init()
    try:
        Game(level, load_error, save_result).run()
    finally:
        pygame.quit()
