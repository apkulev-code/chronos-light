export function createScenarios(restart, getMaze) {
  const registry = {
    restart() { restart(); return 'Новая партия.'; },
    demo() {
      restart();
      const maze = getMaze();
      const wall = maze.walls.find(item => maze.wallLit(item.position));
      if (!wall) return 'В стартовом луче нет стены.';
      maze.step(1 / 120, null, wall.position);
      return 'Янтарная стена впереди замирает. Отведи курсор, затем посвети на неё снова.';
    },
  };
  return Object.freeze(registry);
}
