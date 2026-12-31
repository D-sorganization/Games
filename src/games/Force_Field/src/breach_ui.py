"""Breach front end and visor instruments."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg
from . import firelight
from .breach import HEIGHT, WIDTH, art
from .ui_hud_views import render_pause_overlay

if TYPE_CHECKING:
    from .game import Game

ICE = "#68f8ff"
WHITE = "#e6f6ff"
AMBER = "#ffae58"
DARK = "#061120"


@lru_cache(maxsize=12)
def font(size: int) -> pg.font.Font:
    face = pg.font.Font(None, size)
    face.set_italic(size >= 90)
    return face


def label(
    screen: pg.Surface, text: str, pos: tuple[int, int], style: tuple[int, str]
) -> None:
    size, color = style
    glyph = font(size).render(text, True, color)
    screen.blit(glyph, pos)


@lru_cache(maxsize=1)
def cover() -> pg.Surface:
    return pg.transform.smoothscale(art("salvage"), (WIDTH, HEIGHT)).convert()


def backdrop(screen: pg.Surface) -> None:
    screen.blit(cover(), (0, 0))
    ticks = pg.time.get_ticks()
    for i in range(60):
        x = (i * 163 + ticks // 30) % WIDTH
        y = (i * 37 - ticks // (6 + i % 12)) % HEIGHT
        pg.draw.line(screen, AMBER if i % 3 else ICE, (x, y), (x + 1, y - i % 4))


def button(index: int) -> pg.Rect:
    return pg.Rect(63, 323 + index * 67, 455, 58)


def scenery_button() -> pg.Rect:
    return pg.Rect(63, 527, 455, 42)


def actors_button() -> pg.Rect:
    """One stable mouse target for both sprite editions."""
    return pg.Rect(63, 574, 455, 42)


def title(game: Game) -> None:
    """Show the edition picker with the campaign art behind it."""
    from .title_screen import title as draw_title

    draw_title(game)


def viewmodel(game: Game) -> None:
    player = game.player
    weapon = player.current_weapon
    state = player.weapon_state[weapon]
    reload_time = cfg.WEAPONS[weapon].get("reload_time", 60)
    dip = (
        140 * math.sin(math.pi * state["reload_timer"] / reload_time)
        if state["reloading"]
        else 0
    )

    from .motion import reduced

    x, y = WIDTH // 2, HEIGHT - 324
    if not reduced(game):
        x -= max(-10, min(10, int(player.sway_amount * 150)))
        y += int(dip + math.sin(player.bob_phase) * 8)
    else:
        y += int(dip * 0.25)
    from .armory import carry

    carry(game, x, y)
    if weapon == "boozer" and game.combat_system.gas.flash > 15:
        pg.draw.line(game.screen, "#ffc27d", (402, HEIGHT), (506, HEIGHT - 235), 6)
        firelight.flare(game.screen, 506, HEIGHT - 235, 16, firelight.HOT)


def panel(screen: pg.Surface, box: pg.Rect, accent: str) -> None:
    x, y, w, h = box.x, box.y, box.width, box.height
    shape = [
        (x, y + 9),
        (x + 9, y),
        (x + w, y),
        (x + w, y + h - 9),
        (x + w - 9, y + h),
        (x, y + h),
    ]
    pg.draw.polygon(screen, DARK, shape)
    pg.draw.lines(screen, "#34506a", True, shape, 2)
    pg.draw.lines(
        screen, accent, False, [(x, y + 19), shape[0], shape[1], (x + 42, y)], 3
    )


def visor(game: Game) -> None:
    from . import instruments, readouts

    instruments.draw(game)
    readouts.draw(game)
    if game.paused:
        render_pause_overlay(game.ui_renderer, game)
