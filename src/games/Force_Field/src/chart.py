"""Sector names and a north-up fog-of-war instrument."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from .breach_ui import AMBER, DARK, ICE, font

if TYPE_CHECKING:
    from .game import Game

ZONES = (
    "Skybreak",
    "Caldera",
    "Glacier",
    "Sun Gate",
    "Neon Rain",
    "Canopy",
    "Aphelion",
    "Nightcap",
    "Maelstrom",
    "Olympus",
    "Blue Deep",
    "Clockwork",
    "Sakura",
)


def draw(game: Game) -> None:
    screen = game.screen
    center = (screen.get_width() - 96, 92)
    scale = 91 / game.game_map.size

    def point(x: float, y: float) -> tuple[int, int]:
        return round(center[0] + (x - game.game_map.size * 0.5) * scale), round(
            center[1] + (y - game.game_map.size * 0.5) * scale
        )

    pg.draw.circle(screen, DARK, center, 72)
    for r in (23, 46, 69):
        pg.draw.circle(screen, "#1b4358", center, r, 1)
    pg.draw.arc(screen, ICE, (center[0] - 70, 22, 140, 140), 0.2, 2.9, 2)
    from .terrain import unsafe

    for i, j in game.visited_cells:
        if unsafe(game.game_map, i, j):
            pg.draw.circle(
                screen, "#ffab42", point(i + 0.5, j + 0.5), max(1, round(0.58 * scale))
            )
        if game.game_map.is_wall(i, j):
            pg.draw.circle(
                screen, "#618195", point(i + 0.5, j + 0.5), max(1, round(0.58 * scale))
            )
    for foe in game.entity_manager.get_active_enemies():
        if (int(foe.x), int(foe.y)) in game.visited_cells:
            pg.draw.circle(screen, "#ff5744", point(foe.x, foe.y), 2)
    for mate in game.sector.squad.members.values():
        pg.draw.circle(screen, ICE, point(mate.x, mate.y), 2)
    if game.portal:
        pg.draw.circle(screen, ICE, point(game.portal["x"], game.portal["y"]), 5, 2)
    if game.sector.anchor:
        pg.draw.circle(screen, AMBER, point(*game.sector.anchor), 5, 2)
    p = game.player
    x, y = point(p.x, p.y)
    pg.draw.polygon(
        screen,
        "white",
        [
            (x + r * math.cos(a + p.angle), y + r * math.sin(a + p.angle))
            for a, r in ((0, 8), (2.4, 5), (-2.4, 5))
        ],
    )
    name = ZONES[(game.level - 1) % len(ZONES)]
    title = font(19).render(name.upper(), True, ICE, DARK)
    screen.blit(title, title.get_rect(center=(center[0], 154)))
