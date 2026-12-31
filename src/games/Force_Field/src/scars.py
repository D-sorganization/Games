"""Temporary impact marks and short-lived fragments on opaque wall faces."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .trace import Position, crossings

if TYPE_CHECKING:
    from .game import Game

LIMIT = 22
LIFE = 290
SPARKS = 17
TINTS = {
    "plasma": (73, 205, 255),
    "freezer": (169, 245, 255),
    "laser": (255, 63, 114),
    "slimer": (140, 255, 67),
    "snot": (144, 239, 66),
    "duck": (255, 215, 51),
    "pizza": (255, 100, 45),
    "bubble": (148, 222, 252),
    "disco": (243, 101, 248),
    "bands": (255, 134, 116),
    "pulse": (77, 255, 211),
}


@dataclass
class Mark:
    """A contact position, outward unit normal and wall cell in world space."""

    x: float
    y: float
    z: float
    nx: int
    ny: int
    cell: tuple[int, int]
    color: tuple[int, int, int]
    age: int = 0


def stamp(
    game: Game, start: Position, end: Position, height: float, weapon: str
) -> None:
    """Place one mark at the first tile boundary, including grazed corners."""
    from .map import Map
    from .particle_system import ParticleSystem

    arena = game.game_map
    pool = game.particle_system
    if not isinstance(pool, ParticleSystem) or not isinstance(arena, Map):
        return
    ox, oy = start
    dx, dy = end[0] - ox, end[1] - oy
    land = getattr(arena, "terrain", None)
    for (i, j), t in crossings(start, end):
        if not arena.is_wall(i + 0.5, j + 0.5):
            continue
        x, y = ox + t * dx, oy + t * dy
        face_x = dx and abs(x - i - (dx < 0)) < 1e-6
        nx = (-1 if dx > 0 else 1) if face_x else 0
        ny = 0 if face_x else (-1 if dy > 0 else 1)
        if not (0 <= i < arena.size and 0 <= j < arena.size):
            return
        z = height + (land.floor(*start) if land else 0.0)
        base = land.floor(i, j) if land else 0.0
        if 0.04 < z - base < 0.96 and 0.05 < (y if nx else x) % 1 < 0.95:
            pool.scars.append(
                Mark(x, y, z, nx, ny, (i, j), TINTS.get(weapon, (255, 165, 56)))
            )
            del pool.scars[:-LIMIT]
        return


@lru_cache(maxsize=1)
def soot() -> pg.Surface:
    """Paint a dark recess with a raised metal lip and an irregular outline."""
    plate = pg.Surface((84, 84), pg.SRCALPHA)
    for radius in range(40, 14, -1):
        alpha = round(158 * ((41 - radius) / 26) ** 1.55)
        pg.draw.circle(plate, (17, 10, 15, alpha), (42, 42), radius)
    for i in range(13):
        a = i * math.tau / 13
        r = 16 + 6 * math.cos(7 * a)
        pg.draw.line(
            plate,
            (18, 18, 27, 169),
            (42, 42),
            (42 + r * math.sin(a), 42 + r * math.cos(a)),
            3,
        )
    pg.draw.circle(plate, (224, 196, 144, 228), (42, 44), 13)
    pg.draw.circle(plate, (5, 9, 16, 235), (42, 41), 13)
    pg.draw.circle(plate, (39, 32, 30, 244), (42, 42), 8)
    return plate


def _debris(game: Game, m: Mark) -> None:
    """Launch hot fragments into the open half-space, then curve downward."""
    from .ribbons import place

    cover, screen = game.raycaster.cover, game.screen
    for i in range(6):
        phase = i * 2.4 + m.x * 6.4 + m.y * 2.6
        speed = 1.45 + 0.79 * math.sin(phase * 5)
        dx = m.nx * speed - m.ny * math.cos(phase) * 2.3
        dy = m.ny * speed + m.nx * math.cos(phase) * 2.3
        vz = 0.8 + math.sin(phase) * 1.8
        ends = []
        for tick in (m.age + 1, m.age + 2.4):
            t = tick / 60
            x, y = m.x + t * dx, m.y + t * dy
            z = m.z + t * (vz - 4.905 * t)
            if (
                game.game_map.is_wall(x, y)
                or (game.raycaster.land and game.raycaster.land.floor(x, y) >= z)
                or z < 0
            ):
                break
            point = place(game, x, y, z)
            if not point:
                break
            ends.append(point)
        if len(ends) != 2:
            continue
        (x0, y0, d0), (x1, y1, d1) = ends
        bounds = pg.Rect(
            min(x0, x1) - 2, min(y0, y1) - 2, abs(x0 - x1) + 5, abs(y0 - y1) + 5
        )
        if screen.get_rect().colliderect(bounds):
            with cover.overlay(screen, max(d0, d1), bounds):
                pg.draw.line(screen, m.color, (x0, y0), (x1, y1), 2 if m.age < 9 else 1)
                if m.age < 10:
                    pg.draw.circle(screen, "#fff5b7", (x1, y1), 2)


def draw(game: Game) -> None:
    """Layer decals behind live actors and erase breached surfaces immediately."""
    from . import visibility
    from .firelight import flare

    p, c, screen = game.player, game.raycaster, game.screen
    for m in game.particle_system.scars:
        if not game.game_map.is_wall(*m.cell):
            continue
        normal = (p.x - m.x) * m.nx + (p.y - m.y) * m.ny
        if normal <= 0:
            continue
        pt = visibility.project(p, m.x, m.y, c.half, bool(c.world))
        if not pt or not 0.22 < pt.depth < 19:
            continue
        y = round(c.horizon + (c.eye - m.z) * pt.unit)
        x = pt.x
        if not (
            -120 < x < screen.get_width() + 120 and -120 < y < screen.get_height() + 120
        ):
            continue
        height = max(3, min(138, round(pt.unit * 0.115)))
        width = max(
            2, round(height * normal / max(0.01, math.hypot(p.x - m.x, p.y - m.y)))
        )
        radius = max(9, height)
        box = pg.Rect(x - radius, y - radius, 2 * radius + 1, 2 * radius + 1)
        if not c.cover.visible(box, pt.depth - 0.025):
            continue
        with c.cover.overlay(screen, pt.depth - 0.025, box):
            image = pg.transform.smoothscale(soot(), (width, height))
            if m.age > LIFE - 48:
                image.set_alpha((LIFE - m.age) * 5)
            screen.blit(image, image.get_rect(center=(x, y)))
            if m.age < 9:
                flare(
                    screen,
                    x,
                    y,
                    max(1, min(21, round(height * (9 - m.age) * 0.023))),
                    m.color,
                )
        if m.age < SPARKS:
            _debris(game, m)
