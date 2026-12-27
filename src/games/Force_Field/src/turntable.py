"""Eight-view cutouts of the live actor rigs, with no runtime mesh dependency."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import pygame as pg

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .visibility import Projection

CELL = (320, 256)
GROUND = 218
UNITS = 160
STRIDE = 6
STEPS = 8
ROOT = Path(__file__).resolve().parents[1] / "assets" / "cast"


class Cel(NamedTuple):
    """Trim empty pixels once, retaining the true ground-plane anchor."""

    image: pg.Surface
    left: int
    top: int


def filename(key: str) -> Path:
    """A stable ASCII name for each creature and guardian."""
    return ROOT / (key.lower().replace(" ", "_") + ".png")


@lru_cache(maxsize=20)
def frames(key: str) -> tuple[Cel, ...]:
    """Keep only compact crops in memory, never references to the atlas."""
    sheet = pg.image.load(filename(key)).convert_alpha()
    w, h = CELL
    if sheet.get_size() != (w * STEPS, h * STEPS):
        raise ValueError("Incorrect actor atlas dimensions")
    cels = []
    for row in range(STEPS):
        for col in range(STEPS):
            frame = sheet.subsurface(col * w, row * h, w, h)
            rect = frame.get_bounding_rect()
            if (
                not rect
                or rect.x == 0
                or rect.y == 0
                or rect.right >= w
                or rect.bottom >= h
            ):
                raise ValueError(f"Unframed creature: {key} {col}/{row}")
            cels.append(
                Cel(frame.subsurface(rect).copy(), rect.x - w // 2, rect.y - GROUND)
            )
    return tuple(cels)


def exposure(bot: Bot, bearing: float, timer: int, tick: int) -> tuple[str, int, int]:
    """Read facing, gait and telegraphed attacks from the simulation."""
    from .sector import GUARDS

    name = GUARDS[bot.variant] if bot.variant >= 0 else bot.enemy_type
    angle = round((bot.angle - bearing - math.pi) * STEPS / math.tau) % STEPS
    moving = bot.walk_animation
    if name in ("manta", "ball", "ghost", "The Veil"):
        moving = tick * 0.083 + bot.x * 0.3
    phase = round(moving * STRIDE / math.tau) % STRIDE
    if bot.frozen or bot.gel or bot.suds:
        phase = 0
    elif bot.shoot_animation > 0.18:
        phase = STRIDE + 1
    elif bot.winding_up(timer):
        phase = STRIDE
    return name, angle, phase


def _window(cel: Cel, box: pg.Rect, visible: pg.Rect, retro: bool) -> pg.Surface:
    """Bound allocation to visible pixels, even when a giant fills the view."""
    import numpy as np

    source = cel.image
    if retro:
        source = pg.transform.smoothscale(
            source, (max(1, source.get_width() // 2), max(1, source.get_height() // 2))
        )
    if box.w * box.h < 550_000:
        scale = pg.transform.scale if retro else pg.transform.smoothscale
        full = scale(source, box.size)
        if box == visible:
            return full
        return full.subsurface(visible.move(-box.x, -box.y)).copy()
    u = (np.arange(visible.left, visible.right) - box.x) * source.get_width() // box.w
    v = (np.arange(visible.top, visible.bottom) - box.y) * source.get_height() // box.h
    sprite = pg.Surface(visible.size, pg.SRCALPHA)
    pg.surfarray.pixels2d(sprite)[:] = pg.surfarray.pixels2d(source)[u[:, None], v]
    return sprite


def _tint(sprite: pg.Surface, bot: Bot, depth: float) -> None:
    """Apply status and depth response on the scratch copy, preserving atlas alpha."""
    shade = max(104, min(255, round(270 - depth * 5)))
    if bot.frozen:
        sprite.fill((80, 151, 222), special_flags=pg.BLEND_RGB_ADD)
    elif bot.saturated or bot.gel:
        sprite.fill((35, 145, 0), special_flags=pg.BLEND_RGB_ADD)
        sprite.fill((163, 255, 79), special_flags=pg.BLEND_RGB_MULT)
    elif bot.dance:
        sprite.fill((50, 9, 85), special_flags=pg.BLEND_RGB_ADD)
    elif bot.burning or bot.pain_timer:
        sprite.fill((145, 39, 13), special_flags=pg.BLEND_RGB_ADD)
    if shade < 255:
        sprite.fill(
            (shade, shade, min(255, shade + 19)), special_flags=pg.BLEND_RGB_MULT
        )


def draw(scene: Game, bot: Bot, point: Projection) -> None:
    """Match forward depth and the foot anchor in either software projection."""
    from .edition import Edition

    cast = scene.raycaster
    depth, x, unit = point
    size = float(bot.type_data.get("scale", 1.0))
    lift = cast.above(bot.x, bot.y)
    # A contact-range giant can put the camera between its legs. Limit the
    # apparent size and projected ground anchor together without changing depth.
    unit = min(unit, 1370 / size)
    foot = cast.horizon + lift * unit
    if x + unit * size < 0 or x - unit * size > scene.screen.get_width():
        return
    if (
        foot + unit * size * 0.24 < 0
        or foot - unit * size * 1.37 > scene.screen.get_height()
    ):
        return
    bearing = math.atan2(bot.y - scene.player.y, bot.x - scene.player.x)
    timer = scene.sector.timer if bot is scene.sector.guard else bot.attack_timer
    name, angle, phase = exposure(bot, bearing, timer, scene.sector.clock)
    cel = frames(name)[phase * STEPS + angle]
    if bot.dance:
        x += round(math.sin(bot.dance * 0.349066) * size * unit * 0.065)
        foot -= abs(math.sin(bot.dance * 0.349066)) * size * unit * 0.082
        cel = frames(name)[(bot.dance // 3 % STRIDE) * STEPS + angle]
    scale = unit * size / UNITS
    box = pg.Rect(
        round(x + cel.left * scale),
        round(foot + cel.top * scale),
        max(1, round(cel.image.get_width() * scale)),
        max(1, round(cel.image.get_height() * scale)),
    )
    rect = box.clip(scene.screen.get_clip())
    if not rect or not cast.cover.visible(rect, depth):
        return
    sprite = _window(cel, box, rect, scene.edition is Edition.CLASSIC)
    _tint(sprite, bot, depth)
    cast.cover.actor(scene.screen, sprite, rect, depth)
