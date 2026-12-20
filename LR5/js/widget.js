import { readLevel } from '../../LR4/js/level.js';
import { Maze } from '../../LR4/js/maze.js';
import { createInput } from './input.js';
import { render } from './render.js';
import { createScenarios } from './scenarios.js';

const canvas = document.querySelector('#maze');
const ctx = canvas.getContext('2d');
const elements = Object.fromEntries(['timer', 'blocks', 'frozen', 'exit', 'result', 'result-title',
  'result-detail', 'status'].map(id => [id, document.getElementById(id)]));
const input = createInput(canvas);
const fixedStep = 1 / 120;

async function launch() {
  const response = await fetch('../LR4/light_maze.json');
  if (!response.ok) throw new Error(`Карта недоступна (HTTP ${response.status}).`);
  const level = readLevel(await response.text());
  let maze;
  let previous;
  let accumulated = 0;
  function restart() {
    maze = new Maze(level);
    input.clear();
    input.aim = [level.start[0] + 6, level.start[1]];
    elements.result.hidden = true;
    accumulated = 0;
  }
  restart();
  const scenarios = createScenarios(restart, () => maze);
  function runScenario(name) {
    if (!Object.hasOwn(scenarios, name)) throw new Error('Неизвестный сценарий.');
    elements.status.textContent = scenarios[name]();
  }
  window.chronos = Object.freeze({run: runScenario, scenarios: Object.keys(scenarios)});
  document.addEventListener('click', event => {
    const button = event.target.closest('[data-scenario]');
    if (button) runScenario(button.dataset.scenario);
  });
  elements.status.textContent = 'Двигайся к зелёному выходу. Стены замирают под лучом.';

  function frame(timestamp) {
    accumulated += Math.min(0.1, (timestamp - (previous ?? timestamp)) / 1000);
    previous = timestamp;
    while (accumulated >= fixedStep) {
      maze.step(fixedStep, input.direction, input.aim);
      accumulated -= fixedStep;
    }
    render(ctx, maze);
    const [x, y] = maze.player.position;
    const dx = level.finish[0] - x, dy = level.finish[1] - y;
    const heading = ['→', '↘', '↓', '↙', '←', '↖', '↑', '↗'][(Math.round(Math.atan2(dy, dx) / (Math.PI / 4)) + 8) % 8];
    elements.timer.textContent = `${maze.seconds.toFixed(1).replace('.', ',')} с`;
    elements.blocks.textContent = maze.blocks;
    elements.frozen.textContent = maze.walls.filter(wall => wall.state === 'lit').length;
    elements.exit.textContent = maze.finished ? 'На месте' : `${heading} ${Math.round(Math.hypot(dx, dy))} кл.`;
    if (maze.finished) {
      elements['result-title'].textContent = 'Выход найден';
      elements['result-detail'].textContent = `Время: ${elements.timer.textContent} · Блокировки: ${maze.blocks}`;
      elements.result.hidden = false;
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

launch().catch(error => {
  elements.status.textContent = error.message;
  document.querySelectorAll('[data-scenario]').forEach(button => { button.disabled = true; });
});
