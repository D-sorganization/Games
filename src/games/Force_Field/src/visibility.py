"""Camera-space coordinates and finite wall cover for Force Field."""

from __future__ import annotations

import math
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, NamedTuple

import numpy as np
import pygame as pg

from .constants import SCREEN_HEIGHT as HEIGHT
from .constants import SCREEN_WIDTH as WIDTH

if TYPE_CHECKING:
    from .game import Game
    from .player import Player


class Projection(NamedTuple):
    depth: float
    x: int
    unit: float


def magnification(half: float) -> float:
    """Use one pixel scale for the deck, cover, actors and tracers."""
    return math.pi / 6 / half


def project(
    p: Player, x: float, y: float, half: float, perspective: bool = False
) -> Projection | None:
    """Project onto the renderer's equiangular rays using forward depth for scale."""
    if half <= 0:
        raise ValueError("Expected a positive half field of view")
    dx, dy = x - p.x, y - p.y
    depth = dx * math.cos(p.angle) + dy * math.sin(p.angle)
    if depth <= 0:
        return None
    angle = math.remainder(math.atan2(dy, dx) - p.angle, math.tau)
    # Near-parallel rays can overflow SDL integer rectangles.
    if perspective and abs(angle) >= math.pi / 2 - 1e-5:
        return None
    offset = math.tan(angle) / math.tan(half) if perspective else angle / half
    center = round(WIDTH * 0.5 * (1 + offset))
    return Projection(depth, center, HEIGHT * magnification(half) / max(0.05, depth))


class Visibility:
    """Only opaque world pixels occlude later draws. UI never writes depth."""

    def __init__(self) -> None:
        self.depth = np.full((WIDTH, HEIGHT), np.inf, dtype=np.float32)

    def walls(
        self,
        distances: np.ndarray[Any, Any],
        heights: np.ndarray[Any, Any],
        horizon: int,
    ) -> None:
        # Repeat the nearest wall sample exactly as the horizontal upscale does.
        rays = np.arange(WIDTH) * len(distances) // WIDTH
        tops = np.ceil(horizon - heights[rays] / 2).astype(int)
        self.depth.fill(np.inf)
        # The ground behind the wall is also hidden.
        np.copyto(
            self.depth, distances[rays, None], where=np.arange(HEIGHT) >= tops[:, None]
        )

    def region(self, rect: pg.Rect) -> np.ndarray[Any, Any]:
        return self.depth[rect.left : rect.right, rect.top : rect.bottom]

    def visible(self, bounds: pg.Rect, depth: float) -> bool:
        rect = bounds.clip((0, 0, WIDTH, HEIGHT))
        return bool(rect and np.any(self.region(rect) >= depth))

    def actor(
        self, screen: pg.Surface, sprite: pg.Surface, bounds: pg.Rect, depth: float
    ) -> None:
        """Clip a freshly rendered actor without modifying its source atlas."""
        rect = bounds.clip(screen.get_rect())
        if not rect:
            return
        area = rect.move(-bounds.x, -bounds.y)
        region = self.region(rect)
        alpha = pg.surfarray.pixels_alpha(sprite.subsurface(area))
        alpha[region < depth] = 0
        region[alpha >= 160] = depth
        del alpha
        screen.blit(sprite, rect, area)

    @contextmanager
    def overlay(
        self, screen: pg.Surface, depth: float, bounds: pg.Rect
    ) -> Iterator[None]:
        """Preserve nearer pixels across multi-pass effects and additive blends."""
        rect = screen.get_clip().clip(bounds)
        previous = screen.get_clip()
        hidden = self.region(rect) + 0.001 < depth
        surface = screen.subsurface(rect) if rect and np.any(hidden) else None
        if surface is not None:
            saved = pg.surfarray.pixels2d(surface).copy()
        screen.set_clip(rect)
        try:
            yield
        finally:
            screen.set_clip(previous)
            if surface is not None:
                pixels = pg.surfarray.pixels2d(surface)
                np.copyto(pixels, saved, where=hidden)
                del pixels


class Mark(NamedTuple):
    x: int
    feet: int
    unit: float
    depth: float

    def label(self, scene: Game, text: pg.Surface, bottom: int, width: int) -> None:
        """Shift the entire tag onto an exposed legible portion or omit it."""
        screen = scene.screen
        cover = scene.raycaster.cover
        for fraction in (0, 0.16, -0.16, 0.33, -0.33):
            x = self.x + round(width * fraction)
            rect = text.get_rect(midbottom=(x, bottom))
            if not screen.get_clip().contains(rect):
                continue
            probe = pg.Rect(x, bottom, 1, min(8, max(1, self.feet - bottom)))
            if cover.visible(probe, self.depth) and np.all(
                cover.region(rect) >= self.depth
            ):
                screen.blit(text, rect)
                return

    def bounds(self, radius: int, lift: int = 0) -> pg.Rect:
        return pg.Rect(
            self.x - radius, self.feet - lift - radius, radius * 2 + 1, radius * 2 + 1
        )


def place(scene: Game, x: float, y: float, *, upper: bool = False) -> Mark | None:
    """Use the current frame horizon, including pitch, jump, sway and shake."""
    cast = scene.raycaster
    pt = project(scene.player, x, y, cast.half, bool(getattr(cast, "world", None)))
    if pt is None or pt.depth < 0.18 or not -WIDTH < pt.x < WIDTH * 2:
        return None
    from .solids import TOP

    height = cast.eye - TOP if upper else cast.above(x, y)
    return Mark(pt.x, round(cast.horizon + height * pt.unit), pt.unit, pt.depth)
