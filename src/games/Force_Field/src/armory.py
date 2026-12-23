"""Matching weapon receivers, sleeves and shoulder mounts for the whole crew."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import motion
from .breach import art
from .crew import NAMES

if TYPE_CHECKING:
    from .game import Game

MOUNTS = {
    weapon: i
    for i, weapon in enumerate(
        (
            "laser",
            "freezer",
            "pulse",
            "bfg",
            "rocket",
            "flamethrower",
            "shotgun",
            "plasma",
            "rifle",
            "pistol",
            "minigun",
            "slimer",
            "c4",
            "blower",
            "polesaw",
            "boozer",
            "hive",
        )
    )
}


@lru_cache(maxsize=64)
def receiver(name: str, width: int) -> pg.Surface:
    if name not in MOUNTS or width < 1:
        raise ValueError("Unknown weapon or invalid scale")
    index = MOUNTS[name]
    source = art("rails" if index < 9 else "gear")
    col = index % 3
    row = index % 9 // 3
    ys = (0, 341, 682, 1024) if index < 9 else (0, 338, 659, 1024)
    region = source.subsurface(col * 512, ys[row], 512, ys[row + 1] - ys[row])
    result = pg.transform.smoothscale(
        region, (width, round(width * region.get_height() / 512))
    )
    return result


@lru_cache(maxsize=8)
def sleeve(hero: str) -> pg.Surface:
    index = NAMES.index(hero)
    region = art("sleeves").subsurface(index % 3 * 418 + 3, index // 3 * 627, 412, 622)
    return pg.transform.smoothscale(region, (246, 363))


def carry(game: Game, x: int, y: int) -> None:
    name = game.player.current_weapon
    width = {"c4": 385, "boozer": 470, "pistol": 452, "polesaw": 635}.get(name, 555)
    if name in ("boozer", "c4", "pistol"):
        x += 50
    y += max(0, (555 - width) // 3)
    force = motion.kick(game.player)
    x += int(force * 0.65)
    y -= int(force * 0.46)
    arm = sleeve(game.hero)
    game.screen.blit(arm, (x + round(width * 0.38) - 193, y + round(width * 0.21)))
    image = receiver(name, width)
    if force:
        image = pg.transform.rotozoom(image, -force * 0.32, 1 + force * 0.0015)
    game.screen.blit(image, image.get_rect(center=(x + width // 2, y + width // 3)))
    motion.discharge(
        game, x + (132 if name == "pistol" else 36), y + 46 - int(force * 1.5), 1
    )


def shoulder(game: Game, x: int, y: int, height: int) -> None:
    small = game.hero in ("Jasper", "Jens", "William")
    width = round(height * (0.48 if small else 0.38))
    weapon = receiver(game.player.current_weapon, width)
    weapon = pg.transform.flip(weapon, True, False)
    force = motion.kick(game.player)
    if force:
        weapon = pg.transform.rotozoom(weapon, force * 0.34, 1)
    side, lift = {
        "William": (0.105, 0.675),
        "Jasper": (0.085, 0.78),
        "Jens": (0.09, 0.745),
    }.get(game.hero, (0.02, 0.92))
    origin = x + round(height * side - force * 0.4), y - round(
        height * lift + force * 0.48
    )
    game.screen.blit(weapon, origin)
    motion.discharge(
        game, origin[0] + round(width * 0.94), origin[1] + round(width * 0.06), 0.57
    )
