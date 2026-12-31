"""Sector names and a north-up fog-of-war instrument."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from .design import AMBER, ICE, INK, SKY, text
from .terrain import unsafe

if TYPE_CHECKING:
    from .game import Game
    from .player import Player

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


CENTER = (1183, 99)
STEP = 8
RADIUS = 61


def radar(
    player: Player, x: float, y: float, *, pin: bool = False
) -> tuple[int, int] | None:
    """Keep the player centred and clamp off-screen mission objectives to the rim."""
    u, v = (x - player.x) * STEP, (y - player.y) * STEP
    distance = math.hypot(u, v)
    if distance > RADIUS:
        if not pin:
            return None
        u, v = u * RADIUS / distance, v * RADIUS / distance
    return CENTER[0] + round(u), CENTER[1] + round(v)


def draw(game: Game) -> None:
    """Draw explored lanes at a fixed local scale in every arena size."""
    screen, p = game.screen, game.player
    cx, cy = CENTER
    pg.draw.circle(screen, INK, CENTER, 75)
    pg.draw.circle(screen, "#46718b", CENTER, 74, 1)
    for i in range(36):
        angle = i * math.tau / 36
        x, y = math.cos(angle), math.sin(angle)
        major = i % 9 == 0
        r = 64 if major else 69
        pg.draw.line(
            screen,
            SKY if major else "#37576d",
            (cx + 72 * x, cy + 72 * y),
            (cx + r * x, cy + r * y),
            2 if major else 1,
        )
    for x in range(int(p.x) - 8, int(p.x) + 9):
        for y in range(int(p.y) - 8, int(p.y) + 9):
            if (x, y) not in game.visited_cells:
                continue
            pos = radar(p, x + 0.5, y + 0.5)
            if not pos:
                continue
            wall = game.game_map.is_wall(x, y)
            if wall:
                color = "#55768d"
            else:
                color = "#a95f3b" if unsafe(game.game_map, x, y) else "#103b4a"
            pg.draw.rect(screen, color, (pos[0] - 4, pos[1] - 4, 8, 8))
    for radius in (28, 56):
        pg.draw.circle(screen, "#245768", CENTER, radius, 1)
    if game.portal:
        from .exits import path

        route = []
        for point in path(game):
            marker = radar(p, *point)
            if not marker:
                break
            route.append(marker)
        if len(route) > 1:
            pg.draw.lines(screen, INK, False, route, 4)
            pg.draw.lines(screen, ICE, False, route, 2)
            for node in route[1::2]:
                pg.draw.circle(screen, ICE, node, 2)
    for foe in game.entity_manager.get_active_enemies():
        pos = radar(p, foe.x, foe.y)
        if pos and (int(foe.x), int(foe.y)) in game.visited_cells:
            pg.draw.circle(screen, INK, pos, 4)
            pg.draw.circle(screen, "#ff6a52", pos, 3)
    for mate in game.sector.squad.members.values():
        pos = radar(p, mate.x, mate.y)
        if pos:
            pg.draw.circle(screen, ICE if mate.body.alive else AMBER, pos, 2)
    for target, ink in (
        (getattr(game.sector, "landing", None), "#ff5b70"),
        (game.sector.anchor, AMBER),
        ((game.portal["x"], game.portal["y"]) if game.portal else None, ICE),
    ):
        if target:
            pos = radar(p, *target, pin=True)
            if pos:
                pg.draw.circle(screen, ink, pos, 5, 2)
                pg.draw.circle(screen, ink, pos, 8, 1)
    for side in (-1, 1):
        angle = p.angle + side * 0.52
        pg.draw.aaline(
            screen, SKY, CENTER, (cx + 26 * math.cos(angle), cy + 26 * math.sin(angle))
        )
    arrow = [
        (cx + r * math.cos(d + p.angle), cy + r * math.sin(d + p.angle))
        for r, d in ((9, 0), (7, 2.42), (3, math.pi), (7, -2.42))
    ]
    pg.draw.polygon(screen, "white", arrow)
    pg.draw.lines(screen, INK, True, arrow, 1)
    pg.draw.circle(screen, INK, (cx, cy - 70), 9)
    text(screen, "N", cx, cy - 70, 14, ICE, bold=True, align="center")
