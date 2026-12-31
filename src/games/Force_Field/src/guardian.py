"""Grounded arrival cues and a shared, readable guardian status bar."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame as pg

from .design import AMBER, ICE, INK, MILK, glass, strip, text
from .firelight import flare
from .motion import reduced
from .visibility import place

if TYPE_CHECKING:
    from .game import Game

WARNING = 45
RELOCATE = 150
BAR = pg.Rect(417, 18, 446, 62)


def available(game: Game, x: float, y: float) -> bool:
    """Reserve landing space for the runner and living allies."""
    p = game.player
    if game.game_map.is_wall(x, y) or math.hypot(x - p.x, y - p.y) < 1.75:
        return False
    return all(
        not m.body.alive or math.hypot(x - m.x, y - m.y) > 0.92
        for m in game.sector.squad.members.values()
    )


def beacon(scene: Game) -> None:
    """Project the landing pad through the current camera's depth buffer."""
    from .sector import COLORS

    sector = scene.sector
    g = sector.guard
    if not sector.landing or not g or g.dead:
        return
    mark = place(scene, *sector.landing)
    if not mark:
        return
    x, y, unit, depth = mark
    r = max(8, min(155, round(unit * 0.73)))
    screen = scene.screen
    color = COLORS[g.variant]
    steady = reduced(scene)
    t = 0.0 if steady else sector.clock * 0.042
    remaining = max(0.0, (RELOCATE - sector.lost) / WARNING)
    box = pg.Rect(x - r - 16, y - r * 2 - 26, 2 * r + 32, r * 3 + 40)
    with scene.raycaster.cover.overlay(screen, depth, box):
        for ratio, ink in ((1.0, INK), (0.97, color), (0.46 + 0.45 * remaining, color)):
            width = max(4, round(2 * r * ratio))
            ring = pg.Rect(0, 0, width, max(3, width // 4))
            ring.center = x, y
            pg.draw.ellipse(screen, ink, ring, 2 if ratio < 1 else 4)
        for i in range(6):
            theta = i * math.tau / 6 + t
            bx = x + round(math.cos(theta) * r * 0.9)
            by = y + round(math.sin(theta) * r * 0.225)
            h = round(r * (0.5 + 0.64 * (1 - remaining)))
            pg.draw.line(screen, color, (bx, by), (bx, by - h), 1)
            flare(screen, bx, by - h, max(1, r // 28), color)
        cy = y - round(1.58 * r)
        size = max(5, r // 5)
        shape = [(x, cy - size), (x + size, cy), (x, cy + size), (x - size, cy)]
        pg.draw.polygon(screen, INK, shape)
        pg.draw.lines(screen, color, True, shape, 2)
        pg.draw.circle(screen, MILK, (x, cy), max(1, size // 4))


def status(game: Game) -> None:
    """Keep attack prompts fixed and show a countdown for an impending arrival."""
    from .sector import COLORS, GUARDS

    s = game.sector
    g = s.guard
    if not g or g.dead:
        return
    screen = game.screen
    color = pg.Color(*COLORS[g.variant])
    tint = f"#{color.r:02x}{color.g:02x}{color.b:02x}"
    glass(screen, BAR, tint)
    text(screen, GUARDS[g.variant], 434, 41, 24, MILK, bold=True, width=177)
    if g.gel or g.suds or g.frozen:
        cue, ink = "TRAPPED", ICE
    elif s.landing:
        cue, ink = (
            f"RELOCATING    {math.ceil((RELOCATE - s.lost) / 6) / 10:.1f}s",
            AMBER,
        )
    elif not s.lost and s.timer <= 42:
        action = "JUMP" if s.volley % 2 == 0 else "DUCK"
        cue, ink = f"{action}    {math.ceil(s.timer / 6) / 10:.1f}s", AMBER
    else:
        cue, ink = f"{max(0, g.health):,} HP", tint
    text(screen, cue, 843, 41, 20, ink, bold=True, align="right", width=196)
    strip(screen, pg.Rect(434, 60, 409, 7), g.health / max(1, g.max_health), tint, 8)
