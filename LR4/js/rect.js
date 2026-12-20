export class Rect {
  constructor(x, y, width, height) {
    Object.assign(this, {x, y, width, height});
  }
  colliderect(other) {
    return this.x < other.x + other.width && other.x < this.x + this.width &&
      this.y < other.y + other.height && other.y < this.y + this.height;
  }
  collidepoint(x, y) {
    return x >= this.x && y >= this.y && x < this.x + this.width && y < this.y + this.height;
  }
  move(dx, dy) {
    return new Rect(this.x + dx, this.y + dy, this.width, this.height);
  }
}
