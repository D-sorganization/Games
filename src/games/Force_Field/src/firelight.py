"""Depth-tested tracer trails, muzzle bloom and weapon furniture."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg

if TYPE_CHECKING:
    from .breach import Breach
    from .game import Game
    from .player import Player

Color = tuple[int, int, int]
HOT = (255, 95, 30)
WHITE = (255, 251, 222)


def project(
    cast: Breach, p: Player, x: float, y: float, z: float
) -> tuple[int, int, float] | None:
    dx, dy = x - p.x, y - p.y
    angle = math.remainder(math.atan2(dy, dx) - p.angle, math.tau)
    distance = math.hypot(dx, dy)
    if abs(angle) >= cast.half or distance < 0.18:
        return None
    frac = 0.5 + 0.5 * angle / cast.half
    if (
        distance
        > cast.z_buffer[min(len(cast.z_buffer) - 1, int(frac * len(cast.z_buffer)))]
        + 0.02
    ):
        return None
    unit = cfg.SCREEN_HEIGHT * cast.zoom / distance
    return round(cfg.SCREEN_WIDTH * frac), round(cast.horizon + (0.5 - z) * unit), unit


@lru_cache(maxsize=96)
def glow(color: Color, radius: int) -> pg.Surface:
    layer = pg.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -2):
        amount = (1 - r / radius) ** 2
        pg.draw.circle(
            layer, tuple(round(c * amount) for c in color), (radius, radius), r
        )
    return layer


def flare(screen: pg.Surface, x: int, y: int, r: int, color: Color) -> None:
    radius = max(8, min(120, r * 4)) // 4 * 4
    screen.blit(
        glow(color, radius), (x - radius, y - radius), special_flags=pg.BLEND_RGB_ADD
    )
    pg.draw.circle(screen, color, (x, y), r)
    pg.draw.circle(screen, WHITE, (x, y), max(1, r // 2))


def flash(screen: pg.Surface, x: int, y: int, size: int, color: Color) -> None:
    points = []
    for i in range(16):
        a = i * math.pi / 8
        length = size * (0.42 if i % 2 else 1.6 + 0.5 * math.sin(i * 5))
        points.append((x + length * math.cos(a), y + length * math.sin(a)))
    pg.draw.polygon(screen, color, points)
    flare(screen, x, y, size, color)


def draw(cast: Breach, game: Game) -> None:
    p = game.player
    screen = game.screen
    for b in game.entity_manager.get_active_enemies():
        if b.shoot_animation <= 0.3:
            continue
        center = project(cast, p, b.x, b.y, 0.56)
        if center:
            x, y, unit = center
            flash(
                screen, x, y, max(3, min(48, int(0.12 * unit * b.shoot_animation))), HOT
            )
    for shot in game.projectiles:
        head = project(cast, p, shot.x, shot.y, shot.z)
        if not head:
            continue
        x, y, unit = head
        radius = max(3, min(38, int(unit * shot.size * 0.29)))
        if shot.weapon_type in ("bee", "hive"):
            from . import hive

            hive.draw(screen, shot, (x, y), radius, p.angle)
            continue
        if shot.weapon_type == "c4":
            rect = pg.Rect(0, 0, radius * 3, radius * 2)
            rect.center = (x, y)
            pg.draw.rect(screen, "#152337", rect)
            pg.draw.rect(screen, "#ff9b39", rect, 2)
            flare(screen, x, y, max(2, radius // 3), HOT)
            continue
        color = shot.color if shot.is_player or shot.color != (255, 0, 0) else HOT
        trail = min(1.3, shot.speed * 6)
        end = project(
            cast,
            p,
            shot.x - trail * math.cos(shot.angle),
            shot.y - trail * math.sin(shot.angle),
            shot.z - shot.vz * 3,
        )
        if end and math.dist((x, y), end[:2]) < 300:
            pg.draw.line(screen, color, end[:2], (x, y), max(1, radius // 2))
            pg.draw.aaline(screen, WHITE, end[:2], (x, y))
        flare(screen, x, y, radius, color)
        if not shot.is_player:
            pg.draw.circle(screen, color, (x, y), round(radius * 1.65), 2)
        elif shot.weapon_type == "slimer":
            for i in range(3):
                offset = (
                    x + int(math.sin(i * 4 + shot.x) * radius),
                    y + int(math.cos(i * 4) * radius),
                )
                pg.draw.circle(screen, color, offset, max(2, radius // 2))


PAINT = {
    "freezer": (80, 220, 255),
    "bfg": (137, 255, 55),
    "pulse": (177, 92, 255),
    "laser": (255, 35, 48),
    "rocket": (255, 185, 45),
    "flamethrower": HOT,
    "shotgun": (250, 154, 78),
}


@lru_cache(maxsize=12)
def equipment(weapon: str) -> pg.Surface:
    from .armory import receiver

    return receiver(weapon, 555)
