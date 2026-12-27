"""Place the sector gate on reachable ground and guide the runner back to it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .map import Map
from .navigation import routes
from .solids import TOP
from .terrain import Terrain, has_line_of_sight, unsafe

if TYPE_CHECKING:
    from .game import Game

Cell = tuple[int, int]
Point = tuple[float, float]


def settle(game: Game) -> None:
    """Leave room for the ring and keep its base away from the underside of stairs."""
    if not game.portal or not isinstance(game.game_map, Map):
        return
    arena, p = game.game_map, game.player
    x, y = game.portal["x"], game.portal["y"]
    start = p.foothold if p.upper or unsafe(arena, p.x, p.y) else (p.x, p.y)
    reach = routes(arena, (int(start[0]), int(start[1])), reverse=False)
    land = arena.terrain

    def valid(cell: Cell) -> bool:
        return not (
            isinstance(land, Terrain) and land.site and land.floor(*cell) >= TOP
        )

    # The defeat position can be pressed up against a wall, above a pit,
    # or on the last stair where a runner automatically mounts the gallery.
    i, j = int(x), int(y)
    if (i, j) not in reach or not valid((i, j)):
        i, j = min(
            (c for c in reach if valid(c)),
            key=lambda c: (c[0] + 0.5 - x) ** 2 + (c[1] + 0.5 - y) ** 2,
            default=(i, j),
        )
    game.portal.update(x=i + 0.5, y=j + 0.5)


def reachable(game: Game) -> bool:
    """A doorway across a corner cannot be touched through that corner."""
    if not game.portal or not isinstance(game.game_map, Map):
        return True
    p = game.player
    return has_line_of_sight(
        game.portal["x"], game.portal["y"], p.x, p.y, game.game_map
    )


def path(game: Game) -> list[Point]:
    """Return the local section of the shortest walkable route to the exit."""
    if not game.portal or not isinstance(game.game_map, Map):
        return []
    p = game.player
    if p.upper or unsafe(game.game_map, p.x, p.y):
        return []
    goal = int(game.portal["x"]), int(game.portal["y"])
    cell = int(p.x), int(p.y)
    table = routes(game.game_map, goal, reverse=True)
    if cell not in table:
        return []
    points = [(p.x, p.y)]
    while cell != goal and len(points) < 24:
        cell = table[cell]
        points.append((cell[0] + 0.5, cell[1] + 0.5))
    return points
