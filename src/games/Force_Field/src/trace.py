"""Grid traversal shared by ordnance, melee and blast checks."""

from __future__ import annotations

import math
from collections.abc import Iterator
from typing import Any

Position = tuple[float, float]
Cell = tuple[int, int]
EPSILON = 1e-10


def crossings(start: Position, end: Position) -> Iterator[tuple[Cell, float]]:
    """Yield entered cells in order, including the sides of a grazed corner."""
    x, y = start
    i, j = math.floor(x), math.floor(y)
    dx, dy = end[0] - x, end[1] - y
    sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    tx = (i + (sx > 0) - x) / dx if dx else math.inf
    ty = (j + (sy > 0) - y) / dy if dy else math.inf
    step_x = abs(1 / dx) if dx else math.inf
    step_y = abs(1 / dy) if dy else math.inf
    while min(tx, ty) <= 1:
        t = min(tx, ty)
        if abs(tx - ty) < EPSILON:
            yield (i + sx, j), t
            yield (i, j + sy), t
        if tx <= t + EPSILON:
            tx += step_x
            i += sx
        if ty <= t + EPSILON:
            ty += step_y
            j += sy
        yield (i, j), t


def wall(arena: Any, start: Position, end: Position) -> Cell | None:
    """Return the first solid cell on a finite segment, including short diagonals."""
    for (i, j), _ in crossings(start, end):
        if arena.is_wall(i + 0.5, j + 0.5):
            return i, j
    return None


def exposed(game: Any, source: Position, target: Any, height: float = 0.5) -> bool:
    """Block splash or contact through walls, terrain ridges and upper decks."""
    from .map import Map
    from .terrain import has_line_of_sight

    arena = getattr(game, "game_map", None)
    if not isinstance(arena, Map):
        return True
    return has_line_of_sight(
        *source,
        target.x,
        target.y,
        arena,
        getattr(target, "upper", False) is True,
        source_height=height,
    )


def contact(game: Any, shot: Any, player: Any) -> bool:
    """Resolve contact at the shot's current world height, including upper decks."""
    from .map import Map
    from .solids import obstructed
    from .terrain import Terrain

    arena = getattr(game, "game_map", None)
    if not isinstance(arena, Map):
        return True
    a, b = (shot.x, shot.y), (player.x, player.y)
    if wall(arena, a, b):
        return False
    land = arena.terrain
    if not isinstance(land, Terrain):
        return True
    height = land.floor(*a) + shot.z
    return not obstructed(land, (*a, height), (*b, height))
