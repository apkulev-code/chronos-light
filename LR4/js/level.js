import { COLS, ROWS, STEPS, add, same } from './geometry.js';

export function free(grid, [x, y]) { return grid[y]?.[x] === '.'; }

export function reachable({grid, start, finish, routes}) {
  const seen = new Set([String(start), ...routes.map(route => String(route[0]))]);
  const queue = [start];
  for (let i = 0; i < queue.length; i++) {
    if (same(queue[i], finish)) return true;
    for (const dir of STEPS) {
      const next = add(queue[i], dir);
      const key = String(next);
      if (free(grid, next) && !seen.has(key)) {
        seen.add(key);
        queue.push(next);
      }
    }
  }
  return false;
}

function cell(value, grid, label) {
  if (!Array.isArray(value) || value.length !== 2 || !value.every(Number.isInteger) || !free(grid, value)) {
    throw new Error(`${label}: нужна свободная клетка [x, y].`);
  }
  return value;
}

export function parseLevel(raw) {
  const {grid, start, finish, routes} = raw ?? {};
  if (!Array.isArray(grid) || grid.length !== ROWS ||
      !grid.every(row => typeof row === 'string' && row.length === COLS && /^[.#]+$/.test(row))) {
    throw new Error(`Карта должна содержать ${ROWS} строк по ${COLS} символов # или .`);
  }
  cell(start, grid, 'Старт');
  cell(finish, grid, 'Финиш');
  if (same(start, finish)) throw new Error('Старт и финиш совпадают.');
  if (!Array.isArray(routes) || !routes.length) throw new Error('Нужен список маршрутов.');
  const used = new Set([String(start), String(finish)]);
  for (const route of routes) {
    if (!Array.isArray(route) || route.length < 2) throw new Error('Маршрут: минимум две клетки.');
    route.forEach((point, i) => {
      cell(point, grid, 'Маршрут');
      if (used.has(String(point))) throw new Error('Маршруты пересекаются или закрывают старт или финиш.');
      used.add(String(point));
      if (i && Math.abs(point[0] - route[i - 1][0]) + Math.abs(point[1] - route[i - 1][1]) !== 1) {
        throw new Error('Соседние точки маршрута должны иметь общую сторону.');
      }
    });
  }
  const level = {grid, start, finish, routes};
  if (!reachable(level)) throw new Error('В начальной расстановке нет прохода.');
  return level;
}

export function readLevel(text) {
  let raw;
  try { raw = JSON.parse(text); }
  catch (error) { throw new Error('Карта содержит некорректный JSON.', {cause: error}); }
  return parseLevel(raw);
}
