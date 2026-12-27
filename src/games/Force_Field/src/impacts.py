"""Spatial warning sounds and player-relative bearings for incoming fire."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .design import CORAL, ICE, INK

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .player import Player

LIFE = 44


@dataclass
class Direction:
    """Store an absolute bearing so turning to face danger rotates its marker."""

    angle: float
    blocked: bool
    remaining: int = LIFE


def strike(target: Player, damage: int, angle: float) -> None:
    """A blocked or damaging blow leaves a short-lived marker on its recipient."""
    health = target.health
    target.take_damage(damage)
    if health == target.health and not (target.shield_active and target.absorb_ticks):
        return
    fresh = Direction(angle, target.shield_active)
    earlier = [
        d
        for d in target.directions
        if abs(math.remainder(d.angle - angle, math.tau)) > 0.42
    ]
    target.directions = [*earlier[-3:], fresh]


def stereo(p: Player, x: float, y: float) -> tuple[float, float]:
    """Distance rolloff with audible crossfeed in the opposite ear."""
    dx, dy = x - p.x, y - p.y
    distance = math.hypot(dx, dy)
    pan = (dy * math.cos(p.angle) - dx * math.sin(p.angle)) / max(1, distance)
    gain = 1 / (1 + max(0.0, distance - 1.8) * 0.075)
    return gain * (1 - 0.78 * max(0.0, pan)), gain * (1 + 0.78 * min(0.0, pan))


def warning(game: Game, enemy: Bot, name: str) -> None:
    """Route enemy telegraphs through the attack channel when stereo is available."""
    from .sound import SoundManager

    mixer = game.sound_manager
    if isinstance(mixer, SoundManager):
        mixer.alert(name, stereo(game.player, enemy.x, enemy.y))
    else:
        mixer.play_sound(name)


@lru_cache(maxsize=4)
def _edges(size: tuple[int, int]) -> tuple[pg.Surface, ...]:
    """Build narrow gradients once. No red fill lies over targets or sights."""
    w, h = size
    edge = 99
    left = pg.Surface((edge, h), pg.SRCALPHA)
    top = pg.Surface((w, edge), pg.SRCALPHA)
    for i in range(edge):
        colour = (226, 19, 36, round(173 * (1 - i / edge) ** 2.35))
        pg.draw.line(left, colour, (i, 0), (i, h))
        pg.draw.line(top, colour, (0, i), (w, i))
    return (
        left,
        pg.transform.flip(left, True, False),
        top,
        pg.transform.flip(top, False, True),
    )


def _marker(screen: pg.Surface, angle: float, d: Direction) -> None:
    """An open arc marks impacts. A second inner line denotes absorption."""
    x, y = screen.get_rect().center
    age = LIFE - d.remaining
    radius = 103 + round(12 * max(0, 1 - age / 7) ** 2)
    arc = 0.30 * min(1, d.remaining / 14) + 0.035
    color = pg.Color(ICE if d.blocked else CORAL).lerp(
        INK, max(0, 1 - d.remaining / 10)
    )

    def point(a: float, r: int) -> tuple[int, int]:
        return x + round(math.sin(angle + a) * r), y - round(math.cos(angle + a) * r)

    for r in [radius, radius - 6] if d.blocked else [radius]:
        path = [point(arc * i / 12, r) for i in range(-12, 13)]
        pg.draw.lines(screen, INK, False, path, 6)
        pg.draw.lines(screen, color, False, path, 3)
        pg.draw.aalines(screen, color, False, path)
    arrow = [point(-0.084, radius + 4), point(0, radius + 14), point(0.084, radius + 4)]
    pg.draw.polygon(screen, INK, arrow)
    pg.draw.polygon(screen, color, arrow, 2)


def draw(screen: pg.Surface, p: Player, *, steady: bool = False) -> None:
    """Keep the centre unobscured through overlapping attacks."""
    if p.damage_flash_timer:
        w, h = screen.get_size()
        edges = _edges((w, h))
        for side, location in zip(
            edges,
            [
                (0, 0),
                (w - edges[1].get_width(), 0),
                (0, 0),
                (0, h - edges[3].get_height()),
            ],
            strict=True,
        ):
            side.set_alpha(min(65 if steady else 255, p.damage_flash_timer * 18))
            screen.blit(side, location)
    for marker in p.directions:
        _marker(screen, marker.angle - p.angle, marker)
