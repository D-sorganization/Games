"""The rear-view body, weapon and pose share one foot-relative coordinate system."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .breach import art
from .constants import WEAPONS

if TYPE_CHECKING:
    from .player import Player

HEIGHTS = {
    "Dayna": 434,
    "Jasper": 345,
    "Jens": 407,
    "Dieter": 434,
    "William": 245,
    "Claire": 276,
    "Opa": 428,
    "Oma": 398,
    "Ezri": 274,
    "Zac": 434,
}
SEPARATE_READY = {"Jens", "Dieter", "William"}
POSES = (
    "idle",
    "stride",
    "crouch",
    "dash",
    "jump",
    "fire",
    "recoil",
    "hit",
    "shield",
    "death",
)
# Per-weapon grip and muzzle relative to the mirrored receiver.
TOOLS = {
    "rifle": (0.38, 0.65, 0.98, 0.085),
    "duck": (0.38, 0.65, 0.92, 0.14),
    "pizza": (0.38, 0.65, 0.94, 0.16),
    "popcorn": (0.38, 0.65, 0.93, 0.145),
    "bubble": (0.38, 0.65, 0.89, 0.19),
    "disco": (0.38, 0.65, 0.94, 0.15),
    "plunger": (0.38, 0.65, 0.88, 0.16),
    "lightning": (0.36, 0.63, 0.96, 0.12),
    "magnet": (0.45, 0.64, 0.91, 0.13),
    "prism": (0.45, 0.64, 0.97, 0.08),
    "bands": (0.48, 0.61, 0.96, 0.12),
    "snot": (0.39, 0.64, 0.93, 0.22),
    "diaper": (0.43, 0.65, 0.93, 0.17),
    "pistol": (0.35, 0.66, 0.68, 0.21),
    "c4": (0.38, 0.7, 0.75, 0.09),
    "boozer": (0.21, 0.73, 0.92, 0.29),
    "hive": (0.32, 0.71, 0.94, 0.12),
    "polesaw": (0.23, 0.77, 0.98, 0.07),
    "blower": (0.38, 0.6, 0.96, 0.18),
}
DEFAULT = (0.38, 0.65, 0.94, 0.14)


@dataclass(frozen=True)
class Mount:
    foot: tuple[int, int]
    shoulder: tuple[int, int]
    grip: tuple[int, int]
    muzzle: tuple[int, int]
    bounds: pg.Rect


def select(p: Player) -> str:
    if not p.alive:
        return "death"
    if p.damage_flash_timer:
        return "hit"
    if p.crouched:
        return "crouch"
    if p.elevation:
        return "jump"
    if p.dash_active:
        return "dash"
    if p.is_moving:
        return "stride"  # The weapon spring still kicks while the feet run.
    timer = p.alt_shot or p.shoot_timer
    if timer and p.current_weapon == p.last_fired:
        age = WEAPONS[p.current_weapon]["cooldown"] - timer
        if age < 8:
            return "fire" if age < 3 else "recoil"
    if p.shield_active:
        return "shield"
    return "idle"


@lru_cache(maxsize=1024)
def mount(hero: str, pose: str, weapon: str, index: int = 0) -> Mount:
    if hero not in HEIGHTS or pose not in POSES or weapon not in WEAPONS:
        raise ValueError("Invalid actor mount")
    h = HEIGHTS[hero]
    index = index or CELLS[pose]
    if pose == "death":
        w, height = dimensions(hero, pose)
        grip = round(0.3 * w), -round(0.25 * height)
    else:
        body = braced(hero, index)
        w, height = body.get_size()
        # Trace the silhouette at the measured grip line and inset to the knuckles.
        row = round(height * HAND[hero][index - 1])
        edge = body.subsurface(0, row, w, 1).get_bounding_rect().right
        grip = edge - w // 2 - round(h * 0.06), row - height
    sx, sy = grip[0] - round(h * 0.12), grip[1] + round(h * 0.03)
    width = round(h * (0.55 if h < 300 else 0.48))
    if weapon == "boozer":
        width = round(h * 0.36)
    height = round(width * 0.67)
    gx, gy, mx, my = TOOLS.get(weapon, DEFAULT)
    rect = pg.Rect(
        grip[0] - round(gx * width), grip[1] - round(gy * height), width, height
    )
    return Mount(
        (0, 0),
        (sx, sy),
        grip,
        (rect.x + round(mx * width), rect.y + round(my * height)),
        rect,
    )


def region(name: str, rect: pg.Rect) -> pg.Surface:
    sheet = load(name)
    if not sheet.get_rect().contains(rect):
        logging.getLogger(__name__).error("Invalid frame %s %s", name, rect)
        return warning()
    return sheet.subsurface(rect)


@lru_cache(maxsize=16)
def load(name: str) -> pg.Surface:
    try:
        return art(name)
    except (OSError, pg.error):
        logging.getLogger(__name__).error("Missing pose art %s", name)
        return warning()


def warning() -> pg.Surface:
    fallback = pg.Surface((64, 64), pg.SRCALPHA)
    pg.draw.circle(fallback, "#f69545", (32, 32), 28)
    pg.draw.line(fallback, "black", (32, 14), (32, 40), 6)
    pg.draw.circle(fallback, "black", (32, 49), 3)
    return fallback


CELLS = dict(zip(POSES, (1, 2, 4, 5, 6, 7, 8, 9, 7, 11), strict=True))


def source(hero: str, index: int) -> tuple[str, pg.Rect]:
    if hero not in HEIGHTS or not 0 <= index < 12:
        raise ValueError("Unknown pose")
    name = hero.lower()
    w, h = load(name).get_size()
    return name, pg.Rect(index % 4 * w // 4, index // 4 * h // 3, w // 4, h // 3)


@lru_cache(maxsize=72)
def cutout(cell: pg.Surface) -> pg.Surface:
    """Ignore the translucent atlas matte outside the main silhouette."""
    mask = pg.mask.from_surface(cell, 215).connected_component()
    bounds = mask.get_bounding_rects()
    if not bounds:
        logging.getLogger(__name__).error("Empty art cell")
        return warning()
    shape = mask.to_surface(setsurface=cell, unsetcolor=(0, 0, 0, 0))
    return shape.subsurface(shape.get_bounding_rect()).copy()


@lru_cache(maxsize=64)
def frame(hero: str, index: int) -> pg.Surface:
    sheet, rect = source(hero, index)
    if load(sheet).get_width() < 312:
        return warning()
    body = cutout(region(sheet, rect))
    if index == 3 and hero == "Jens":
        return pg.transform.flip(body, True, False)
    return body


# Vertical grip positions for the nine ready poses, in reading order.
HAND = {
    "Zac": (0.17, 0.17, 0.17, 0.22, 0.18, 0.22, 0.16, 0.23, 0.19),
    "Dayna": (0.167, 0.18, 0.18, 0.213, 0.16, 0.22, 0.16, 0.16, 0.126),
    "Claire": (0.31, 0.31, 0.31, 0.375, 0.3, 0.36, 0.29, 0.25, 0.25),
    "Opa": (0.19, 0.19, 0.19, 0.26, 0.18, 0.245, 0.185, 0.2, 0.177),
    "Oma": (0.195, 0.2, 0.2, 0.245, 0.19, 0.25, 0.175, 0.21, 0.177),
    "Ezri": (0.335, 0.33, 0.33, 0.4, 0.3, 0.4, 0.324, 0.32, 0.29),
    "Jasper": (0.19, 0.20, 0.20, 0.25, 0.18, 0.25, 0.19, 0.18, 0.18),
    "Jens": (0.36, 0.36, 0.36, 0.395, 0.38, 0.36, 0.34, 0.32, 0.35),
    "Dieter": (0.225, 0.23, 0.23, 0.285, 0.21, 0.235, 0.205, 0.195, 0.2),
    "William": (0.4, 0.4, 0.4, 0.44, 0.39, 0.42, 0.39, 0.36, 0.36),
}


@lru_cache(maxsize=9 * len(HEIGHTS))
def braced(hero: str, index: int) -> pg.Surface:
    if hero not in HAND or not 1 <= index <= 9:
        raise ValueError("Invalid grip frame")
    if hero in SEPARATE_READY:
        sheet = load(hero.lower() + "_ready")
        if sheet.get_width() < 312:
            return warning()
        w, h = sheet.get_width() // 3, sheet.get_height() // 3
        row, col = divmod(index - 1, 3)
        body = cutout(sheet.subsurface(col * w, row * h, w, h))
    else:
        body = frame(hero, index)
    height = round(
        HEIGHTS[hero] * (1, 0.98, 0.98, 0.74, 0.89, 0.81, 1, 0.99, 0.94)[index - 1]
    )
    return pg.transform.smoothscale(
        body, (round(body.get_width() * height / body.get_height()), height)
    )


def dimensions(hero: str, pose: str) -> tuple[int, int]:
    if pose != "death":
        return braced(hero, CELLS[pose]).get_size()
    scale = HEIGHTS[hero] / frame(hero, 1).get_height()
    body = frame(hero, CELLS[pose])
    return round(body.get_width() * scale), round(body.get_height() * scale)


def validate() -> int:
    from .armory import receiver

    count = 0
    for hero in HEIGHTS:
        for index in range(12):
            name, rect = source(hero, index)
            if not load(name).get_rect().contains(rect):
                raise ValueError((hero, index))
        for pose in POSES:
            for weapon in WEAPONS:
                a = mount(hero, pose, weapon)
                w, h = dimensions(hero, pose)
                body = pg.Rect(-w // 2, -h, w + 1, h + 1)
                if not all(
                    body.collidepoint(v) for v in (a.foot, a.shoulder, a.grip)
                ) or not all(a.bounds.collidepoint(v) for v in (a.grip, a.muzzle)):
                    raise ValueError((hero, pose, weapon))
                if not receiver(weapon, a.bounds.width).get_bounding_rect():
                    raise ValueError(weapon)
                count += 1
    return count
