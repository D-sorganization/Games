"""Front-to-back terrain spans between exact ray / grid crossings."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np
import pygame as pg

from .constants import SCREEN_HEIGHT as H
from .constants import SCREEN_WIDTH as W


@lru_cache(maxsize=1)
def tiles() -> Any:
    from .breach import art

    atlas = art("crossings")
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
    )


def draw(cast: Any, screen: pg.Surface, p: Any) -> None:
    land = cast.land
    distance, _, hit, side, cos = cast._calculate_rays(p)
    cast.z_buffer = distance
    # Preserve an exact silhouette on the original rays, even at low quality.
    dx, dy = cast._get_ray_directions(p)
    scale = H * cast.zoom
    wall = np.maximum(0.001, distance * cos)
    z = land.z[
        (p.y + dy * (distance - 0.001)).astype(int),
        (p.x + dx * (distance - 0.001)).astype(int),
    ]
    top = cast.horizon + (cast.eye - z - 1) * scale / wall
    cast.wall_top = top
    ray = np.arange(W) * len(dx) // W
    cover = cast.cover.depth
    cover.fill(np.inf)
    np.copyto(cover, wall[ray, None], where=np.arange(H) >= top[ray, None])
    rows = np.arange(
        max(0, int(top.min())), min(H, int((top + scale / wall).max()) + 1)
    )
    v = (rows[None, :] - top[:, None]) * (256 * wall / scale)[:, None]
    light = np.clip(12 - distance * 0.45 - side * 3, 0, 12).astype(int)
    paint = cast.wall_bank[
        light[:, None], (hit * 255).astype(int)[:, None], np.clip(v, 0, 255).astype(int)
    ]
    pixels = pg.surfarray.pixels2d(screen)
    if rows.size:
        np.copyto(
            pixels[:, rows[0] : rows[-1] + 1],
            paint[ray],
            where=((v >= 0) & (v < 256))[ray],
        )
    del pixels
    # Rasterise floor spans at half resolution. Each ray enters cells in order,
    # emitting just the pixels above the previous near edge.
    step = max(2, cast.render_scale)
    indices = ray[::step]
    dx, dy = dx[indices], dy[indices]
    stop = distance[indices, None]
    lines = np.arange(1, len(land.z))[None, :]
    lines = lines[
        :,
        max(0, int(min(p.x, p.y) - distance.max()) - 1) : int(
            max(p.x, p.y) + distance.max()
        )
        + 1,
    ]
    cuts = np.concatenate(
        ((lines - p.x) / dx[:, None], (lines - p.y) / dy[:, None]), axis=1
    )
    cuts = np.sort(np.where((cuts > 0) & (cuts < stop), cuts, stop), axis=1)
    cuts = cuts[:, : int(np.max(np.sum(cuts < stop, axis=1))) + 1]
    start = np.pad(cuts[:, :-1], ((0, 0), (1, 0)))
    mid = (cuts + start) * 0.5
    a = (p.x + dx[:, None] * mid).astype(int)
    b = (p.y + dy[:, None] * mid).astype(int)
    height = (cast.eye - land.z[b, a]) * scale / cos[indices, None]
    edges = cast.horizon + height / np.maximum(
        0.001, np.where(height >= 0, cuts, start)
    )
    top = np.minimum.accumulate(
        np.clip(np.ceil(edges / 2), 0, H // 2).astype(int), axis=1
    )
    counts = -np.diff(top, axis=1, prepend=H // 2)
    col, seg = np.nonzero(counts)
    sizes = counts[col, seg]
    idx = np.repeat(np.arange(len(col)), sizes)
    r, s = col[idx], seg[idx]
    row = top[r, s] + np.arange(len(idx)) - (np.cumsum(sizes) - sizes)[idx]
    run = np.maximum(0.001, start[r, s])
    delta = row * 2 - cast.horizon
    d = np.divide(height[r, s], delta, out=run.copy(), where=delta > 0)
    face = (d < run) | (delta <= 0)
    d = np.where(face, run, d)
    x, y = p.x + dx[r] * d, p.y + dy[r] * d
    u, t = (x * 128).astype(int) & 255, (y * 128).astype(int) & 255
    shade = np.clip(12 - d, 0, 12).astype(int)
    color = cast.deck_bank[shade, u, t].copy()
    i, j = a[r, s], b[r, s]
    pit = land.pits[j, i]
    deck = land.deck[j, i]
    flow = land.clock // (6 if land.index == 2 else 2)
    color[pit] = tiles()[land.index, (u[pit] + flow) & 255, t[pit]]
    color[deck] = tiles()[
        3, (x[deck] * 256).astype(int) & 255, (y[deck] * 256).astype(int) & 255
    ]
    color[face] = cast.wall_bank[
        shade[face],
        (u[face] + t[face]) & 255,
        ((row[face] * 2 - cast.horizon) * d[face] * 256 / scale).astype(int) & 255,
    ]
    if land.kind == "void":
        color[pit & ~face] = tiles()[
            2, (r[pit & ~face] + flow) & 255, row[pit & ~face] & 255
        ]
    buf = np.zeros((len(dx), H // 2), np.uint32)
    buf[r, row] = color
    depth = np.full(buf.shape, np.inf, np.float32)
    depth[r, row] = d * cos[indices[r]]
    floor = pg.Surface(buf.shape, depth=32)
    pg.surfarray.blit_array(floor, buf)
    layer = pg.transform.scale(floor, (W, H))
    dist = depth.repeat(step, 0)[:W].repeat(2, 1)
    np.copyto(
        pg.surfarray.pixels2d(screen),
        pg.surfarray.pixels2d(layer),
        where=np.isfinite(dist),
    )
    np.minimum(cover, dist + 0.025, out=cover)
