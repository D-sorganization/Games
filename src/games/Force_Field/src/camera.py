"""Wall-aware shoulder camera. Simulation, firing and radar stay at the player."""

from __future__ import annotations

import math
from copy import copy
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import crew
from .breach import HEIGHT, WIDTH, art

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
    if reach < 0.64:
        return game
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


@lru_cache(maxsize=8)
def pose(frame: int, crouched: bool) -> pg.Surface:
    if not 0 <= frame < 4:
        raise ValueError("Invalid stride frame")
    sheet = art("runner")
    width = sheet.get_width() // 4
    region = sheet.subsurface(width * frame, 0, width, sheet.get_height())
    return pg.transform.smoothscale(region, (170, 328 if crouched else 450))


def draw(game: Game) -> None:
    p = game.player
    step = (1, 2, 3, 0)[int(p.bob_phase * 2 / math.pi) % 4] if p.is_moving else 0
    if p.elevation:
        step = 1
    if game.hero == "Claire":
        runner = pose(step, p.crouched)
        sway = round(math.sin(p.bob_phase) * 5)
    else:
        runner, sway = crew.actor(game)
    kick = 5 if p.shooting else 0
    x = WIDTH // 2 - 165 + sway
    y = HEIGHT + (52 if game.hero == "Claire" else 8) - round(p.elevation * 147) + kick
    if p.shield_active:
        pg.draw.ellipse(
            game.screen,
            "#5af7ff",
            (x - 155, y - runner.get_height() - 28, 310, runner.get_height() + 60),
            4,
        )
    from .armory import shoulder

    shoulder(game, x, y, runner.get_height())
    game.screen.blit(runner, runner.get_rect(midbottom=(x, y)))
    if kick:
        muzzle = (
            x + int(0.39 * runner.get_height()),
            y - int(0.89 * runner.get_height()),
        )
        pg.draw.circle(game.screen, "#ff9225", muzzle, 15)
        pg.draw.circle(game.screen, "#ffffbf", muzzle, 8)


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
