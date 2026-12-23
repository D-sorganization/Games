"""Wall-aware shoulder camera. Simulation, firing and radar stay at the player."""

from __future__ import annotations

import math
from copy import copy
from typing import TYPE_CHECKING

import pygame as pg

from . import crew, rig
from .breach import HEIGHT, WIDTH

if TYPE_CHECKING:
    from .game import Game


def perspective(game: Game) -> Game:
    """Sweep a padded camera down the boom and converge on the firing line."""
    p = game.player
    if getattr(game, "third_person", False) is not True or p.zoomed:
        return game
    dx, dy = math.cos(p.angle), math.sin(p.angle)
    reach = 0.0
    for step in range(1, 23):
        length = step * 0.08
        x = p.x - length * (dx + 0.22 * dy)
        y = p.y - length * (dy - 0.22 * dx)
        if any(
            game.game_map.is_wall(x + i, y + j)
            for i in (-0.14, 0.14)
            for j in (-0.14, 0.14)
        ):
            break
        reach = length
    scene = copy(game)
    eye = scene.player = copy(p)
    eye.x = p.x - reach * (dx + 0.22 * dy)
    eye.y = p.y - reach * (dy - 0.22 * dx)
    focus = 7.0
    for target in getattr(game, "bots", ()):
        a, b = target.x - p.x, target.y - p.y
        forward = a * dx + b * dy
        if target.alive and abs(a * dy - b * dx) < 0.45 and 0 < forward < focus:
            focus = forward
    eye.angle = p.angle - math.atan2(0.22 * reach, reach + focus)
    return scene


def draw(game: Game) -> None:
    from . import motion
    from .armory import shoulder

    p = game.player
    runner, sway = crew.actor(game)
    pose = rig.select(p)
    fx, fy = rig.mount(game.hero, pose, p.current_weapon).foot
    x = WIDTH // 2 - 165 + sway - fx
    y = HEIGHT - 3 - round(p.elevation * 147)
    y -= fy
    if pose == "shield":
        shoulder(game, x, y)
    game.screen.blit(runner, runner.get_rect(midbottom=(x, y)))
    if p.alive and pose != "shield":
        shoulder(game, x, y)
    if p.shield_active:
        motion.bubble(game, x, y, runner.get_height())


def button(game: Game, bounds: pg.Rect) -> None:
    from .breach_ui import ICE, WHITE, font

    hot = bounds.collidepoint(pg.mouse.get_pos())
    pg.draw.rect(game.screen, "#1c4456" if hot else "#102437", bounds, border_radius=6)
    view = "Third person" if game.third_person else "First person"
    key = game.input_manager.get_key_name("camera")
    caption = font(25).render(
        f"{key}     View    /    {view}", True, WHITE if hot else ICE
    )
    game.screen.blit(caption, caption.get_rect(center=bounds.center))


PAUSE_VIEW = pg.Rect(WIDTH // 2 - 180, 455, 360, 49)
SETUP_VIEW = pg.Rect(WIDTH // 2 - 458, 453, 328, 44)
