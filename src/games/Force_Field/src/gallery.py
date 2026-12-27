"""Software span renderer for the walkable gallery, crystal grotto and falls."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np

from .relief import View, spans, tiles
from .solids import SOFFIT, Box

NEAR = 0.03


@lru_cache(maxsize=8)
def _bounds(center: int, solids: tuple[Box, ...]) -> Any:
    """Retain the physical volumes and approximate the vault with six ledges."""
    boxes = list(solids)
    axis = center + 0.5
    for sign in (-1, 1):
        middle = axis + sign * 3.4
        for y in (center - 0.93, center + 2.12):
            boxes.append(Box((middle - 0.87, y, -0.31), (1.74, 0.04, SOFFIT + 0.31), 7))
        for i in range(6):
            width = 0.17
            offset = 0.58 + 0.16 * i
            height = 2.23 - i * 0.48
            boxes.append(
                Box(
                    (axis + sign * offset - width / 2, center - 2, height),
                    (width, 5, SOFFIT - height),
                    6,
                )
            )
        for i in range(5):
            x = axis + sign * (1.5 + i * 0.42)
            boxes.append(
                Box(
                    (x - 0.24, center - 1.05 - 0.21 * np.sin(i), -0.35),
                    (0.48, 1.25, 1.88 + 0.63 * np.cos(i * 7)),
                    6,
                )
            )
    low = np.asarray([box.origin for box in boxes]).T
    high = low + np.asarray([box.size for box in boxes]).T
    return low, high, np.asarray([box.layer - 6 for box in boxes], dtype=np.int32)


def _intersections(view: View, bounds: Any) -> tuple[Any, ...]:
    """Intersect each ray with the horizontal footprint of each floating volume."""
    low, high, layers = bounds
    x0, x1 = (low[0] - view.x) / view.dx[:, None], (high[0] - view.x) / view.dx[:, None]
    y0, y1 = (low[1] - view.y) / view.dy[:, None], (high[1] - view.y) / view.dy[:, None]
    entry = np.maximum(NEAR, np.maximum(np.minimum(x0, x1), np.minimum(y0, y1)))
    exit_at = np.minimum(np.maximum(x0, x1), np.maximum(y0, y1))
    upper, lower = (view.eye - high[2]) * view.scale, (view.eye - low[2]) * view.scale
    top = view.edge(upper, np.where(upper > 0, exit_at, entry))
    bottom = view.edge(lower, np.where(lower > 0, entry, exit_at))
    bottom[exit_at <= entry] = 0
    col, box, row = spans(top, bottom)
    delta = row * view.step - view.horizon
    near = entry[col, box]
    plane = np.where(delta > 0, upper[box], lower[box]) / np.where(delta == 0, 1, delta)
    depth = np.maximum(np.where(delta == 0, 0, plane), near).astype(np.float32)
    np.minimum.at(view.depth, (col, row), depth)
    keep = view.depth[col, row] == depth
    return (
        col[keep],
        row[keep],
        layers[box[keep]],
        depth[keep],
        ((delta == 0) | (plane <= near))[keep],
    )


@lru_cache(maxsize=3)
def _palette(index: int) -> Any:
    """Match the liquid and reflected cave light to this sector's hazard."""
    bank = tiles("foundry").copy()
    pixels = bank.view(np.uint8).reshape(4, 256, 256, 4)
    glow = ((0.35, 0.95, 1.2), (1.65, 0.45, 0.06), (0.83, 0.43, 1.6))[index]
    light = np.asarray(glow[::-1])
    intensity = pixels[1, :, :, 1].astype(np.float32) / 255
    pixels[1, :, :, :3] = np.clip((intensity[:, :, None] ** 1.5) * 315 * light, 0, 255)
    rock = pixels[0, :, :, :3]
    rock[:] = np.clip(
        rock * 0.63 + ((rock[:, :, 1:2] / 255) ** 2) * 230 * light, 0, 255
    )
    return bank


def draw(view: View, land: Any) -> None:
    """Use the winning linear depth for each rock, soffit and platform texel."""
    bounds = _bounds(len(land.z) // 2, land.solids)
    col, row, layer, depth, face = _intersections(view, bounds)
    x = view.x + depth * view.dx[col]
    y = view.y + depth * view.dy[col]
    z = view.eye - (row * view.step - view.horizon) * depth / view.scale
    u = np.where(face, x + y, x)
    v = np.where(face, -z, y)
    flow = layer == 1
    u[flow] += 0.018 * np.sin(z[flow] * 7 + land.clock * 0.07)
    v[flow] = -z[flow] * 0.39 - land.clock * 0.009
    s, t = (u * 256).astype(int) & 255, (v * 256).astype(int) & 255
    view.color[col, row] = _palette(land.index)[layer, s, t]
