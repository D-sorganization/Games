"""Wall-aware shoulder camera. Simulation, firing and radar stay at the player."""

from __future__ import annotations

import math
from copy import copy
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import crew, rig
from .breach import HEIGHT, WIDTH
from .solids import camera_blocked
from .terrain import Terrain

if TYPE_CHECKING:
    from .game import Game


def perspective(game: Game) -> Game:
    """Sweep a padded camera down the boom and converge on the firing line."""
    p = game.player
    if getattr(game, "third_person", False) is not True or p.zoomed:
        return game
    dx, dy = math.cos(p.angle), math.sin(p.angle)
    land = getattr(game.game_map, "terrain", None)
    height = land.eye(p) if isinstance(land, Terrain) else 0.5
    reach = 0.0
    previous = (p.x, p.y, height)
    for step in range(1, 23):
        length = step * 0.08
        x = p.x - length * (dx + 0.22 * dy)
        y = p.y - length * (dy - 0.22 * dx)
        sample = (x, y, height)
        if camera_blocked(game.game_map, sample, previous):
            break
        previous = sample
        reach = length
    scene = copy(game)
    eye = scene.player = copy(p)
    eye.camera_origin = (p.x, p.y)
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


# The widest recoil pose, its shoulder mount and a long tool all fit in
# the channel between the status bars and the sight at this magnification.
SHOULDER = 0.68


@lru_cache(maxsize=100)
def _frame(runner: pg.Surface) -> pg.Surface:
    """Scale each stride once, leaving world sprites and portraits intact."""
    return pg.transform.smoothscale_by(runner, SHOULDER)


def _mount(mount: rig.Mount) -> rig.Mount:
    """Keep the grip, muzzle and receiver on the same grid as the runner."""

    def scale(point: tuple[int, int]) -> tuple[int, int]:
        return round(point[0] * SHOULDER), round(point[1] * SHOULDER)

    return rig.Mount(
        scale(mount.foot),
        scale(mount.shoulder),
        scale(mount.grip),
        scale(mount.muzzle),
        pg.Rect(scale(mount.bounds.topleft), scale(mount.bounds.size)),
    )


def draw(game: Game) -> None:
    from . import illumination, motion
    from .armory import shoulder

    p = game.player
    runner, sway, mount = crew.actor(game)
    runner, mount = _frame(runner), _mount(mount)
    fx, fy = mount.foot
    x = WIDTH // 2 - 204 - fx
    if not motion.reduced(game):
        x += round(sway * SHOULDER)
    y = HEIGHT - 22 - round(p.elevation * 100)
    y -= fy
    if not p.falling:
        illumination.footprint(
            game.screen,
            x,
            HEIGHT - 24,
            round(rig.HEIGHTS[game.hero] * SHOULDER),
            p.elevation,
        )
    if p.shield_active:
        motion.bubble(game, x, y, runner.get_height())
    if p.alive:
        shoulder(game, x, y, mount)
    game.screen.blit(runner, runner.get_rect(midbottom=(x, y)))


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
SETUP_VIEW = pg.Rect(38, 449, 328, 44)
