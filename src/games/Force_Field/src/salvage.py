"""World-space loot beacons and a rotating, two-layer transit gate."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import firelight
from .breach import art
from .breach_ui import DARK, font
from .constants import WEAPONS
from .visibility import place

if TYPE_CHECKING:
    from .game import Game

SUPPLIES = {
    "health_pack": ("MED +50", (255, 75, 98)),
    "ammo_box": ("AMMO", (255, 207, 70)),
    "bomb_item": ("BOMB", (255, 128, 40)),
}
CYAN = (66, 230, 255)


def item(name: str) -> tuple[str, tuple[int, int, int]]:
    if name in SUPPLIES:
        return SUPPLIES[name]
    weapon = name.removeprefix("pickup_")
    if weapon not in WEAPONS:
        raise ValueError("Unknown supply")
    return WEAPONS[weapon]["name"].upper(), CYAN


@lru_cache(maxsize=6)
def part(index: int) -> pg.Surface:
    cells = (
        (6, 0, 615, 599),
        (631, 0, 618, 575),
        (6, 606, 618, 636),
        (635, 576, 614, 668),
    )
    return art("salvage_kit").subsurface(cells[index])


@lru_cache(maxsize=96)
def pickup(name: str, size: int) -> pg.Surface:
    if name in SUPPLIES:
        source = part(1 + list(SUPPLIES).index(name))
    else:
        source = firelight.equipment(name.removeprefix("pickup_"))
    return pg.transform.smoothscale(
        source, (size, round(size * source.get_height() / source.get_width()))
    )


def drops(scene: Game) -> None:
    screen = scene.screen
    tick = pg.time.get_ticks() / 460
    for bot in scene.bots:
        if not bot.alive or bot.type_data.get("visual_style") != "item":
            continue
        spot = place(scene, bot.x, bot.y)
        if not spot:
            continue
        x, y, unit, depth = spot
        name = bot.enemy_type
        text, color = item(name)
        size = 4 * int(max(4, min(58, unit * (0.11 if name in SUPPLIES else 0.15))))
        box = spot.bounds(size + 68, size // 2)
        if not scene.raycaster.cover.visible(box, depth):
            continue
        with scene.raycaster.cover.overlay(screen, depth, box):
            sprite = pickup(name, size)
            pulse = math.sin(tick + bot.x)
            ring = pg.Rect(0, 0, size * 1.3, size * 0.26)
            ring.center = (x, y)
            pg.draw.ellipse(screen, DARK, ring)
            pg.draw.ellipse(screen, color, ring, 2)
            y -= round(size * (0.12 + 0.05 * pulse))
            screen.blit(sprite, sprite.get_rect(midbottom=(x, y)))
            if unit > 95:
                tag = font(19).render(text, True, color, DARK)
                spot.label(scene, tag, y - sprite.get_height() - 4, size)


@lru_cache(maxsize=1)
def vortex() -> pg.Surface:
    core = part(0).subsurface(119, 111, 377, 377).copy()
    mask = pg.Surface(core.get_size(), pg.SRCALPHA)
    pg.draw.circle(mask, "white", (188, 188), 183)
    core.blit(mask, (0, 0), special_flags=pg.BLEND_RGBA_MULT)
    return core


def diameter(unit: float) -> int:
    return max(26, min(600, round(unit * 1.05)))


def gate(scene: Game, x: float, y: float, anchor: bool = False) -> None:
    spot = place(
        scene, x, y, upper=anchor and getattr(scene.sector, "high_anchor", False)
    )
    if not spot:
        return
    cx, ground, unit, depth = spot
    size = diameter(unit)
    cy = round(ground - unit * 0.55)
    clock = pg.time.get_ticks() / 1000
    screen = scene.screen
    box = spot.bounds(round(size * 0.75) + 45, ground - cy)
    with scene.raycaster.cover.overlay(screen, depth, box):
        color = (255, 162, 56) if anchor else CYAN
        ring = pg.Rect(0, 0, size, size // 6)
        ring.center = (cx, ground)
        pg.draw.ellipse(screen, color, ring, 2)
        for source, angle, factor in (
            (part(0), -clock * 9, 1),
            (vortex(), clock * 54, 0.61),
        ):
            layer = pg.transform.rotozoom(
                source, angle, size * factor / source.get_width()
            )
            if anchor:
                layer.fill((255, 160, 130), special_flags=pg.BLEND_RGB_MULT)
            screen.blit(layer, layer.get_rect(center=(cx, cy)))
        for i in range(12):
            angle = i * math.tau / 12 + clock * 0.65
            r = size * (0.42 + 0.07 * math.sin(i + clock * 4))
            firelight.flare(
                screen,
                round(cx + r * math.cos(angle)),
                round(cy + r * math.sin(angle)),
                max(2, size // 70),
                color,
            )
        tag = font(23).render("RETURN" if anchor else "EXIT", True, color, DARK)
        spot.label(scene, tag, max(50, cy - size // 2 - 4), size)
