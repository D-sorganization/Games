"""Matching weapon receivers, sleeves and shoulder mounts for the whole crew."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from . import motion, rig
from .constants import WEAPONS
from .crew import NAMES
from .midway import MIDWAY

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
            "snot",
            "diaper",
            "lightning",
            "bands",
            "magnet",
            "prism",
            *MIDWAY,
        )
    )
}


@lru_cache(maxsize=64)
def receiver(name: str, width: int) -> pg.Surface:
    if name not in MOUNTS or width < 1:
        raise ValueError("Unknown weapon or invalid scale")
    if name in MIDWAY:
        row, col = divmod(MIDWAY.index(name), 3)
        atlas = rig.load("midway")
        # The lip of the plunger and the top of the mirror ball cross the
        # nominal grid. Sample gutters between silhouettes to avoid bleed.
        xs = (0, 512, 1006, 1536)
        rows = (0, 506, 1024)
        cell = atlas.subsurface(
            xs[col], rows[row], xs[col + 1] - xs[col], rows[row + 1] - rows[row]
        )
        return pg.transform.smoothscale(cell, (width, round(width * 2 / 3)))
    if name == "boozer":
        return pg.transform.smoothscale(
            rig.cutout(rig.load(name)), (width, round(width * 2 / 3))
        )
    if name in ("magnet", "prism"):
        from .breach import artifact

        return pg.transform.smoothscale(artifact(name), (width, round(width * 2 / 3)))
    index = MOUNTS[name]
    if name in ("snot", "diaper", "lightning", "bands"):
        source = "nursery" if name in ("snot", "diaper") else "storm"
        sheet = rig.load(source)
        w, h = sheet.get_width(), sheet.get_height() // 2
        item = rig.region(
            source, pg.Rect(0, h * int(name in ("diaper", "bands")), w, h)
        )
        return pg.transform.smoothscale(item, (width, round(width * 2 / 3)))
    source = "rails" if index < 9 else "gear"
    col = index % 3
    row = index % 9 // 3
    ys = (0, 341, 682, 1024) if index < 9 else (0, 338, 659, 1024)
    region = rig.region(source, pg.Rect(col * 512, ys[row], 512, ys[row + 1] - ys[row]))
    if name == "c4":
        # The old companion cell extends into the gap below the detonator.
        # Keep the original grid and mounting coordinates, excluding that island.
        body = pg.mask.from_surface(region, 1).connected_component()
        region = body.to_surface(setsurface=region, unsetcolor=(0, 0, 0, 0))
    result = pg.transform.smoothscale(
        region, (width, round(width * region.get_height() / region.get_width()))
    )
    return result


@lru_cache(maxsize=len(NAMES))
def sleeve(hero: str) -> pg.Surface:
    if hero == "Jasper":
        return pg.transform.smoothscale(rig.load("jasper_arm"), (246, 363))
    family = ("Claire", "Opa", "Oma", "Ezri")
    source, index = (
        ("family_sleeves", family.index(hero))
        if hero in family
        else (
            "sleeves",
            ("Dayna", "Jasper", "Jens", "Dieter", "William", "Zac").index(hero),
        )
    )
    atlas = rig.load(source)
    w, h = atlas.get_width() // 3, atlas.get_height() // 2
    region = rig.region(
        source, pg.Rect(index % 3 * w + 3, index // 3 * h, w - 6, h - 5)
    )
    return pg.transform.smoothscale(region, (246, 363))


def width_for(name: str) -> int:
    """Width of a first-person receiver at rest."""
    return {"c4": 370, "boozer": 408, "pistol": 398, "polesaw": 476}.get(name, 445)


def carry(game: Game, x: int, y: int) -> None:
    name = game.player.current_weapon
    width = width_for(name)
    if name == "boozer":
        # Keep both ears and the muzzle clear of the ammunition panel.
        x -= 123
        y -= 19
    else:
        # Keep the buttstock inside the ammo panel's left edge at full kick.
        x += 300 - width
    y += max(0, (555 - width) // 3)
    force = motion.kick(game.player) * (0.25 if motion.reduced(game) else 1)
    x += int(force * 0.65)
    y -= int(force * 0.46)
    image = receiver(name, width)
    # Mount coordinates describe the mirrored shoulder image. In the
    # first-person atlas the muzzle is on the opposite side of the centre.
    _, _, mx, my = rig.TOOLS.get(name, rig.DEFAULT)
    tip = pg.Vector2((0.5 - mx) * width, (my - 0.5) * image.get_height())
    if force:
        angle, scale = -force * 0.32, 1 + force * 0.0015
        image = pg.transform.rotozoom(image, angle, scale)
        tip = tip.rotate(-angle) * scale
    box = image.get_rect(center=(x + width // 2, y + width // 3))
    # Image rotation expands the bounding box, especially for heavy launchers.
    dx, dy = min(0, 980 - box.right), max(0, 388 - box.top)
    box.move_ip(dx, dy)
    arm = sleeve(game.hero)
    game.screen.blit(
        arm, (x + dx + round(width * 0.38) - 193, y + dy + round(width * 0.21))
    )
    game.screen.blit(image, box)
    tip += box.center
    motion.discharge(game, round(tip.x), round(tip.y), 0.86)


@lru_cache(maxsize=128)
def support(
    hero: str, frame: int, size: int, gun: str = "rifle"
) -> tuple[pg.Surface, tuple[int, int]]:
    """Scale the same braced weapon pose for an ally, retaining the muzzle pixel."""
    body = rig.braced(hero, frame)
    mount = rig.mount(hero, "stride", gun, frame)
    weapon = pg.transform.flip(receiver(gun, mount.bounds.width), True, False)
    h = body.get_height()
    radius = max(mount.bounds.right, body.get_width() // 2 + 1)
    top = min(-h, mount.bounds.top)
    sprite = pg.Surface((radius * 2, -top), pg.SRCALPHA)
    sprite.blit(weapon, mount.bounds.move(radius, -top))
    sprite.blit(body, body.get_rect(midbottom=(radius, -top)))
    scale = size / h
    tip = (
        round((mount.muzzle[0] + radius) * scale),
        round((mount.muzzle[1] - top) * scale),
    )
    return (
        pg.transform.smoothscale(
            sprite, (round(2 * radius * scale), round(-top * scale))
        ),
        tip,
    )


def shoulder(game: Game, x: int, y: int, a: rig.Mount) -> None:
    player = game.player
    weapon = pg.transform.flip(
        receiver(player.current_weapon, a.bounds.width), True, False
    )
    state = player.weapon_state[player.current_weapon]
    steady = motion.reduced(game)
    angle = player.pitch * 0.028 + motion.kick(player) * (0.095 if steady else 0.38)
    if not steady:
        angle += 2 * math.sin(player.bob_phase * 2)
    if state["reloading"]:
        length = WEAPONS[player.current_weapon].get("reload_time", 60)
        angle -= (7 if steady else 28) * math.sin(
            math.pi * state["reload_timer"] / length
        )
    # Rotate image and muzzle around the same knuckle, behind the arms.
    origin = pg.Vector2(x, y) + a.grip
    center = origin + (
        pg.Vector2(weapon.get_rect(topleft=a.bounds.topleft).center) - a.grip
    ).rotate(-angle)
    muzzle = origin + (pg.Vector2(a.muzzle) - a.grip).rotate(-angle)
    image = pg.transform.rotozoom(weapon, angle, 1) if angle else weapon
    game.screen.blit(image, image.get_rect(center=center))
    motion.discharge(game, round(muzzle.x), round(muzzle.y), 0.57)
