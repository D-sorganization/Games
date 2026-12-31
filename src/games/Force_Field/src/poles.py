"""Alternating magnetic polarity and cryogenic fracture."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from .constants import WEAPONS
from .firelight import PAINT, flare, project
from .particle_system import Particle
from .terrain import has_line_of_sight

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game


def discharge(game: Game, name: str, target: Bot | None, alt: bool) -> None:
    """Apply an aimed hit or an area effect bounded by both sight lines."""
    p = game.player
    data = WEAPONS[name]
    game.sound_manager.play_sound("shoot_" + name)
    x, y = (target.x, target.y) if target else (p.x, p.y)
    for enemy in game.entity_manager.get_active_enemies():
        if enemy is not target:
            if not alt or math.hypot(enemy.x - x, enemy.y - y) > 5:
                continue
            if not enemy.has_line_of_sight(game.game_map, p) or not has_line_of_sight(
                x, y, enemy.x, enemy.y, game.game_map
            ):
                continue
        damage = data["damage"]
        if name == "magnet":
            if alt:
                enemy.gust_angle = math.atan2(p.y - enemy.y, p.x - enemy.x)
                enemy.gust = min(
                    0.48, max(0, math.hypot(enemy.x - p.x, enemy.y - p.y) - 1.6) * 0.08
                )
            else:
                enemy.gust_angle = p.angle
                enemy.gust = 0.65
        elif alt:
            if not enemy.frozen:
                continue
            damage *= 10
            enemy.frozen = False
            enemy.frozen_timer = 0
            game.particle_system.blast(enemy.x, enemy.y, "freezer")
        else:
            enemy.freeze(210)
        game.particle_system.particles.append(
            Particle(enemy.x, enemy.y, timer=12, ptype=name)
        )
        game.combat_system.hazard_hit(enemy, damage, game.hero)


def beams(game: Game, origin: tuple[int, int]) -> None:
    """Draw the active tool from its moving muzzle to each hit point."""
    for beam in game.particle_system.particles:
        if beam.ptype != game.player.current_weapon or beam.ptype not in (
            "magnet",
            "prism",
        ):
            continue
        dest = project(game.raycaster, game.player, beam.x, beam.y, 0.48)
        if dest is None:
            continue
        x, y, _ = dest
        rgb = PAINT[beam.ptype]
        for width, color in ((6, rgb), (2, "white")):
            pg.draw.line(game.screen, color, origin, (x, y), width)
        for i in range(4):
            u = ((12 - beam.timer) / 12 + i) * 0.25
            center = round(x * u + origin[0] * (1 - u)), round(
                y * u + origin[1] * (1 - u)
            )
            r = round(20 - 14 * u)
            if beam.ptype == "magnet":
                pg.draw.circle(game.screen, rgb, center, r, 2)
            else:
                a, b = center
                pg.draw.polygon(
                    game.screen,
                    rgb,
                    [(a - r, b), (a, b - 2 * r), (a + r, b), (a, b + 2 * r)],
                    2,
                )
        flare(game.screen, x, y, beam.timer, rgb)
