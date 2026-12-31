"""Small illustrated projectiles and depth-tested status effects for all editions."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .edition import uses_models
from .midway import PULSE_TICKS, Trick
from .visibility import Projection, place

if TYPE_CHECKING:
    from .game import Game

TINTS = ("#81f1ff", "#ff83dd", "#ffdd86", "#c49bff")
OUTLINE = "#331b3d"


def _duck(surface: pg.Surface, phase: int) -> None:
    wing = round(8 * math.sin(phase * math.pi / 4))
    for rect in ((16, 53, 95, 61), (57, 12, 57, 65), (20, 58 + wing, 63, 42)):
        pg.draw.ellipse(surface, OUTLINE, rect)
        pg.draw.ellipse(surface, "#ffb21b", pg.Rect(rect).inflate(-6, -6))
    pg.draw.ellipse(surface, "#ffda34", (27, 61 + wing, 51, 27))
    pg.draw.ellipse(surface, "#fff5ab", (72, 17, 22, 9))
    pg.draw.circle(surface, OUTLINE, (91, 39), 8)
    pg.draw.circle(surface, "white", (94, 36), 3)
    pg.draw.ellipse(surface, "#f4561d", (98, 50, 30, 12))


def _wheel(surface: pg.Surface, phase: int) -> None:
    for rect, tint in (
        ((1, 30, 126, 76), OUTLINE),
        ((4, 31, 120, 70), "#e47529"),
        ((10, 33, 108, 58), "#ffdb68"),
    ):
        pg.draw.ellipse(surface, tint, rect)
    for i in range(7):
        angle = i * math.tau / 7 + phase * 0.17
        center = (64 + round(39 * math.cos(angle)), 61 + round(19 * math.sin(angle)))
        pg.draw.circle(surface, "#bb242b", center, 8)
    pg.draw.circle(surface, "#bd2429", (64, 61), 9)


def _mirror(surface: pg.Surface, phase: int) -> None:
    pg.draw.circle(surface, OUTLINE, (64, 64), 55)
    for row in range(-3, 4):
        for col in range(-3, 4):
            if row * row + col * col > 11:
                continue
            shade = TINTS[(col * 3 + row + phase) % 4]
            pg.draw.rect(surface, shade, (58 + col * 14, 58 + row * 14, 12, 12))
    pg.draw.circle(surface, "white", (49, 35), 9)


def _foam(surface: pg.Surface) -> None:
    pg.draw.circle(surface, (49, 218, 248, 45), (64, 64), 60)
    for index, tint in enumerate(TINTS):
        start = index * math.pi / 2
        pg.draw.arc(
            surface, tint, (4, 4, 120, 120), start - 0.02, start + math.pi / 2 + 0.02, 4
        )
    pg.draw.arc(surface, "white", (12, 12, 104, 104), 1.7, 2.52, 6)
    pg.draw.circle(surface, "white", (25, 45), 6)
    pg.draw.ellipse(surface, "#8effeb", (70, 104, 20, 6))


@lru_cache(maxsize=64)
def icon(name: str, phase: int) -> pg.Surface:
    """Cache unscaled frames to keep memory bounded across depth changes."""
    surface = pg.Surface((128, 128), pg.SRCALPHA)
    if name == "duck":
        _duck(surface, phase)
    elif name == "pizza":
        _wheel(surface, phase)
    elif name == "disco":
        _mirror(surface, phase)
    elif name == "bubble":
        _foam(surface)
    elif name == "plunger":
        pg.draw.line(surface, "#ffd674", (20, 114), (77, 54), 14)
        pg.draw.ellipse(surface, OUTLINE, (33, 13, 87, 79))
        pg.draw.ellipse(surface, "#ef4243", (36, 16, 81, 73))
        pg.draw.ellipse(surface, "#991c39", (52, 20, 62, 56))
        pg.draw.arc(surface, "#ffae88", (40, 17, 74, 68), 1.9, 3.6, 6)
    else:
        for x, y in ((65, 64), (41, 50), (75, 37), (88, 76), (43, 88)):
            pg.draw.circle(surface, "#ffb439", (x, y), 28)
            pg.draw.circle(surface, "#fff3c3", (x - 3, y - 4), 25)
    return surface


def projectile(game: Game, shot: Trick, point: Projection, y: int) -> None:
    """Keep the trail and pulse in both views, using the mesh when present."""
    cast = game.raycaster
    depth, x, unit = point
    radius = max(6, min(90, round(unit * shot.size * (0.54 if shot.planted else 0.36))))
    phase = shot.age // 2 % 8
    extent = radius * 2
    if shot.weapon_type == "disco" and shot.planted:
        extent = round(radius * (1.6 + 3 * (shot.age % PULSE_TICKS) / PULSE_TICKS))
    bounds = pg.Rect(0, 0, extent * 2 + 6, extent * 2 + 6)
    bounds.center = x, y
    if not cast.cover.visible(bounds, depth - 0.001):
        return
    screen = game.screen
    with cast.cover.overlay(screen, depth, bounds):
        if shot.weapon_type == "disco" and shot.planted:
            tint = TINTS[shot.age // PULSE_TICKS % 4]
            ring = pg.Rect(0, 0, 2 * extent, extent)
            ring.center = (x, y)
            pg.draw.ellipse(screen, tint, ring, 2)
            pg.draw.ellipse(screen, "white", ring.inflate(-6, -5), 1)
        if uses_models(cast):
            return
        sprite = icon(shot.weapon_type, phase)
        if shot.weapon_type == "duck" and math.sin(shot.angle - game.player.angle) < 0:
            sprite = pg.transform.flip(sprite, True, False)
        side = radius * 2
        sprite = pg.transform.smoothscale(sprite, (side, side))
        screen.blit(sprite, sprite.get_rect(center=(x, y)))


def traps(game: Game) -> None:
    """A shell contracts before expiry. Never paint through a nearer wall."""
    from .midway import trapped

    for bot in trapped(game):
        mark = place(game, bot.x, bot.y)
        if not mark:
            continue
        size = float(bot.type_data.get("scale", 1))
        wave = 0.04 * math.sin(bot.suds * 0.16)
        side = min(930, max(22, round(mark.unit * size * (1.2 + wave))))
        bubble = pg.Rect(0, 0, side, side)
        bubble.center = mark.x, mark.feet - round(mark.unit * size * 0.5)
        if not game.raycaster.cover.visible(bubble, mark.depth - 0.001):
            continue
        with game.raycaster.cover.overlay(game.screen, mark.depth, bubble):
            layer = pg.transform.smoothscale(icon("bubble", 0), bubble.size)
            if bot.suds < 45:
                layer.set_alpha(round(175 + 75 * math.cos(bot.suds * 0.37)))
            game.screen.blit(layer, bubble)
