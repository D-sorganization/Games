"""Short range lock. Prefer the sightline and retain the target until aim breaks."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from .edition import uses_models
from .scouts import project
from .terrain import has_line_of_sight

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game


def acquire(game: Game) -> Bot | None:
    if getattr(game, "aim_assist", False) is not True:
        return None
    p = game.player
    best = None
    score = math.inf
    for enemy in game.entity_manager.get_active_enemies():
        dx, dy = enemy.x - p.x, enemy.y - p.y
        distance = math.hypot(dx, dy)
        if not 0.05 < distance <= 12:
            continue
        error = abs(math.remainder(math.atan2(dy, dx) - p.angle, math.tau))
        retained = enemy is getattr(game, "lock_target", None)
        cone = (0.16 + min(0.19, 0.3 / distance)) * (1.25 if retained else 1)
        if error > cone / (2 if p.zoomed else 1):
            continue
        cost = error + distance * 0.009 - (0.055 if retained else 0)
        if cost < score and has_line_of_sight(
            enemy.x,
            enemy.y,
            p.x,
            p.y,
            game.game_map,
            getattr(p, "upper", False) is True,
        ):
            score, best = cost, enemy
    return best


def align(game: Game) -> None:
    enemy = acquire(game)
    if enemy is None:
        return
    p = game.player
    p.angle = math.atan2(enemy.y - p.y, enemy.x - p.x) % math.tau
    p.pitch = 0
    if getattr(p, "upper", False) is True:
        from .foundry import TOP

        land = game.game_map.terrain
        drop = TOP - land.floor(enemy.x, enemy.y)
        p.pitch = -min(
            315.0, 720 * drop / max(0.1, math.hypot(enemy.x - p.x, enemy.y - p.y))
        )


def reticle(game: Game, scene: Game) -> None:
    if game.paused:
        return
    if game.player.impact_ticks:
        x, y = game.screen.get_rect().center
        r = 8 + game.player.impact_ticks
        for i in (-1, 1):
            for j in (-1, 1):
                pg.draw.line(
                    game.screen,
                    "#ffbc62",
                    (x + i * r, y + j * r),
                    (x + i * (r + 7), y + j * (r + 7)),
                    3,
                )
    target = acquire(game)
    if not target or game.paused:
        return
    radius = (
        0.43 * float(target.type_data.get("scale", 1))
        if uses_models(scene.raycaster)
        else 0.0
    )
    pos = project(scene, target.x, target.y, radius)
    if not pos:
        return
    x, y, unit = pos
    y -= round(unit * 0.48)
    r = int(min(66, max(22, unit * 0.22)))
    for i in (-1, 1):
        for j in (-1, 1):
            pg.draw.lines(
                game.screen,
                "#8effa2",
                False,
                [
                    (x + i * (r - 10), y + j * r),
                    (x + i * r, y + j * r),
                    (x + i * r, y + j * (r - 10)),
                ],
                3,
            )
