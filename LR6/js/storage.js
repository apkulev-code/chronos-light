export const KEY = 'chronos-wall-types-v1';
export const DIRECTIONS = Object.freeze({ horizontal: 'Горизонталь', vertical: 'Вертикаль' });
export const fields = ['name', 'speed', 'direction', 'intervalMs'];

export function validate(source) {
  const name = String(source.name ?? '').trim();
  const speed = Number(source.speed);
  const intervalMs = Number(source.intervalMs);
  const direction = source.direction;
  const errors = {};
  if (!name || name.length > 50) errors.name = 'Введи название от 1 до 50 символов.';
  if (!Number.isFinite(speed) || speed < 0.1 || speed > 10) errors.speed = 'Укажи скорость от 0,1 до 10.';
  if (!Object.hasOwn(DIRECTIONS, direction)) errors.direction = 'Выбери направление из списка.';
  if (!Number.isInteger(intervalMs) || intervalMs < 100 || intervalMs > 10000) errors.intervalMs = 'Укажи целое число от 100 до 10 000.';
  return {errors, value: {name, speed, direction, intervalMs}};
}

export function escapeHtml(value) {
  const entities = {'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'};
  return String(value).replace(/[&<>"']/g, character => entities[character]);
}

export function load(storage = localStorage) {
  const raw = storage.getItem(KEY);
  if (raw === null) return [];
  const rows = JSON.parse(raw);
  if (!Array.isArray(rows)) throw new Error('В хранилище должен быть массив записей.');
  const ids = new Set();
  return rows.map(row => {
    if (!row || typeof row.id !== 'string' || ids.has(row.id)) throw new Error('Повреждён идентификатор записи.');
    const checked = validate(row);
    if (Object.keys(checked.errors).length) throw new Error('В хранилище есть запись с неверными параметрами.');
    ids.add(row.id);
    return {id: row.id, ...checked.value};
  });
}

export function save(rows, storage = localStorage) { storage.setItem(KEY, JSON.stringify(rows)); }
