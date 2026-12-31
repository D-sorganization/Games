"""Depth-tested tracer trails, muzzle bloom and weapon furniture."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg
from . import visibility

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
    gpu = bool(getattr(cast, "world", None))
    point = visibility.project(p, x, y, cast.half, gpu)
    if point is None or not 0 <= point.x < cfg.SCREEN_WIDTH or point.depth < 0.18:
        return None
    y_screen = round(
        cast.horizon
        + ((cast.above(x, y) if getattr(cast, "land", None) else 0.5) - z) * point.unit
    )
    if gpu or getattr(cast, "land", None):
        if (
            0 <= y_screen < cfg.SCREEN_HEIGHT
            and cast.cover.depth[point.x, y_screen] + 0.025 < point.depth
        ):
            return None
        return point.x, y_screen, point.unit
    ray = point.x * len(cast.z_buffer) // cfg.SCREEN_WIDTH
    wall = cast.z_buffer[ray]
    if math.hypot(x - p.x, y - p.y) > wall + 0.02:
        angle = (2 * ray / max(1, len(cast.z_buffer) - 1) - 1) * cast.half
        roof = cast.horizon - cfg.SCREEN_HEIGHT * cast.zoom * 0.5 / max(
            0.01, wall * math.cos(angle)
        )
        if y_screen >= roof:
            return None
    return point.x, y_screen, point.unit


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
        timer = game.sector.timer if b is game.sector.guard else b.attack_timer
        charge = b.winding_up(timer) and b.has_line_of_sight(game.game_map, p)
        if not charge and b.shoot_animation <= 0:
            continue
        center = project(cast, p, b.x, b.y, 0.56)
        if center:
            x, y, unit = center
            bounds = pg.Rect(x - 120, y - 120, 240, 240)
            with cast.cover.overlay(
                screen, cfg.SCREEN_HEIGHT * cast.zoom / unit, bounds
            ):
                if charge:
                    r = max(
                        9, min(80, round(unit * (0.09 + 0.19 * timer / b.cue_length)))
                    )
                    pg.draw.circle(screen, "#ff8640", (x, y), r, 3)
                    flare(screen, x, y, round(r * 0.43), HOT)
                    continue
                if b.shoot_animation <= 0.3:
                    pg.draw.circle(
                        screen, "#7fb2cb", (x, y), max(4, min(25, int(unit * 0.08))), 2
                    )
                    continue
                flash(
                    screen,
                    x,
                    y,
                    max(3, min(48, int(0.12 * unit * b.shoot_animation))),
                    HOT,
                )
    from . import midway_art, ribbons
    from .midway import Trick

    midway_art.traps(game)
    for shot in game.projectiles:
        if isinstance(shot, Trick) and shot.alive:
            if shot.weapon_type == "disco" and shot.planted:
                ribbons.dance_floor(game, shot)
            elif shot.weapon_type == "plunger":
                ribbons.tether(game, shot)
        point = visibility.project(p, shot.x, shot.y, cast.half, bool(cast.world))
        if point is None or point.depth < 0.18 or not shot.alive:
            continue
        depth, x, unit = point
        y = round(cast.horizon + (cast.above(shot.x, shot.y) - shot.z) * unit)
        if isinstance(shot, Trick):
            midway_art.projectile(game, shot, point, y)
            continue
        bounds = pg.Rect(x - 120, y - 120, 241, 241)
        if not cast.cover.visible(bounds, depth - 0.001):
            continue
        radius = max(3, min(38, int(unit * shot.size * 0.29)))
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
            bounds.union_ip(pg.Rect(end[0] - 12, end[1] - 12, 25, 25))
        else:
            end = None
        with cast.cover.overlay(screen, depth, bounds):
            if shot.weapon_type in ("bee", "hive"):
                from . import hive

                hive.draw(screen, shot, (x, y), radius, p.angle)
                continue
            if shot.weapon_type == "bands":
                loop = pg.Rect(0, 0, radius * 4, radius * 2)
                loop.center = x, y
                pg.draw.ellipse(screen, "#501d23", loop, max(2, radius // 2))
                pg.draw.ellipse(screen, color, loop, max(1, radius // 3))
                if end:
                    pg.draw.aaline(screen, color, end[:2], (x, y))
                continue
            if shot.weapon_type == "c4":
                from .armory import receiver

                shell = receiver("c4", max(26, radius * 4))
                screen.blit(shell, shell.get_rect(center=(x, y)))
                flare(screen, x, y, max(2, radius // 3), HOT)
                continue
            if end:
                pg.draw.line(screen, color, end[:2], (x, y), max(1, radius // 2))
                pg.draw.aaline(screen, WHITE, end[:2], (x, y))
            flare(screen, x, y, radius, color)
            if not shot.is_player:
                pg.draw.circle(screen, color, (x, y), round(radius * 1.65), 2)
            elif shot.weapon_type == "diaper":
                roll = pg.Rect(0, 0, 3 * radius, 2 * radius)
                roll.center = x, y
                pg.draw.rect(screen, "#fff8dc", roll, border_radius=radius)
                pg.draw.ellipse(
                    screen, "#89cbea", roll.inflate(-radius, 0), max(1, radius // 4)
                )
                pg.draw.ellipse(
                    screen, "#79598e", roll.inflate(-2 * radius, -radius), 2
                )
            elif shot.weapon_type in ("slimer", "snot"):
                for i in range(3):
                    offset = (
                        x + int(math.sin(i * 4 + shot.x) * radius),
                        y + int(math.cos(i * 4) * radius),
                    )
                    pg.draw.circle(screen, color, offset, max(2, radius // 2))


PAINT = {
    **{
        name: data["projectile_color"]
        for name, data in cfg.WEAPONS.items()
        if "projectile_color" in data
    },
    "lightning": (85, 183, 255),
    "prism": (87, 232, 255),
    "magnet": (255, 150, 39),
    "bands": (255, 184, 43),
    "snot": (139, 255, 44),
    "diaper": (205, 86, 255),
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
