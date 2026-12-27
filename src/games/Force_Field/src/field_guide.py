"""Pause-side equipment help and a full-arena chart of explored ground."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg
from .chart import ZONES
from .design import AMBER, FAINT, ICE, INK, MILK, SKY, TRACK, glass, keycap, text
from .terrain import unsafe

if TYPE_CHECKING:
    from .game import Game

GUIDE = pg.Rect(864, 62, 388, 592)
PLAN = pg.Rect(28, 62, 388, 592)
CONTROLS = (
    ("next_weapon", "Tap to cycle / hold for wheel"),
    ("reload", "Reload / revive a teammate"),
    ("shield", "Force field"),
    ("dash", "Dash through a crowd"),
    ("warp", "Rift / return within 6 s"),
    ("melee", "Melee strike"),
    ("map", "Toggle radar"),
    ("camera", "Switch view"),
)


def _map(game: Game) -> None:
    """Show the full scale of the arena without exposing undiscovered hostiles."""
    screen = game.screen
    p = game.player
    x, y = PLAN.x + 23, PLAN.y + 25
    glass(screen, PLAN)
    text(screen, f"SECTOR   {game.level:02}     /     MAP", x, y, 16, ICE, bold=True)
    text(screen, ZONES[(game.level - 1) % len(ZONES)], x, y + 37, 33, MILK, bold=True)
    arena = game.game_map
    area = pg.Rect(x, y + 77, 340, 340)
    pg.draw.rect(screen, INK, area)
    step = area.width / arena.size

    def pixel(u: float, v: float) -> tuple[int, int]:
        return x + round(u * step), area.top + round(v * step)

    for k in range(11):
        pg.draw.line(
            screen,
            TRACK,
            pixel(k * 0.1 * arena.size, 0),
            pixel(k * 0.1 * arena.size, arena.size),
        )
        pg.draw.line(
            screen,
            TRACK,
            pixel(0, k * 0.1 * arena.size),
            pixel(arena.size, k * 0.1 * arena.size),
        )
    for i, j in game.visited_cells:
        a, b = pixel(i, j)
        r, d = pixel(i + 1, j + 1)
        if arena.is_wall(i, j):
            ink = "#7595aa"
        else:
            ink = "#cd7849" if unsafe(arena, i, j) else "#165261"
        pg.draw.rect(screen, ink, (a, b, r - a, d - b))
    for bot in game.bots:
        if bot.alive and (int(bot.x), int(bot.y)) in game.visited_cells:
            pg.draw.circle(
                screen, AMBER if bot.is_item else "#ff6461", pixel(bot.x, bot.y), 3
            )
    if game.sector.anchor:
        pg.draw.circle(screen, AMBER, pixel(*game.sector.anchor), 6, 2)
    if game.portal:
        pg.draw.circle(screen, ICE, pixel(game.portal["x"], game.portal["y"]), 7, 2)
    pg.draw.circle(screen, MILK, pixel(p.x, p.y), 5)
    pg.draw.circle(screen, INK, pixel(p.x, p.y), 6, 1)
    ratio = len(game.visited_cells) / arena.size**2
    text(screen, f"{ratio:.0%} CHARTED", x, y + 444, 17, SKY, bold=True)
    text(
        screen,
        f"{arena.size} x {arena.size}",
        x + 340,
        y + 444,
        17,
        FAINT,
        bold=True,
        align="right",
    )
    for i, (name, ink) in enumerate(
        (("You", MILK), ("Hostile", "#ff6461"), ("Supply", AMBER), ("Portal", ICE))
    ):
        u = x + 86 * i
        pg.draw.circle(screen, ink, (u + 4, y + 480), 4)
        text(screen, name, u + 16, y + 480, 16, MILK)
    text(
        screen,
        f"{game.lives} LIVES     /     {game.kills} KILLS",
        x,
        y + 531,
        18,
        FAINT,
        bold=True,
    )


def draw(game: Game) -> None:
    """Reserve the left panel for squad standings when playing as a team."""
    from .armory import receiver
    from .outfitter import DETAILS

    screen, p = game.screen, game.player
    if not game.squad_mode:
        _map(game)
    glass(screen, GUIDE, AMBER)
    x, y = GUIDE.x + 24, GUIDE.y + 25
    text(screen, "EQUIPPED", x, y, 16, AMBER, bold=True)
    text(
        screen,
        cfg.WEAPONS[p.current_weapon]["name"],
        x,
        y + 38,
        33,
        MILK,
        bold=True,
        width=335,
    )
    sprite = receiver(p.current_weapon, 168)
    screen.blit(sprite, sprite.get_rect(center=(GUIDE.centerx, y + 114)))
    hint = DETAILS[p.current_weapon].split(". ")
    for i, line in enumerate(hint):
        text(
            screen,
            line.rstrip(".") + ".",
            x,
            y + 182 + i * 23,
            17,
            AMBER if i else MILK,
            width=336,
        )
    pg.draw.line(screen, TRACK, (x, y + 230), (x + 340, y + 230))
    text(screen, "QUICK CONTROLS", x, y + 251, 16, ICE, bold=True)
    for i, (action, caption) in enumerate(CONTROLS):
        key = game.input_manager.get_key_name(action)
        keycap(screen, key, x, y + 287 + 34 * i, 78, ICE)
        text(screen, caption, x + 96, y + 287 + 34 * i, 17, MILK, width=245)
