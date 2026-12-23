"""Projected bursts and animated honeybee wings."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .breach import art
from .firelight import HOT, PAINT, glow
from .visibility import place

if TYPE_CHECKING:
    from .game import Game


@lru_cache(maxsize=80)
def bee(size: int, down: bool, left: bool) -> pg.Surface:
    if not 1 <= size <= 256:
        raise ValueError("Invalid drone size")
    region = art("wildfire").subsurface(627 * int(down), 0, 627, 526)
    scaled = pg.transform.smoothscale(region, (size, round(size * 0.84)))
    return pg.transform.flip(scaled, left, False)


@lru_cache(maxsize=32)
def cloud(size: int, smoke: bool, kind: str) -> pg.Surface:
    region = art("wildfire").subsurface(627 * int(smoke), 555, 627, 699)
    sprite = pg.transform.smoothscale(region, (size, size))
    if kind in ("plasma", "pulse", "freezer", "laser", "snot"):
        sprite.fill((65, 65, 65), special_flags=pg.BLEND_RGB_MULT)
        sprite.fill(PAINT.get(kind, (45, 139, 250)), special_flags=pg.BLEND_RGB_ADD)
    # Feather the turbulent cloud before compositing it over the horizon.
    mask = pg.Surface((size, size), pg.SRCALPHA)
    mid = size // 2
    for i in range(16):
        pg.draw.circle(
            mask, (255, 255, 255, i * 17), (mid, mid), round(mid * (1 - i * 0.016))
        )
    sprite.blit(mask, (0, 0), special_flags=pg.BLEND_RGBA_MULT)
    return sprite


@dataclass
class Blast:
    x: float
    y: float
    kind: str
    age: int = 0

    def draw(self, scene: Game) -> None:
        pos = place(scene, self.x, self.y)
        if not pos:
            return
        x, y, unit, depth = pos
        screen = scene.screen
        t = self.age / 40
        y -= round(unit * (0.42 + t * 0.33))
        color = PAINT.get(self.kind, HOT)
        scale = 2.35 if self.kind in ("bomb", "c4", "gas", "diaper") else 1.48
        radius = int(min(310, unit * scale * 0.5))
        size = max(16, 16 * round(radius * (0.62 + 1.6 * (1 - math.exp(-5 * t))) / 16))
        extent = max(
            size // 2 + 4,
            round(radius * (0.7 + 3.3 * t + t * t)),
            min(160, radius * 2 + 8),
        )
        box = pos.bounds(extent, pos.feet - y)
        with scene.raycaster.cover.overlay(screen, depth, box):
            for smoke, alpha in ((False, 1 - 1.8 * t), (True, min(t * 3, 1) * (1 - t))):
                if alpha > 0:
                    sprite = cloud(size, smoke, self.kind)
                    sprite.set_alpha(max(0, min(255, round(255 * alpha))))
                    screen.blit(sprite, sprite.get_rect(center=(x, y)))
            if t < 0.35:
                light = glow(color, min(160, 8 * round(radius * (0.35 - t) / 2) + 8))
                screen.blit(
                    light, light.get_rect(center=(x, y)), special_flags=pg.BLEND_RGB_ADD
                )
            for i in range(26):
                a = i * 2.4
                dist = radius * (0.4 + 2.1 * t) * (1 + i % 5 * 0.13)
                dx, dy = math.cos(a) * dist, math.sin(a) * dist
                tip = x + dx, y + dy + radius * t * t
                start = tip[0] - dx * (1 - t) * 0.16, tip[1] - dy * (1 - t) * 0.16
                if self.kind == "diaper":
                    # Ballistic clumps with a lit rim and tiny satellite droplets.
                    r = max(
                        1, round(min(22, radius * 0.13) * (1 - t) * (1 + i % 3 * 0.35))
                    )
                    u, v = round(tip[0]), round(tip[1])
                    pg.draw.circle(screen, "#643214", (u + r, v - r), max(1, r // 2))
                    pg.draw.circle(screen, "#3c1b12", (u, v), r + 1)
                    pg.draw.circle(screen, "#975324", (u, v), r)
                    pg.draw.circle(
                        screen, "#724121", (u - r, v + r // 2), max(1, r * 2 // 3)
                    )
                    pg.draw.circle(
                        screen, "#af602e", (u - r, v + r // 4), max(1, r // 2)
                    )
                    pg.draw.circle(
                        screen, "#6d341b", (u + r // 2, v + r // 3), max(1, r * 2 // 3)
                    )
                    pg.draw.circle(
                        screen, "#ffba6d", (u - r // 3, v - r // 2), max(1, r // 4)
                    )
                    pg.draw.circle(
                        screen, "#73381c", (u - r * 2, v + r), max(1, r // 3)
                    )
                    continue
                pg.draw.aaline(
                    screen, tuple(round(c * (1 - t)) for c in color), start, tip
                )
