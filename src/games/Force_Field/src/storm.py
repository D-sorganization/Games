"""Conduct an electric strike, then animate branches without touching sim RNG."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from games.shared.utils import has_line_of_sight

from . import firelight
from .constants import WEAPONS
from .particle_system import Particle

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game


def strike(game: Game, target: Bot | None, storm: bool) -> None:
    p = game.player
    game.sound_manager.play_sound("shoot_lightning")
    data = WEAPONS["lightning"]
    if target is None:
        distance = (
            min(data["range"], game.raycaster.cast_ray(p.x, p.y, p.angle)[0]) - 0.04
        )
        x, y = p.x + distance * math.cos(p.angle), p.y + distance * math.sin(p.angle)
    else:
        x, y = target.x, target.y
    sparks = game.particle_system.particles
    sparks.append(Particle(x, y, timer=8, ptype="bolt"))
    if not storm:
        if target:
            game.combat_system.hazard_hit(target, data["damage"], game.hero)
        return
    for b in game.entity_manager.get_active_enemies():
        if (
            math.hypot(b.x - x, b.y - y) <= 6
            and has_line_of_sight(x, y, b.x, b.y, game.game_map)
            and b.has_line_of_sight(game.game_map, p)
        ):
            if b is not target:
                sparks.append(Particle(b.x, b.y, timer=24, ptype="storm"))
            game.combat_system.hazard_hit(b, data["damage"] * 2, game.hero)
    sparks.append(Particle(x, y, timer=24, ptype="storm"))


def draw(game: Game, muzzle: tuple[int, int]) -> None:
    screen = game.screen
    for spark in game.particle_system.particles:
        if spark.ptype not in ("bolt", "storm"):
            continue
        hit = firelight.project(game.raycaster, game.player, spark.x, spark.y, 0.55)
        if hit is None:
            continue
        x, y, _ = hit
        sky = spark.ptype == "storm"
        start = (
            (x + round(math.sin(spark.x + spark.timer // 4) * 95), -5)
            if sky
            else muzzle
        )
        points = [start]
        for i in range(1, 18):
            u = i / 18
            phase = i * 47.7 + spark.timer // 2 * 35 + spark.y
            jitter = math.sin(math.pi * u) * 33
            a = round(start[0] * (1 - u) + x * u + jitter * math.sin(phase))
            b = round(start[1] * (1 - u) + y * u + jitter * math.cos(phase))
            points.append((a, b))
            if i % 4 == 0:
                pg.draw.lines(
                    screen,
                    "#a4dbff",
                    False,
                    [(a, b), (a - 25, b + 16), (a - 14, b + 19), (a - 48, b + 47)],
                    2,
                )
        points.append((x, y))
        for color, width in (("#334ab8", 8), ("#5bcfff", 4), ("#f3ffff", 2)):
            pg.draw.lines(screen, color, False, points, width)
        firelight.flare(screen, x, y, 10, (85, 183, 255))
