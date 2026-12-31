"""Dry route fields for enemies that lose a straight approach to their target."""

from __future__ import annotations

import math
from collections import deque
from functools import lru_cache
from typing import TYPE_CHECKING

import numpy as np

from .map import Map
from .terrain import Terrain

if TYPE_CHECKING:
    from .bot import Bot
    from .player import Player

Location = tuple[float, float]
Cell = tuple[int, int]


@lru_cache(maxsize=20)
def _wave(
    grid: tuple[bytes, ...],
    holes: bytes,
    heights: bytes,
    root: Cell,
    reverse: bool | None,
) -> dict[Cell, Cell]:
    """Build a dry route tree. A drop can be walked in only one direction."""
    size = len(grid)
    z = np.frombuffer(heights, dtype=np.float64)
    links = {root: root}
    queue = deque([root])
    while queue:
        cell = queue.popleft()
        x, y = cell
        for i, j in ((x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)):
            if (i, j) in links or not (0 < i < size - 1 and 0 < j < size - 1):
                continue
            if grid[j][i] or (holes and holes[j * size + i]):
                continue
            if heights:
                rise = z[j * size + i] - z[y * size + x]
                if (
                    abs(rise) if reverse is None else -rise if reverse else rise
                ) > 0.34:
                    continue
            links[i, j] = cell
            queue.append((i, j))
    return links


def routes(arena: Map, root: Cell, *, reverse: bool | None = None) -> dict[Cell, Cell]:
    """A changed crate, fissure or stair layout invalidates the cached path."""
    land = getattr(arena, "terrain", None)
    holes = land.pits.tobytes() if isinstance(land, Terrain) else b""
    z = (
        land.z.astype("f8", copy=False).tobytes()
        if isinstance(land, Terrain) and land.site
        else b""
    )
    return _wave(tuple(bytes(row) for row in arena.grid), holes, z, root, reverse)


def step(arena: Map, source: Location, target: Location) -> Location | None:
    """Return the next walkable cell. The compact grid key tracks broken crates."""
    table = routes(arena, (int(target[0]), int(target[1])))
    cell = table.get((int(source[0]), int(source[1])))
    return None if cell is None else (cell[0] + 0.5, cell[1] + 0.5)


def bearing(bot: Bot, arena: Map, player: Player) -> float:
    """Keep the firing angle independent from the direction used to flank."""
    if not bot.detour or not isinstance(arena, Map):
        return bot.angle
    if bot.waypoint is None or math.dist((bot.x, bot.y), bot.waypoint) < max(
        0.09, bot.speed
    ):
        goal = (player.x, player.y)
        if (
            math.dist((bot.x, bot.y), goal) < 1.2 or not getattr(arena, "terrain", None)
        ) and bot.has_line_of_sight(arena, player):
            bot.detour = False
            bot.waypoint = None
            return bot.angle
        bot.waypoint = step(arena, (bot.x, bot.y), goal)
        if bot.waypoint is None:
            bot.detour = False
            return bot.angle
    return math.atan2(bot.waypoint[1] - bot.y, bot.waypoint[0] - bot.x)


def progress(bot: Bot, arena: Map, source: Location) -> None:
    """Only pay for routing when the intended motion has actually stalled."""
    if not isinstance(arena, Map):
        return
    if math.hypot(bot.x - source[0], bot.y - source[1]) < bot.speed * 0.24:
        bot.stuck += 1
    else:
        bot.stuck = 0
    if bot.stuck >= 7:
        bot.detour = True
        bot.waypoint = None
        bot.stuck = 0
