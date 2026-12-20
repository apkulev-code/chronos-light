import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { HALF_ANGLE, RADIUS, angleDelta, inBeam, same } from './js/geometry.js';
import { Rect } from './js/rect.js';
import { DynamicWall } from './js/dynamic-wall.js';
import { StaticWall } from './js/static-wall.js';
import { MazeCharacter } from './js/maze-character.js';
import { Maze } from './js/maze.js';
import { free, parseLevel, readLevel, reachable } from './js/level.js';

const data = readFileSync(new URL('./light_maze.json', import.meta.url), 'utf8');
const level = readLevel(data);
const rect = new Rect(0, 0, 2, 2);
const beam = point => inBeam([0, 0], 0, point);
const isolated = JSON.parse(data);
for (const [x, y] of [[1, 2], [3, 2], [2, 1], [2, 3]]) {
  const row = isolated.grid[y];
  isolated.grid[y] = row.slice(0, x) + '#' + row.slice(x + 1);
}

const checks = [
  ['Прямоугольники пересекаются', () => assert(rect.colliderect(new Rect(1, 1, 2, 2)))],
  ['Касание граней без пересечения', () => assert(!rect.colliderect(new Rect(2, 0, 1, 1)))],
  ['Точка внутри прямоугольника', () => assert(rect.collidepoint(1, 1))],
  ['Правая граница исключена', () => assert(!rect.collidepoint(2, 1))],
  ['move возвращает новую фигуру', () => { assert.equal(rect.move(1, 1).x, 1); assert.equal(rect.x, 0); }],
  ['Точка в центре света', () => assert(beam([0, 0]))],
  ['Точка перед фонарём', () => assert(beam([3, 0]))],
  ['Дальность включительно', () => assert(beam([RADIUS, 0]))],
  ['За пределом дальности темно', () => assert(!beam([RADIUS + 0.01, 0]))],
  ['За игроком темно', () => assert(!beam([-1, 0]))],
  ['Граница конуса исключена', () => assert(!beam([Math.cos(HALF_ANGLE), Math.sin(HALF_ANGLE)]))],
  ['Точка чуть внутри конуса освещена', () => assert(beam([1, Math.tan(HALF_ANGLE - 0.01)]))],
  ['Короткий угол при переходе через π', () => assert(Math.abs(angleDelta(3.13, -3.13)) < 0.03)],
  ['Карта читается и проходима', () => assert(reachable(level))],
  ['Некорректный JSON отклоняется', () => assert.throws(() => readLevel('{'), /JSON/)],
  ['Пустая карта отклоняется', () => assert.throws(() => parseLevel({grid: []}), /Карта/)],
  ['Совпадающие старт и финиш отклоняются', () => assert.throws(() => parseLevel({...level, finish: level.start}), /совпадают/)],
  ['Пересёкшиеся маршруты отклоняются', () => assert.throws(() => parseLevel({...level, routes: [level.routes[0], level.routes[0]]}), /пересекаются/)],
  ['Несоседние точки отклоняются', () => assert.throws(() => parseLevel({...level, routes: [[[4,2],[4,4]]]}), /общую сторону/)],
  ['Непроходимая карта отклоняется', () => assert.throws(() => parseLevel(isolated), /нет прохода/)],
  ['Клетка за краем непроходима', () => assert(!free(level.grid, [-1, 2]))],
  ['Статическая стена содержит центр', () => assert(new StaticWall([1,2]).bounds.collidepoint(1,2))],
  ['Игрок перемещается плавно', () => {
    const player = new MazeCharacter([1, 2]); player.startStep([2, 2]); player.update(0.0675);
    assert.deepEqual(player.position, [1.5, 2]); assert.equal(player.cells.length, 2);
  }],
  ['Стена ждёт выхода игрока из клетки', () => {
    const wall = new DynamicWall([[0,0],[1,0]]);
    wall.update(0.1, () => true, () => false);
    assert.equal(wall.state, 'blocked'); assert.deepEqual(wall.position, [0,0]);
  }],
  ['Стена ловит границу луча и продолжает с той же точки', () => {
    const wall = new DynamicWall([[0,0],[1,0]]);
    wall.update(0.45, () => false, ([x]) => x >= 0.25);
    assert(wall.position[0] >= 0.25 && wall.position[0] < 0.253);
    assert.equal(wall.state, 'lit');
    const paused = wall.position;
    wall.update(0.1, () => false, () => true); assert.deepEqual(wall.position, paused);
    wall.update(0.1, () => false, () => false); assert(wall.position[0] > paused[0]);
  }],
  ['Маршрут разворачивается в конце', () => {
    const wall = new DynamicWall([[0,0],[1,0]]);
    wall.update(0.9, () => false, () => false);
    wall.update(0.45, () => false, () => false);
    assert.deepEqual(wall.position, [0.5,0]);
  }],
  ['При удержании упор в стену считается один раз', () => {
    const maze = new Maze(level);
    for (let i = 0; i < 150; i++) maze.step(1 / 120, [1,0], [10,2]);
    assert(same(maze.player.cell, [3,2])); assert.equal(maze.blocks, 1);
    assert(maze.events.some(event => event.type === 'wall-frozen'));
  }],
  ['При достижении финиша модель фиксирует результат', () => {
    const maze = new Maze({...level, finish: [3,2]});
    for (let i = 0; i < 40; i++) maze.step(1 / 120, [1,0], [10,2]);
    assert(maze.finished); assert.equal(maze.events.filter(event => event.type === 'finish').length, 1);
  }],
];

let failures = 0;
for (const [name, check] of checks) {
  try { check(); console.log(`OK  ${name}`); }
  catch (error) { failures++; console.error(`FAIL  ${name}: ${error.message}`); }
}
console.log(`\nПройдено: ${checks.length - failures}/${checks.length}`);
process.exitCode = failures ? 1 : 0;
