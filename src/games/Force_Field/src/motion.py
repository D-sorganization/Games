"""Field refraction, mechanical kick and weapon-specific discharge effects."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import constants as cfg
from . import firelight

if TYPE_CHECKING:
    from .game import Game
    from .player import Player

IMPULSE = {
    "duck": 12,
    "pizza": 18,
    "popcorn": 15,
    "bubble": 8,
    "disco": 23,
    "plunger": 20,
    "lightning": 14,
    "bands": 6,
    "magnet": 20,
    "prism": 9,
    "pistol": 8,
    "rifle": 10,
    "shotgun": 26,
    "laser": 5,
    "minigun": 7,
    "rocket": 32,
    "plasma": 12,
    "freezer": 9,
    "bfg": 30,
    "pulse": 14,
    "flamethrower": 4,
    "blower": 16,
    "slimer": 11,
    "polesaw": 22,
    "c4": 18,
    "boozer": 6,
    "hive": 13,
    "snot": 19,
    "diaper": 28,
}


def reduced(game: Game) -> bool:
    """Use the player's comfort setting even when drawing a copied camera scene."""
    return (
        getattr(getattr(game, "input_manager", None), "reduced_motion", False) is True
    )


def recoil(weapon: str, timer: int) -> float:
    if timer <= 0:
        return 0
    length = cfg.WEAPONS[weapon]["cooldown"]
    phase = max(0, (length - timer) / max(7, min(length, 22)))
    if phase >= 1:
        return 0
    return IMPULSE[weapon] * (1 - phase) ** 2 * math.cos(4 * phase)


def kick(p: Player) -> float:
    if p.last_fired != p.current_weapon:
        return 0
    # Hold only the view-model spring at peak impulse for three impact ticks.
    if getattr(p, "impact_ticks", 0) in (9, 8, 7):
        return IMPULSE[p.current_weapon]
    return recoil(p.current_weapon, p.shoot_timer if not p.alt_shot else p.alt_shot)


def discharge(game: Game, x: int, y: int, scale: float) -> None:
    from .storm import draw as draw_bolts

    draw_bolts(game, (x, y))
    from .poles import beams

    beams(game, (x, y))
    p = game.player
    name = p.current_weapon
    amount = kick(p) / IMPULSE[name]
    for beam in game.particle_system.particles:
        if beam.ptype == "laser":
            end = (cfg.SCREEN_WIDTH // 2, cfg.SCREEN_HEIGHT // 2)
            pg.draw.line(game.screen, beam.color, (x, y), end, min(7, beam.width + 2))
            pg.draw.aaline(game.screen, "white", (x, y), end)
    if reduced(game) or amount <= 0.04 or name in ("c4", "boozer", "polesaw"):
        return
    if name == "blower":
        for i in range(3):
            r = round((i * 21 + 90 * (1 - amount)) * scale) + 6
            pg.draw.arc(game.screen, "#a1ddeb", (x - r, y - r, r * 2, r * 2), 0.7, 4, 2)
        return
    hue = {"slimer": (119, 255, 73), "hive": (255, 163, 23), "plasma": (63, 143, 255)}
    color = firelight.PAINT.get(name, hue.get(name, firelight.HOT))
    firelight.flash(
        game.screen, x, y, max(3, round((18 + IMPULSE[name]) * amount * scale)), color
    )


@lru_cache(maxsize=1)
def lattice() -> pg.Surface:
    w, h = cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT
    layer = pg.Surface((w, h), pg.SRCALPHA)
    for col in range(-1, 24):
        for row in range(-1, 13):
            x = col * 57
            y = round((row + 0.5 * (col % 2)) * 65.82)
            radius = math.hypot(x / w - 0.5, y / h - 0.5)
            alpha = min(170, round(1400 * max(0, radius - 0.28) ** 2))
            if not alpha:
                continue
            points = [
                (x + 38 * math.cos(i * math.pi / 3), y + 38 * math.sin(i * math.pi / 3))
                for i in range(6)
            ]
            pg.draw.polygon(layer, (12, 122, 207, alpha // 2), points)
            pg.draw.polygon(layer, (67, 235, 255, alpha), points, 2)
    return layer


def field(game: Game) -> None:
    p = game.player
    if not p.shield_active:
        return
    screen = game.screen
    layer = lattice()
    layer.set_alpha(
        165 if reduced(game) else round(188 + 62 * math.cos(p.shield_timer * 0.17))
    )
    screen.blit(layer, (0, 0))
    if reduced(game):
        return
    for i in range(2):
        phase = (p.shield_timer * 0.026 + i * 0.5) % 1
        y = int(phase * cfg.SCREEN_HEIGHT)
        for x in (0, cfg.SCREEN_WIDTH):
            glow = firelight.glow((35, 186, 255), 136)
            screen.blit(glow, (x - 136, y - 136), special_flags=pg.BLEND_RGB_ADD)


def bubble(game: Game, x: int, y: int, height: int) -> None:
    r = round(height * 0.59)
    cy = y - height // 2
    layer = pg.Surface((2 * r, 2 * r), pg.SRCALPHA)
    pg.draw.circle(layer, (38, 163, 255, 24), (r, r), r)
    for i in range(24):
        pg.draw.circle(
            layer, (63, 202, 255, round(215 * math.exp(-0.15 * i))), (r, r), r - i, 1
        )
    angle = game.player.shield_timer * 0.033
    for i in range(3):
        a = angle + i * math.tau / 3
        pg.draw.arc(layer, "#beffff", (4, 4, 2 * r - 8, 2 * r - 8), a, a + 0.65, 3)
    game.screen.blit(layer, (x - r, cy - r))
