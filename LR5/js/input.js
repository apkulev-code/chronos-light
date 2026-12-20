import { TILE } from '../../LR4/js/geometry.js';

const DIRECTIONS = [[0, -1], [-1, 0], [0, 1], [1, 0]];
const CODES = ['KeyW', 'KeyA', 'KeyS', 'KeyD'];

export function createInput(canvas) {
  const pressed = [false, false, false, false];
  const order = [];
  const input = {
    aim: [8, 2],
    get direction() { return DIRECTIONS[order.findLast(i => pressed[i])] ?? null; },
    clear() { pressed.fill(false); order.length = 0; },
  };
  window.addEventListener('keydown', event => {
    const index = CODES.indexOf(event.code);
    if (index === -1 || event.ctrlKey || event.metaKey || event.altKey) return;
    event.preventDefault();
    if (pressed[index]) return;
    pressed[index] = true;
    order.push(index);
  });
  window.addEventListener('keyup', event => {
    const index = CODES.indexOf(event.code);
    if (index === -1) return;
    event.preventDefault();
    pressed[index] = false;
    const previous = order.indexOf(index);
    if (previous !== -1) order.splice(previous, 1);
  });
  window.addEventListener('blur', input.clear);
  canvas.addEventListener('mousemove', event => {
    const box = canvas.getBoundingClientRect();
    const scale = Math.min(box.width / canvas.width, box.height / canvas.height);
    const x = (event.clientX - box.left - (box.width - canvas.width * scale) / 2) / scale;
    const y = (event.clientY - box.top - (box.height - canvas.height * scale) / 2) / scale;
    input.aim = [x / TILE - 0.5, y / TILE - 0.5];
  });
  return input;
}
