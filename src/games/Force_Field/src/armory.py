"""Matching weapon receivers, sleeves and shoulder mounts for the whole crew."""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import motion, rig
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
    if name == "boozer":
        return pg.transform.smoothscale(
            rig.cutout(rig.load(name)), (width, round(width * 2 / 3))
        )
    index = MOUNTS[name]
    source = "rails" if index < 9 else "gear"
    col = index % 3
    row = index % 9 // 3
    ys = (0, 341, 682, 1024) if index < 9 else (0, 338, 659, 1024)
    region = rig.region(source, pg.Rect(col * 512, ys[row], 512, ys[row + 1] - ys[row]))
    result = pg.transform.smoothscale(
        region, (width, round(width * region.get_height() / region.get_width()))
    )
    return result


@lru_cache(maxsize=8)
def sleeve(hero: str) -> pg.Surface:
    index = NAMES.index(hero)
    region = rig.region(
        "sleeves", pg.Rect(index % 3 * 418 + 3, index // 3 * 627, 412, 622)
    )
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


def shoulder(game: Game, x: int, y: int) -> None:
    player = game.player
    a = rig.mount(game.hero, rig.select(player), player.current_weapon)
    weapon = pg.transform.flip(
        receiver(player.current_weapon, a.bounds.width), True, False
    )
    force = motion.kick(player)
    offset = x - round(force * 0.4), y - round(force * 0.48)
    game.screen.blit(weapon, a.bounds.move(offset))
    motion.discharge(game, a.muzzle[0] + offset[0], a.muzzle[1] + offset[1], 0.57)
