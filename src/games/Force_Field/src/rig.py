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
    "boozer": (0.35, 0.69, 0.86, 0.45),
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
    if pose == "crouch":
        h = round(h * 0.81)
    shoulder_y = {"Jasper": 0.37, "Jens": 0.39, "William": 0.45}.get(hero, 0.29)
    dx, dy = {
        "fire": (0.035, -0.04),
        "recoil": (-0.025, -0.045),
        "dash": (0.035, 0.06),
        "jump": (0.025, -0.02),
        "hit": (-0.045, 0.045),
        "shield": (0, -0.03),
        "death": (0, 0.2),
    }.get(pose, (0.0, 0.0))
    sx = round(h * (0.135 + dx))
    sy = round(h * (shoulder_y + dy - 1))
    grip = (sx + round(0.058 * h), sy + round(0.087 * h))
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


def source(hero: str, index: int) -> tuple[str, pg.Rect]:
    if hero not in HEIGHTS or not 0 <= index < 4:
        raise ValueError("Unknown pose")
    if hero == "Claire":
        if not index:
            return "scouts", pg.Rect(6, 942, 302, 302)
        sheet = load("runner")
        width, h = sheet.get_size()
        return "runner", pg.Rect((index - 1) * width // 4, 0, width // 4, h)
    row = tuple(HEIGHTS).index(hero) - 1
    edges = (0, 316, 626, 944, 1254)
    return "crew", (
        pg.Rect(index * 313, edges[row], 313, edges[row + 1] - edges[row])
        if index
        else pg.Rect(70, edges[row], 178, 178)
    )


def frame(hero: str, index: int) -> pg.Surface:
    return region(*source(hero, index))


def validate() -> int:
    from .armory import receiver

    count = 0
    for hero, h in HEIGHTS.items():
        for index in range(4):
            name, rect = source(hero, index)
            if not load(name).get_rect().contains(rect):
                raise ValueError((hero, index))
        for pose in POSES:
            for weapon in WEAPONS:
                a = mount(hero, pose, weapon)
                body = pg.Rect(-h // 2, -h, h, h + 1)
                if not all(
                    body.collidepoint(v) for v in (a.foot, a.shoulder, a.grip)
                ) or not all(a.bounds.collidepoint(v) for v in (a.grip, a.muzzle)):
                    raise ValueError((hero, pose, weapon))
                if not receiver(weapon, a.bounds.width).get_bounding_rect():
                    raise ValueError(weapon)
                count += 1
    return count
