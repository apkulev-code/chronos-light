export const TILE = 40;
export const COLS = 20;
export const ROWS = 14;
export const HALF_ANGLE = Math.PI / 6;
export const RADIUS = 6.2;
export const STEPS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
export const same = (a, b) => a[0] === b[0] && a[1] === b[1];
export const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
export const lerp = (a, b, t) => a.map((value, i) => value + (b[i] - value) * t);
export const angleDelta = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from));

export function inBeam(origin, angle, point) {
  const dx = point[0] - origin[0];
  const dy = point[1] - origin[1];
  const distance = Math.hypot(dx, dy);
  return distance === 0 || (distance <= RADIUS && Math.abs(angleDelta(angle, Math.atan2(dy, dx))) < HALF_ANGLE - 1e-12);
}
