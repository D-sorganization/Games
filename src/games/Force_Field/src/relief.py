"""Front-to-back terrain spans between exact ray / grid crossings."""

from __future__ import annotations

import os
from functools import lru_cache
from time import perf_counter
from typing import Any, NamedTuple

import numpy as np
import pygame as pg

from .constants import SCREEN_HEIGHT as H
from .constants import SCREEN_WIDTH as W

try:
    from ._spans import Paint as accelerator
except ImportError:
    accelerator = None

if os.environ.get("FF_NUMPY") == "1":
    accelerator = None


@lru_cache(maxsize=2)
def tiles(name: str = "crossings") -> Any:
    from .breach import art

    atlas = art(name)
    w = atlas.get_width() // 2
    return np.stack(
        [
            pg.surfarray.array2d(
                pg.transform.smoothscale(
                    atlas.subsurface(i % 2 * w + 4, i // 2 * w + 4, w - 8, w - 8),
                    (256, 256),
                ).convert()
            )
            for i in range(4)
        ]
    ).view(np.uint32)


def resolution(cast: Any) -> int:
    """Select a real sample rate for each output quality."""
    return max(cast.render_scale, 2 if getattr(cast, "slow", 0) >= 12 else 1)


def record(cast: Any, step: int, elapsed: float) -> None:
    """Ignore sporadic hitches. Match the GL fallback threshold."""
    if step == 1:
        cast.slow = max(0, getattr(cast, "slow", 0) + (1 if elapsed > 0.016 else -1))


class View:
    """Horizontal rays parameterized by forward depth, shared by all spans."""

    def __init__(self, cast: Any, player: Any) -> None:
        self.step = resolution(cast)
        self.width, self.height = W // self.step, H // self.step
        self.x, self.y = player.x, player.y
        dx, dy = cast._get_ray_directions(player)
        cos = cast.cos_deltas_zoomed if player.zoomed else cast.cos_deltas
        rays = np.arange(self.width) * len(dx) // self.width
        self.dx, self.dy = dx[rays] / cos[rays], dy[rays] / cos[rays]
        self.scale = H * cast.zoom
        self.eye, self.horizon = cast.eye, cast.horizon
        self.depth = np.full((self.width, self.height), np.inf, np.float32)
        self.color = np.zeros(self.depth.shape, np.uint32)

    def edge(self, height: Any, at: Any) -> Any:
        """First row at or below an edge, clipped before integer conversion."""
        screen = self.horizon + height / np.maximum(0.001, at)
        return np.ceil(np.clip(screen / self.step, 0, self.height)).astype(np.int32)

    def present(self, cast: Any, screen: pg.Surface) -> None:
        """Exactly match the coverage mask to the scaled colour samples."""
        if accelerator and screen.get_bytesize() == 4:
            from ._spans import present

            depth = cast.cover.depth
            if not depth.flags.f_contiguous:
                depth = cast.cover.depth = np.empty((W, H), np.float32, order="F")
            present(
                self.color, self.depth, pg.surfarray.pixels2d(screen), depth, self.step
            )
            return
        floor = pg.Surface(self.color.shape, depth=32)
        pg.surfarray.blit_array(floor, self.color)
        layer = pg.transform.scale(floor, (W, H))
        depth = self.depth.repeat(self.step, 0).repeat(self.step, 1)
        np.copyto(
            pg.surfarray.pixels2d(screen),
            pg.surfarray.pixels2d(layer),
            where=np.isfinite(depth),
        )
        cast.cover.depth = depth


class Cells(NamedTuple):
    column: Any
    row: Any
    tile_x: Any
    tile_y: Any
    depth: Any
    face: Any


def spans(top: Any, bottom: Any) -> tuple[Any, Any, Any]:
    """Expand only positive spans to column, segment and scanline indices."""
    counts = bottom - top
    col, seg = np.nonzero(counts > 0)
    sizes = counts[col, seg]
    idx = np.repeat(np.arange(len(col)), sizes)
    starts = top[col, seg] - (np.cumsum(sizes) - sizes)
    row = np.arange(len(idx)) + starts[idx]
    return col[idx], seg[idx], row


def _landscape(view: View, cast: Any) -> Cells:
    """Walk the entire skyline so rooftops and distant ridges survive a jump."""
    land = cast.land
    limit = len(land.z)
    lines = np.arange(limit + 1)[None, :]
    cuts = np.concatenate(
        ((lines - view.x) / view.dx[:, None], (lines - view.y) / view.dy[:, None]),
        axis=1,
    )
    cuts = np.sort(np.where(cuts > 0, cuts, limit * 2), axis=1)
    cuts = np.minimum(cuts[:, : limit * 2], limit * 2)
    start = np.pad(cuts[:, :-1], ((0, 0), (1, 0)))
    mid = 0.5 * (start + cuts)
    x = view.x + view.dx[:, None] * mid
    y = view.y + view.dy[:, None] * mid
    valid = (x >= 0) & (x < limit) & (y >= 0) & (y < limit) & (start < cuts)
    a = np.clip(x.astype(np.int32), 0, limit - 1)
    b = np.clip(y.astype(np.int32), 0, limit - 1)
    z = land.z[b, a] + (cast.np_grid[b, a] != 0)
    height = (view.eye - z) * view.scale
    top = view.edge(height, np.where(height > 0, cuts, start))
    top[~valid] = view.height
    top = np.minimum.accumulate(top, axis=1)
    bottom = np.pad(top[:, :-1], ((0, 0), (1, 0)), constant_values=view.height)
    col, seg, row = spans(top, bottom)
    near = start[col, seg]
    delta = row * view.step - view.horizon
    floor = height[col, seg] / np.maximum(delta, 1)
    face = (delta <= 0) | (floor < near)
    depth = np.where(face, near, floor)
    return Cells(col, row, a[col, seg], b[col, seg], depth, face)


def materials(cast: Any) -> Any:
    """Create one shared layer index per tile, including live destructible cover."""
    land = cast.land
    layers = np.ones(land.z.shape, np.int8)
    layers[land.pits] = 2 + land.index
    layers[land.deck] = 5
    layers[cast.np_grid != 0] = 0
    if land.site:
        center = len(land.z) // 2
        for sign in (-1, 1):
            layers[center - 6 : center + 2, center + sign * land.radius] = 8
        for x, y in land.crates:
            layers[y, x] = 9
    return layers


def _paint(view: View, cast: Any, cells: Cells) -> None:
    land = cast.land
    col, row, a, b, depth, face = cells
    x, y = view.x + view.dx[col] * depth, view.y + view.dy[col] * depth
    u, v = (x * 256).astype(int) & 255, (y * 256).astype(int) & 255
    light = np.clip(12 - depth * 0.58, 0, 12).astype(int)
    color = cast.deck_bank[light, u, v]
    layer = materials(cast)[b, a]
    wall = layer == 0
    # Walls and vertical risers wrap in world space, including the ridge tops.
    panel = wall | face
    high = view.eye - (row * view.step - view.horizon) * depth / view.scale
    t = np.where(face, ((land.z[b, a] - high) * 256).astype(int) & 255, v)
    s = np.where(face, (u + v) & 255, u)
    shade = np.maximum(0, light - 2 * (face & (u == 0)))
    color[panel] = cast.wall_bank[shade[panel], s[panel], t[panel]]
    pit = (layer == 2 + land.index) & ~panel
    deck = (layer == 5) & ~panel
    flow = land.clock // (6 if land.index == 2 else 2)
    color[pit] = tiles()[land.index, (u[pit] + flow) & 255, v[pit]]
    color[deck] = tiles()[3, u[deck], v[deck]]
    if land.site:
        site = layer >= 8
        color[site] = tiles("foundry")[layer[site] - 6, s[site], t[site]]
    view.color[col, row] = color
    view.depth[col, row] = depth


def draw(cast: Any, screen: pg.Surface, p: Any) -> None:
    """Paint the height field and optional floating gallery without a GL device."""
    start = perf_counter()
    view = View(cast, p)
    if accelerator:
        from .gallery import _bounds, _palette

        land = cast.land
        bounds = _bounds(len(land.z) // 2, land.solids) if land.site else None
        painter = accelerator(
            view, cast, (tiles(), _palette(land.index)), materials(cast)
        )
        painter.draw(cast.np_grid, bounds)
    else:
        _paint(view, cast, _landscape(view, cast))
        if cast.land.site:
            from .gallery import draw as draw_gallery

            draw_gallery(view, cast.land)
    view.present(cast, screen)
    record(cast, view.step, perf_counter() - start)
