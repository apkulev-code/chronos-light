import { add, inBeam, same } from './geometry.js';
import { DynamicWall } from './dynamic-wall.js';
import { MazeCharacter } from './maze-character.js';
import { StaticWall } from './static-wall.js';
import { free } from './level.js';

const OFFSETS = [-0.36, 0, 0.36];

export class Maze {
  constructor(level) {
    this.level = level;
    this.player = new MazeCharacter(level.start);
    this.walls = level.routes.map(route => new DynamicWall(route));
    this.staticWalls = level.grid.flatMap((row, y) =>
      Array.from(row, (tile, x) => tile === '#' ? new StaticWall([x, y]) : null).filter(Boolean));
    this.visited = new Set([String(level.start)]);
    this.events = [];
    this.seconds = 0;
    this.blocks = 0;
    this.blockingWall = null;
    this.cooldown = 0;
    this.finished = false;
  }

  lit(point) { return inBeam(this.player.position, this.player.angle, point); }
  wallLit([x, y]) { return OFFSETS.some(dx => OFFSETS.some(dy => this.lit([x + dx, y + dy]))); }

  step(seconds, direction = null, aim = null) {
    if (this.finished) return;
    this.seconds += seconds;
    this.player.update(seconds);
    if (aim) {
      const [x, y] = this.player.position;
      if (aim[0] !== x || aim[1] !== y) this.player.angle = Math.atan2(aim[1] - y, aim[0] - x);
    }
    if (this.player.progress === 1) {
      this.visited.add(String(this.player.cell));
      if (same(this.player.cell, this.level.finish)) {
        this.finished = true;
        this.events.push({type: 'finish', seconds: this.seconds, blocks: this.blocks});
        return;
      }
    }
    for (const wall of this.walls) {
      const previous = wall.state;
      wall.update(seconds, cell => this.player.cells.some(other => same(cell, other)) ||
        this.walls.some(other => other !== wall && other.cells.some(tile => same(cell, tile))),
      position => this.wallLit(position));
      if (wall.state === 'lit' && previous !== 'lit') {
        this.events.push({type: 'wall-frozen', seconds: this.seconds, cell: wall.position});
      }
    }
    this.cooldown = Math.max(0, this.cooldown - seconds);
    if (!direction) this.blockingWall = null;
    else if (this.player.progress === 1 && this.cooldown === 0) this.move(direction);
  }

  move(direction) {
    const target = add(this.player.cell, direction);
    const wall = this.walls.find(item => item.cells.some(cell => same(cell, target)));
    if (wall && wall !== this.blockingWall) {
      this.blocks++;
      this.events.push({type: 'block', seconds: this.seconds, cell: target});
    }
    this.blockingWall = wall ?? null;
    if (!wall && free(this.level.grid, target)) this.player.startStep(target);
    this.cooldown = 0.135;
  }
}
