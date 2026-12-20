import { Rect } from './rect.js';

export class StaticWall {
  constructor(cell) { this.cell = cell; }
  get bounds() { return new Rect(this.cell[0] - 0.5, this.cell[1] - 0.5, 1, 1); }
}
