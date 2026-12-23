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

HEIGHTS = {"Claire": 434, "Jasper": 345, "Jens": 407, "Dieter": 434, "William": 245}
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
    "pistol": (0.35, 0.66, 0.76, 0.28),
    "c4": (0.38, 0.7, 0.78, 0.25),
    "boozer": (0.37, 0.68, 0.9, 0.29),
    "hive": (0.32, 0.71, 0.85, 0.17),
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
    timer = p.alt_shot or p.shoot_timer
    if timer and p.current_weapon == p.last_fired:
        age = WEAPONS[p.current_weapon]["cooldown"] - timer
        if age < 8:
            return "fire" if age < 3 else "recoil"
    if p.shield_active:
        return "shield"
    return "stride" if p.is_moving else "idle"


@lru_cache(maxsize=1024)
def mount(hero: str, pose: str, weapon: str) -> Mount:
    if hero not in HEIGHTS or pose not in POSES or weapon not in WEAPONS:
        raise ValueError("Invalid actor mount")
    h = HEIGHTS[hero]
    frame_w, frame_h = dimensions(hero, pose)
    shoulder_y = {"Jasper": 0.37, "Jens": 0.39, "William": 0.45}.get(hero, 0.29)
    # Normalized right-hand marks on the cropped action frames.
    hx, hy = {
        "idle": (0.92, 0.65 if hero in ("Jasper", "Jens", "William") else 0.59),
        "stride": (0.9, 0.51),
        "crouch": (0.92, 0.77 if hero in ("Claire", "Jasper") else 0.66),
        "dash": (0.9, 0.37),
        "jump": (0.94, 0.55),
        "fire": (0.94, 0.24 if hero in ("Claire", "Dieter") else 0.34),
        "recoil": (0.91, 0.52),
        "hit": (0.93, 0.28),
        "shield": (0.91, 0.27),
        "death": (0.91, 0.86),
    }[pose]
    sx = round(frame_w * 0.24)
    sy = round(frame_h * (shoulder_y - 1))
    grip = round((hx - 0.5) * frame_w), round((hy - 1) * frame_h)
    width = round(h * (0.53 if hero == "William" else 0.48))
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


CELLS = dict(zip(POSES, (1, 2, 4, 5, 6, 7, 8, 9, 10, 11), strict=True))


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
    if index == 3 and hero in {"Jasper", "Jens"}:
        return pg.transform.flip(body, True, False)
    return body


def dimensions(hero: str, pose: str) -> tuple[int, int]:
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
