"""A raised gantry spans a navigable crystal grotto in the central clearing."""

from __future__ import annotations

import math
from typing import Any

from .solids import SOFFIT as SOFFIT
from .solids import TOP as TOP
from .solids import crosses_ridge, gallery, obstructed


def build(arena: Any) -> None:
    """Reserve dry approaches on both sides. Keep the centre lane open."""
    land = arena.terrain
    c = arena.size // 2
    r = land.radius
    land.site = True
    land.solids = gallery(c, r)
    for sign in (-1, 1):
        x = c + sign * r
        for j in range(-6, 2):
            land.z[c + j, x] = min(TOP, 0.75 + (j + 7) * (TOP - 0.75) / 7)
        for dx, dy in [(2, -5), (4, 5)]:
            key = c + sign * dx, c + dy
            arena.grid[key[1]][key[0]] = 1
            land.crates[key] = 55
    for j in range(-2, 3):
        arena.ceilings[c, c + j] = SOFFIT - land.floor(c, c + j)


def over(land: Any, x: float, y: float) -> bool:
    """Footprint of the second floor, independent of the cave beneath."""
    c = len(land.z) // 2
    return land.site and (
        (c - land.radius <= x < c + land.radius + 1 and c <= y < c + 2)
        or (c <= x < c + 1 and c - 2 <= y < c + 3)
    )


def traverse(land: Any, p: Any, x: float, y: float) -> None:
    """Mount stairs from below, retain the chosen storey and fall off edges."""
    before = TOP if p.upper else land.floor(x, y)
    feet = before + p.elevation
    if not p.upper and crosses_ridge(land, (x, y), (p.x, p.y), feet, grounded=False):
        p.x, p.y = x, y
        return
    floor = land.floor(p.x, p.y)
    under = over(land, p.x, p.y)
    above = under and (feet >= TOP - 0.06 or floor == TOP and feet >= TOP - 0.34)
    target = TOP if above else floor
    # Airborne elevation is measured from the current supporting surface.
    # Entering a new cell must never add an extra staircase or deck height.
    if (target > feet + 0.34 and (not land.unsafe(x, y) or target == TOP)) or (
        under and not above and feet + 0.8 - p.duck_depth > SOFFIT
    ):
        p.x, p.y = x, y
        return
    if p.elevation > 0 or before - target > 0.34:
        p.elevation = max(0.0, feet - target)
    p.upper = above


def clear(
    land: Any, x: float, y: float, u: float, v: float, start: float, end: float
) -> bool:
    """Test a segment against the physical thickness of the gantry."""
    return not obstructed(land, (x, y, start), (u, v, end))


def impact(game: Any, x: float, y: float, amount: int) -> None:
    """A destroyed barricade opens the same cell to navigation, aim and rendering."""
    arena = getattr(game, "game_map", None)
    land = getattr(arena, "terrain", None)
    if arena is None or land is None or not getattr(land, "crates", None):
        return
    key = int(x), int(y)
    if key not in land.crates:
        return
    land.crates[key] -= amount
    a, b = key
    if land.crates[key] > 0:
        game.particle_system.blast(a + 0.5, b + 0.5, "pulse")
        return
    del land.crates[key]
    arena.grid[b][a] = game.raycaster.np_grid[b, a] = 0
    game.particle_system.blast(a + 0.5, b + 0.5, "c4")
    game.sound_manager.play_sound("boom_real")
    game.screen_shake = 5


def structures(g: Any, land: Any) -> None:
    """Emit the elevated gallery, buttresses, cascades and irregular rock vault."""
    c = len(land.z) // 2
    for box in land.solids:
        g.slab(box.layer, *box.origin, *box.size)
    axis = c + 0.5
    for side in (-1, 1):

        def at(distance: float, sign: int = side) -> float:
            return axis + sign * distance

        for i in range(10):

            def ring(t: int, at: Any = at) -> list[Any]:
                a = at(0.73 + 0.16 * math.sin(t * 31))
                b = at(1.38 + 0.27 * math.cos(t * 17))
                h = 2.22 + 0.22 * math.sin(t * 4)
                v = c - 2 + t * 0.5
                return [(b, v, -0.3), (a, v, h), (axis, v, SOFFIT), (b, v, TOP)]

            left, right = ring(i), ring(i + 1)
            for j in range(3):
                g.face(6, [left[j + 1], right[j + 1], right[j], left[j]], 0.5, 1)
            if i == 0:
                g.face(6, left)
            if i == 9:
                g.face(6, right)
        x = at(3.4)
        for y in [c - 0.92, c + 2.12]:
            g.face(
                7,
                [
                    (x - 0.82, y, SOFFIT),
                    (x + 0.82, y, SOFFIT),
                    (x + 0.97, y - 0.15, -0.32),
                    (x - 0.97, y - 0.15, -0.32),
                ],
            )
        for i in range(5):
            xx = at(1.47 + i * 0.41)
            g.slab(
                6,
                xx - 0.24,
                c - 1.04 - 0.27 * math.sin(i),
                -0.4,
                0.48,
                1.25,
                1.9 + 0.63 * math.cos(i * 7),
            )
