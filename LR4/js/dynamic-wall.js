import { lerp } from './geometry.js';

export class DynamicWall {
  constructor(route) {
    this.route = route;
    this.index = 0;
    this.next = null;
    this.direction = 1;
    this.progress = 0;
    this.state = 'moving';
    this.flash = 0;
  }

  get position() { return this.at(this.progress); }
  get cells() {
    return this.next === null ? [this.route[this.index]] : [this.route[this.index], this.route[this.next]];
  }
  at(progress) {
    return this.next === null ? this.route[this.index] : lerp(this.route[this.index], this.route[this.next], progress);
  }
  freeze() {
    if (this.state !== 'lit') this.flash = 0.4;
    this.state = 'lit';
  }
  update(seconds, blocked, illuminated) {
    this.flash = Math.max(0, this.flash - seconds);
    if (illuminated(this.position)) { this.freeze(); return; }
    if (this.next === null) {
      let target = this.index + this.direction;
      if (!this.route[target]) {
        this.direction *= -1;
        target = this.index + this.direction;
      }
      if (blocked(this.route[target])) { this.state = 'blocked'; return; }
      this.next = target;
    }
    this.state = 'moving';
    let end = Math.min(1, this.progress + seconds / 0.9);
    if (illuminated(this.at(end))) {
      let start = this.progress;
      for (let i = 0; i < 8; i++) {
        const middle = (start + end) / 2;
        if (illuminated(this.at(middle))) end = middle;
        else start = middle;
      }
      this.freeze();
    }
    this.progress = end;
    if (this.progress >= 1) {
      this.index = this.next;
      this.next = null;
      this.progress = 0;
    }
  }
}
