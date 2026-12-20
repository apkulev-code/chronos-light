import { lerp } from './geometry.js';

export class MazeCharacter {
  constructor(start) {
    this.cell = start;
    this.origin = start;
    this.progress = 1;
    this.angle = 0;
  }
  get position() { return lerp(this.origin, this.cell, this.progress); }
  get cells() { return this.progress === 1 ? [this.cell] : [this.origin, this.cell]; }
  startStep(target) {
    this.origin = this.cell;
    this.cell = target;
    this.progress = 0;
  }
  update(seconds) { this.progress = Math.min(1, this.progress + seconds / 0.135); }
}
