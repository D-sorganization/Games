"""Terraced ridgelines, catwalks and per-runner fall recovery."""

from __future__ import annotations

import math
import os
from functools import lru_cache
from typing import TYPE_CHECKING, Any

import numpy as np

from games.shared.utils import has_line_of_sight as clear

if TYPE_CHECKING:
    from .game import Game
    from .map import Map


def unsafe(arena: Any, x: float, y: float) -> bool:
    land = getattr(arena, "terrain", None)
    return isinstance(land, Terrain) and land.unsafe(x, y)


class Terrain:
    def __init__(self, arena: Map, level: int):
        n = arena.size
        if n < 16 or level < 1:
            raise ValueError("Invalid crossing size or sector")
        self.kind = (
            "void",
            "lava",
            "water",
            "lava",
            "void",
            "water",
            "void",
            "lava",
            "water",
            "void",
            "water",
            "lava",
            "water",
        )[(level - 1) % 13]
        self.index = ("water", "lava", "void").index(self.kind)
        self.clock = 0
        c = n // 2
        y, x = np.indices((n, n)) - c
        # Vary the width and direction of the approaches by sector.
        side = np.abs(x)
        run = np.abs(y)
        span = min(c - 2, 6 + level % 4)
        self.site = False
        self.solids: tuple[Any, ...] = ()
        self.radius = span - 1
        self.crates: dict[tuple[int, int], int] = {}
        ridge = np.maximum(0, 8 - np.maximum(side - span + 2, run - 4))
        if level % 3 == 2:
            ridge = np.maximum(ridge, 6 - abs(run - 10) - side // 3)
        if level % 3 == 0:
            ridge = np.maximum(ridge, 5 - abs(side - 11) - abs(y + x // 2) // 3)
        elif level > 3:
            ridge = np.maximum(ridge, 5 - abs(run - 11) - abs(x - level % 6) // 4)
        self.z = np.minimum(8, ridge) * 0.15
        self.pits = (side > 0) & (side < span - 1) & (run < 3 + level % 2)
        self.deck = (side == 0) & (run < 5)
        self.drop = (0.6, 0.52, 1.3)[self.index]
        self.z[self.pits] -= self.drop
        # Clear both banks and a connected bypass around each fissure.
        for j, i in zip(
            *np.where((side <= span) & (run <= min(8, c - 2))), strict=True
        ):
            arena.grid[j][i] = 0

    def unsafe(self, x: float, y: float) -> bool:
        return (
            0 <= x < len(self.z)
            and 0 <= y < len(self.z)
            and bool(self.pits[int(y), int(x)])
        )

    def tick(self, game: Game) -> None:
        self.clock += 1
        p = game.player
        if not p.alive:
            return
        if p.upper:
            p.falling = 0
            return
        if not self.unsafe(p.x, p.y):
            if not p.elevation:
                p.foothold = (p.x, p.y)
            p.falling = 0
        elif not p.elevation and p.vertical_speed <= 0:
            p.falling += 1
            if p.falling >= 24:
                p.x, p.y = p.foothold
                p.falling = 0
                p.take_damage((12, 35, 25)[self.index])
                game.screen_shake = 8
                game.add_message(
                    self.kind.upper() + "   /   Field rescue", (255, 184, 84)
                )
                game.sound_manager.play_sound("shoot_laser")

    def floor(self, x: float, y: float) -> float:
        n = len(self.z) - 1
        return float(self.z[max(0, min(n, int(y))), max(0, min(n, int(x)))])

    def eye(self, p: Any) -> float:
        x, y = p.camera_origin or (p.x, p.y)
        from .foundry import TOP

        if p.upper:
            return TOP + 0.5 + p.eye_offset
        floor = self.floor(x, y)
        if self.unsafe(x, y) and not p.elevation:
            # Foundry already integrates elevation down to the pit. The
            # stepped renderer starts its fall at the local lip instead.
            if not self.site:
                floor += self.drop
            floor -= min(0.65, 0.0015 * p.falling**2)
        else:
            # Ease the eye across stair risers without softening drop edges.
            for dx, dy in ((1, 0), (0, 1)):
                f = (x * dx + y * dy) % 1 - 0.5
                u, v = x + math.copysign(dx, f), y + math.copysign(dy, f)
                if not self.unsafe(u, v) and abs(self.floor(u, v) - floor) < 0.46:
                    floor += abs(f) * (self.floor(u, v) - self.floor(x, y))
        return max(self.floor(x, y) + 0.06, floor + 0.5 + p.eye_offset)


try:
    from ._spans import sight as native
except ImportError:
    native = None
if os.environ.get("FF_NUMPY") == "1":
    native = None


@lru_cache(maxsize=8)
def _bounds(boxes: tuple[Any, ...]) -> Any:
    """Cache closed endpoints for the native query without duplicating geometry."""
    return np.asarray(
        [
            (*box.origin, *(a + b for a, b in zip(box.origin, box.size, strict=True)))
            for box in boxes
        ],
        dtype="f8",
    )


def has_line_of_sight(
    x: float,
    y: float,
    u: float,
    v: float,
    arena: Any,
    upper: bool = False,
    *,
    source_height: float = 0.5,
) -> bool:
    """Check each interval against its lowest ray height, including grazed corners."""
    from .map import Map
    from .solids import TOP, obstructed
    from .trace import crossings

    if not isinstance(arena, Map):
        return clear(x, y, u, v, arena)
    if min(x, y, u, v) < 0 or max(x, y, u, v) >= arena.size:
        return False
    land = getattr(arena, "terrain", None)
    start = end = 0.5
    boxes = None
    heights = None
    if isinstance(land, Terrain):
        start = land.floor(x, y) + max(0.01, source_height)
        end = (TOP if upper else land.floor(u, v)) + 0.5
        heights = land.z
        if (
            land.site
            and min(y, v) <= arena.size // 2 + 3
            and max(y, v) >= arena.size // 2 - 2
        ):
            boxes = _bounds(land.solids)
    if (
        native
        and isinstance(arena.grid, list)
        and (heights is None or heights.dtype == np.float64)
    ):
        return bool(native(arena.grid, heights, boxes, x, y, start, u, v, end))
    i, j = int(x), int(y)
    dz = end - start
    if arena.is_wall(x, y):
        return False
    for (a, b), time in crossings((x, y), (u, v)):
        if arena.is_wall(a + 0.5, b + 0.5):
            return False
        if (
            heights is not None
            and max(heights[j, i], heights[b, a]) > start + dz * time
        ):
            return False
        i, j = a, b
    return boxes is None or not obstructed(land, (x, y, start), (u, v, end))
