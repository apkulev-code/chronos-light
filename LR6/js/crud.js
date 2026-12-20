import { DIRECTIONS, escapeHtml, fields, load, save, validate } from './storage.js';

const form = document.querySelector('#create');
const list = document.querySelector('#walls');
const filter = document.querySelector('#filter');
const status = document.querySelector('#status');
const exportButton = document.querySelector('#export');
let items;
let editing = null;
let available = true;

function persist(next) {
  try { save(next); }
  catch { status.textContent = 'Изменение не сохранено. Проверь доступ к хранилищу браузера.'; return false; }
  items = next;
  return true;
}

function editRow(item) {
  const choices = Object.entries(DIRECTIONS).map(([value, label]) =>
    `<option value="${value}" ${value === item.direction ? 'selected' : ''}>${label}</option>`).join('');
  return `<tr data-id="${escapeHtml(item.id)}">
    <td><input aria-label="Название" data-field="name" maxlength="50" value="${escapeHtml(item.name)}"></td>
    <td><input aria-label="Скорость" data-field="speed" type="number" step="any" min="0.1" max="10" value="${item.speed}"></td>
    <td><select aria-label="Направление" data-field="direction">${choices}</select></td>
    <td><input aria-label="Интервал" data-field="intervalMs" type="number" min="100" max="10000" value="${item.intervalMs}"></td>
    <td class="actions"><button data-action="save">Сохранить</button><button data-action="cancel">Отмена</button></td>
  </tr><tr><td colspan="5" class="row-error" role="alert"></td></tr>`;
}

function render() {
  const minimum = Number(filter.value);
  const visible = items.filter(item => item.speed >= minimum || item.id === editing);
  document.querySelector('#count').textContent = `${visible.length} / ${items.length}`;
  list.innerHTML = visible.map(item => item.id === editing ? editRow(item) : `<tr data-id="${escapeHtml(item.id)}">
    <td>${escapeHtml(item.name)}</td><td>${item.speed}</td><td>${DIRECTIONS[item.direction]}</td><td>${item.intervalMs}</td>
    <td class="actions"><button data-action="edit">Изменить</button><button class="danger" data-action="delete">Удалить</button></td>
  </tr>`).join('') || `<tr><td colspan="5" class="empty">${items.length ? 'Нет стен с такой скоростью.' : 'Добавь первый тип стены.'}</td></tr>`;
}

try { items = load(); render(); }
catch (error) {
  available = false;
  items = [];
  render();
  status.textContent = `Не удалось прочитать хранилище. ${error.message}`;
  form.querySelector('button').disabled = true;
  exportButton.disabled = true;
}

form.addEventListener('submit', event => {
  event.preventDefault();
  if (!available) return;
  const {errors, value} = validate(Object.fromEntries(new FormData(form)));
  for (const field of fields) {
    form.querySelector(`[data-error="${field}"]`).textContent = errors[field] ?? '';
    form.elements.namedItem(field).setAttribute('aria-invalid', String(Boolean(errors[field])));
  }
  const invalid = Object.keys(errors)[0];
  if (invalid) { form.elements.namedItem(invalid).focus(); return; }
  if (!persist([...items, {id: crypto.randomUUID(), ...value}])) return;
  form.reset();
  render();
  status.textContent = 'Тип стены добавлен.';
});

list.addEventListener('click', event => {
  const button = event.target.closest('[data-action]');
  if (!button) return;
  const row = button.closest('tr[data-id]');
  const item = items.find(entry => entry.id === row.dataset.id);
  if (!item) return;
  const action = button.dataset.action;
  if (action === 'edit') editing = item.id;
  if (action === 'cancel') editing = null;
  if (action === 'delete') {
    if (!window.confirm(`Удалить «${item.name}»?`) ||
        !persist(items.filter(entry => entry.id !== item.id))) return;
    if (editing === item.id) editing = null;
    status.textContent = 'Тип стены удалён.';
  }
  if (action === 'save') {
    const values = Object.fromEntries(fields.map(field => [field, row.querySelector(`[data-field="${field}"]`).value]));
    const {errors, value} = validate(values);
    if (Object.keys(errors).length) {
      row.nextElementSibling.querySelector('.row-error').textContent = Object.values(errors).join(' ');
      row.querySelector(`[data-field="${Object.keys(errors)[0]}"]`).focus();
      return;
    }
    if (!persist(items.map(entry => entry.id === item.id ? {id: item.id, ...value} : entry))) return;
    editing = null;
    status.textContent = 'Изменения сохранены.';
  }
  render();
  if (action === 'edit') list.querySelector('[data-field="name"]').focus();
});

filter.addEventListener('input', () => {
  if (editing !== null) {
    status.textContent = 'Сохрани или отмени редактирование, чтобы применить фильтр.';
    return;
  }
  render();
});

exportButton.addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(items, null, 2) + '\n'], {type: 'application/json'});
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'wall-types.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  status.textContent = `Экспортировано записей: ${items.length}.`;
});
