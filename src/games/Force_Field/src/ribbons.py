"""Perspective-correct ribbons and illuminated floor pulses for trick rounds."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np
import pygame as pg

from . import visibility
from .midway import BEAT_RADIUS, PULSE_TICKS
from .trace import wall

if TYPE_CHECKING:
    from .game import Game
    from .midway import Trick

Point = tuple[int, int, float]
Tint = tuple[int, int, int]
COLORS: tuple[Tint, ...] = (
    (252, 79, 214),
    (90, 243, 249),
    (255, 206, 69),
    (164, 102, 255),
)


def stroke(
    screen: pg.Surface,
    cover: visibility.Visibility,
    points: Sequence[Point | None],
    tint: Tint,
    width: int,
) -> None:
    """Rasterize the visible samples of a line with reciprocal-depth interpolation."""
    segments = []
    viewport = screen.get_clip()
    for a, b in zip(points, points[1:], strict=False):
        if a is None or b is None:
            continue
        x, y, z = a
        u, v, w = b
        line = viewport.clipline(x, y, u, v)
        if not line:
            continue
        (x0, y0), (x1, y1) = line
        horizontal = abs(u - x) >= abs(v - y)
        delta = u - x if horizontal else v - y
        if not delta or min(z, w) <= 0:
            continue
        first = x0 - x if horizontal else y0 - y
        last = x1 - x if horizontal else y1 - y
        segments.append(
            (
                x,
                y,
                u - x,
                v - y,
                first / delta,
                last / delta,
                1 / z,
                1 / w,
                abs(last - first) + 1,
            )
        )
    if not segments:
        return
    data = np.asarray(segments)
    sizes = data[:, 8].astype(int)
    index = np.repeat(np.arange(len(sizes)), sizes)
    x, y, dx, dy, near, far, iz, iw, count = data[index].T
    t = (np.arange(len(x)) - (np.cumsum(sizes) - sizes)[index]) / np.maximum(
        1, count - 1
    )
    k = np.clip(near + t * (far - near), 0, 1)
    a1 = np.rint(x + k * dx).astype(int)
    b1 = np.rint(y + k * dy).astype(int)
    depth = 1 / (iz + (iw - iz) * k)
    pixels = pg.surfarray.pixels2d(screen)
    for i in range(width // 2, -1, -1):
        ink = screen.map_rgb(tuple(c // 2 for c in tint) if i else tint)
        for sign in (1, -1) if i else (1,):
            column = a1 + np.where(abs(dx) < abs(dy), i * sign, 0)
            row = b1 + np.where(abs(dx) >= abs(dy), i * sign, 0)
            valid = (
                (column >= viewport.left)
                & (column < viewport.right)
                & (row >= viewport.top)
                & (row < viewport.bottom)
            )
            a2, b2 = column[valid], row[valid]
            visible = cover.depth[a2, b2] + 0.012 >= depth[valid]
            pixels[a2[visible], b2[visible]] = ink
    del pixels


def place(game: Game, x: float, y: float, z: float) -> Point | None:
    """Use absolute world height with the active camera's projection."""
    cast = game.raycaster
    mark = visibility.project(game.player, x, y, cast.half, bool(cast.world))
    if not mark or mark.depth < 0.12:
        return None
    return mark.x, round(cast.horizon + (cast.eye - z) * mark.unit), mark.depth


def dance_floor(game: Game, shot: Trick) -> None:
    """Expand a wave up to the exact damage radius, clipped to clear floor tiles."""
    cast = game.raycaster
    land = cast.land
    phase = (shot.age % PULSE_TICKS) / PULSE_TICKS
    radius = max(0.18, phase * BEAT_RADIUS)
    tint = COLORS[shot.age // PULSE_TICKS % 4]
    foot = land.floor(shot.x, shot.y) if land else 0.0
    height = foot + shot.z
    points: list[Point | None] = []
    if shot.z > 1.1 or math.hypot(game.player.x - shot.x, game.player.y - shot.y) > 20:
        return
    for i in range(49):
        angle = i * math.tau / 48
        x, y = shot.x + radius * math.cos(angle), shot.y + radius * math.sin(angle)
        floor = land.floor(x, y) if land else 0.0
        if abs(floor - foot) > 0.46 or wall(game.game_map, (shot.x, shot.y), (x, y)):
            points.append(None)
        else:
            points.append(place(game, x, y, floor + 0.05))
    stroke(game.screen, cast.cover, points, tint, 3)
    origin = place(game, shot.x, shot.y, height)
    if not origin:
        return
    for i in range(4):
        angle = i * math.pi * 0.5 + shot.age * 0.065
        x = shot.x + 1.6 * math.cos(angle)
        y = shot.y + 1.6 * math.sin(angle)
        if not wall(game.game_map, (shot.x, shot.y), (x, y)):
            tip = place(game, x, y, foot + 0.06)
            stroke(
                game.screen,
                cast.cover,
                [origin, tip],
                COLORS[(shot.age // PULSE_TICKS + i) % 4],
                1,
            )


def tether(game: Game, shot: Trick) -> None:
    """Anchor the reel to its actual owner, including after a camera change."""
    cast = game.raycaster
    floor = cast.land.floor(shot.x, shot.y) if cast.land else 0.0
    end = place(game, shot.x, shot.y, floor + shot.z)
    if not end:
        return
    p = shot.owner
    z = cast.land.eye(p) if cast.land else 0.5
    dx, dy = math.cos(p.angle), math.sin(p.angle)
    start = place(
        game, p.x + 0.38 * dx - 0.105 * dy, p.y + 0.38 * dy + 0.105 * dx, z - 0.14
    )
    if not start:
        return
    line = [start, end]
    stroke(game.screen, cast.cover, line, (48, 28, 38), 5)
    stroke(
        game.screen,
        cast.cover,
        line,
        (255, 212, 95) if shot.planted else (233, 130, 59),
        3,
    )
