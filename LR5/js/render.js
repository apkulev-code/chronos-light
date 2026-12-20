import { HALF_ANGLE, RADIUS, TILE } from '../../LR4/js/geometry.js';

const center = cell => cell.map(axis => (axis + 0.5) * TILE);

function circle(ctx, x, y, radius, color) {
  ctx.beginPath(); ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fillStyle = color; ctx.fill();
}

function tile(ctx, [x, y], fill, outline) {
  ctx.beginPath();
  ctx.roundRect(x - 16, y - 16, 32, 32, 5);
  ctx.fillStyle = fill; ctx.fill();
  ctx.strokeStyle = outline; ctx.stroke();
}

export function render(ctx, maze) {
  const [x, y] = center(maze.player.position);
  const angle = maze.player.angle;
  ctx.fillStyle = '#0b111e';
  ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  const cone = ctx.createRadialGradient(x, y, 2, x, y, RADIUS * TILE);
  cone.addColorStop(0, '#526250');
  cone.addColorStop(0.45, '#293e42');
  cone.addColorStop(1, '#121e2a');
  ctx.beginPath(); ctx.moveTo(x, y);
  ctx.arc(x, y, RADIUS * TILE, angle - HALF_ANGLE, angle + HALF_ANGLE);
  ctx.closePath(); ctx.fillStyle = cone; ctx.fill();

  for (const cell of maze.visited) {
    const [a, b] = center(cell.split(',').map(Number));
    circle(ctx, a, b, 2, '#3c6670');
  }
  for (const wall of maze.staticWalls) {
    if (maze.lit(wall.cell)) tile(ctx, center(wall.cell), '#436277', '#89abc4');
  }
  for (const wall of maze.walls) {
    if (wall.state !== 'lit') continue;
    const [a, b] = center(wall.position);
    tile(ctx, [a, b], '#81562d', '#ffd180');
    ctx.fillStyle = '#fff0c1';
    ctx.fillRect(a - 5, b - 6, 3, 12);
    ctx.fillRect(a + 2, b - 6, 3, 12);
    if (wall.flash > 0) {
      const phase = wall.flash / 0.4;
      ctx.beginPath(); ctx.arc(a, b - 21, 4 + 10 * (1 - phase), 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(255, 210, 128, ${phase})`; ctx.stroke();
    }
  }
  if (maze.lit(maze.level.finish)) {
    const [a, b] = center(maze.level.finish);
    circle(ctx, a, b, 14, '#9aefcc');
    circle(ctx, a, b, 9, '#1e5d54');
  }
  circle(ctx, x, y, 14, '#ffd18033');
  circle(ctx, x, y, 9, '#ffd180');
}
