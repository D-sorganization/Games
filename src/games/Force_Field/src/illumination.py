"""Shared directional shadows, foot contact, weather and software light pass."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING, Any

import numpy as np
import pygame as pg

from . import visibility
from .constants import SCREEN_HEIGHT as H
from .constants import SCREEN_WIDTH as W

if TYPE_CHECKING:
    from .game import Game

SAMPLES = 8
# RGB scattering at the horizon, in campaign order.
MIST = (
    (45, 91, 139),
    (134, 61, 55),
    (82, 145, 187),
    (151, 94, 75),
    (56, 46, 114),
    (45, 96, 90),
    (44, 42, 95),
    (78, 48, 107),
    (65, 94, 136),
    (104, 132, 162),
    (15, 82, 110),
    (110, 68, 50),
    (131, 80, 117),
)


Lamp = tuple[float, float, float, float, tuple[int, int, int]]


def sources(game: Any, land: Any, eye: float) -> list[Lamp]:
    """Share world-space positions, flash envelopes and palettes across both paths."""
    from .firelight import HOT, PAINT
    from .motion import IMPULSE, kick, reduced

    p = game.player
    ox, oy = p.camera_origin or (p.x, p.y)
    factor = 0.24 if reduced(game) else 1.0
    weapon = p.current_weapon
    energy = max(0.0, kick(p) / IMPULSE[weapon])
    if weapon in ("c4", "boozer", "polesaw", "blower"):
        energy = 0
    main: Lamp = (ox, oy, eye, energy * factor, PAINT.get(weapon, (255, 162, 83)))
    near: list[Lamp] = []
    for burst in game.particle_system.blasts[-3:]:
        level = land.floor(burst.x, burst.y) if land else 0
        near.append(
            (
                burst.x,
                burst.y,
                level + 0.46,
                (1.7 - burst.age * 0.0425) * factor,
                PAINT.get(burst.kind, HOT),
            )
        )
    for shot in game.projectiles:
        if not shot.alive or (shot.x - ox) ** 2 + (shot.y - oy) ** 2 > 36:
            continue
        level = land.floor(shot.x, shot.y) if land else 0
        # Rubber ducks launch in a tight fan. Their separate lamps would
        # otherwise wash out the enamel and cover around the first bank.
        power = 0.115 if getattr(shot, "weapon_type", "") == "duck" else 0.48
        near.append((shot.x, shot.y, level + shot.z, power * factor, shot.color))
    near.sort(key=lambda lamp: (lamp[0] - ox) ** 2 + (lamp[1] - oy) ** 2)
    result = [main, *near[:3]]
    # Closely stacked lamps share a highlight budget. Distant emitters
    # retain their own brightness, even with a salvo in flight.
    limit = 1.76 * factor
    if sum(lamp[3] for lamp in result) <= limit:
        return result
    adjusted: list[Lamp] = []
    for x, y, z, watts, hue in result:
        overlap = sum(
            w / (1 + (x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2)
            for a, b, c, w, _ in result
        )
        adjusted.append((x, y, z, watts * limit / max(limit, overlap), hue))
    return adjusted


def bake(grid: Any, land: Any) -> Any:
    """Bake skylight and sun visibility around ridges, decks and destructible cover."""
    z = (grid != 0).astype(np.float32)
    if land:
        z += land.z
    z = z.repeat(SAMPLES, 0).repeat(SAMPLES, 1)
    top = z.copy()
    if land and land.site:
        from .solids import TOP

        c = len(grid) // 2
        top[(c - 2) * 8 : (c + 3) * 8, c * 8 : (c + 1) * 8] = TOP
        top[c * 8 : (c + 2) * 8, (c - land.radius) * 8 : (c + land.radius + 1) * 8] = (
            TOP
        )
    # Avoid wrapped shadows along the opposite edge of the map.
    margin = 16
    pad = np.pad(top, margin, mode="edge")

    def at(x: int, y: int) -> Any:
        return pad[margin + y : margin + y + len(z), margin + x : margin + x + len(z)]

    sun = np.zeros_like(z)
    ambient = np.zeros_like(z)
    for i in (1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15):
        sun = np.maximum(
            sun, np.minimum(1, (at(i, -round(0.65 * i)) - z - i * 0.106) * 5)
        )
    for x, y in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        for r, w in ((1, 0.22), (2, 0.13), (4, 0.07), (7, 0.04)):
            ambient += np.clip((at(r * x, r * y) - z) * 2.8, 0, 1) * w
    value = np.maximum(0.32, 1 - 0.31 * sun - ambient * 0.65)
    return np.stack((value, z), axis=2).astype("f4")


def lightmap(cast: Any) -> Any:
    """Invalidate the light field when the level or live cover changes."""
    if getattr(cast, "lit_land", 0) is not cast.land or not np.array_equal(
        cast.lit_tiles, cast.np_grid
    ):
        cast.lit_tiles = cast.np_grid.copy()
        cast.lit_land = cast.land
        cast.radiance = bake(cast.np_grid, cast.land)
    return cast.radiance


def software(cast: Any, game: Game) -> None:
    """Reconstruct world points in a small grid for fog, flashes and occlusion."""
    p = game.player
    tile = 8
    light = lightmap(cast)
    depth = cast.cover.depth[tile // 2 :: tile, tile // 2 :: tile]
    y = np.arange(tile // 2, H, tile, dtype="f4")[None, :] - cast.horizon
    if not cast.land:
        depth = np.minimum(
            depth, np.where(y > 0, 0.5 * H * cast.zoom / np.maximum(1, y), np.inf)
        )
    sky = depth > 99
    d = np.minimum(depth, 48)
    angles = (np.arange(tile // 2, W, tile, dtype="f4") * 2 / W - 1) * cast.half
    distance = d / np.cos(angles[:, None])
    a = angles[:, None] + p.angle
    x, yw = p.x + distance * np.cos(a), p.y + distance * np.sin(a)
    z = cast.eye - y * d / (H * cast.zoom)
    i = np.clip((x * SAMPLES).astype(np.int32), 0, len(light) - 1)
    j = np.clip((yw * SAMPLES).astype(np.int32), 0, len(light) - 1)
    field = light[j, i]
    shade = (1 - field[:, :, 0]) * np.clip(1 - abs(z - field[:, :, 1]) * 2, 0, 1)
    fog = np.minimum(0.78, d * d / (390 + d * d))
    darkness = shade * (1 - fog)
    opacity = fog + darkness
    rgb = (
        np.asarray(MIST[(game.level - 1) % len(MIST)], dtype="f4")[:, None, None] * fog
    )
    rgb += np.array([4, 12, 26], dtype="f4")[:, None, None] * darkness
    lamps = sources(game, cast.land, cast.eye)
    for lx, ly, lz, energy, tint in lamps:
        if energy <= 0:
            continue
        dist = (x - lx) ** 2 + (yw - ly) ** 2 + (z - lz) ** 2
        k = np.clip(energy * 0.34 / (1 + dist) - 0.025, 0, 0.35)
        k *= 1 - opacity
        opacity += k
        rgb += np.asarray(tint[:3], dtype="f4")[:, None, None] * k
    opacity[sky] = 0
    veil = pg.Surface(depth.shape, pg.SRCALPHA)
    pg.surfarray.pixels_alpha(veil)[:] = np.minimum(255, opacity * 255)
    pg.surfarray.pixels3d(veil)[:] = np.clip(
        rgb / np.maximum(0.001, opacity), 0, 255
    ).transpose(1, 2, 0)
    full = pg.transform.smoothscale(veil, (W, H))
    # Interpolation must never push dark pixels onto the sky over a roof.
    horizon = H if cast.land else max(0, min(cast.horizon, H))
    if horizon:
        pg.surfarray.pixels_alpha(full)[:, :horizon][
            cast.cover.depth[:, :horizon] > 99
        ] = 0
    game.screen.blit(full, (0, 0))


@lru_cache(maxsize=48)
def _shade(width: int, height: int) -> pg.Surface:
    """Generate a feathered two-lobe contact patch with a darker core."""
    surf = pg.Surface((width, height), pg.SRCALPHA)
    surf.fill((3, 8, 19))
    u, v = np.linspace(-1, 1, width)[:, None], np.linspace(-1, 1, height)[None, :]
    r2 = u * u + v * v
    pg.surfarray.pixels_alpha(surf)[:] = (
        np.maximum(0, 1 - r2) ** 2 * 104 + np.exp(-r2 * 15) * 56
    )
    return surf


def footprint(screen: pg.Surface, x: int, floor: int, height: int, lift: float) -> None:
    """Soften the leader's shadow with height in the separate shoulder pass."""
    if lift >= 1 or height <= 0:
        return
    width = max(16, round(height * 0.62))
    patch = _shade(width, max(6, width // 6))
    if lift > 0:
        # Enemy draw calls may reuse this cached patch in the same frame.
        patch = patch.copy()
        patch.set_alpha(round(255 * (1 - lift)))
    screen.blit(patch, patch.get_rect(center=(x, floor)))


def shadow(
    screen: pg.Surface,
    cover: visibility.Visibility,
    mark: visibility.Mark,
    scale: float,
) -> None:
    """Composite against the ground with per-row perspective depth."""
    width = max(12, round(min(mark.unit * scale * 0.93, 580) / 8) * 8)
    height = max(6, round(width * min(0.48, 0.65 / mark.depth)))
    patch = _shade(width, height)
    box = patch.get_rect(center=(mark.x, mark.feet))
    rect = box.clip(screen.get_rect())
    if not rect:
        return
    sprite = patch.subsurface(rect.move(-box.x, -box.y)).copy()
    y = np.arange(rect.top, rect.bottom, dtype="f4") - mark.feet
    front = mark.depth - y / max(1, height) * scale * 0.94
    pg.surfarray.pixels_alpha(sprite)[cover.region(rect) < front[None, :] - 0.06] = 0
    screen.blit(sprite, rect)


def contacts(cast: Any, game: Game) -> None:
    """Draw ground contact for both skeletal actors and illustrated cutouts."""
    points = [
        (b.x, b.y, float(b.type_data.get("scale", 1)))
        for b in game.entity_manager.get_active_enemies()
    ]
    points.extend((cat.x, cat.y, 0.4) for cat in game.sector.scouts.cats)
    points.extend(
        (m.x, m.y, 0.75) for m in game.sector.squad.members.values() if m.body.alive
    )
    for x, y, scale in points:
        mark = visibility.place(game, x, y)
        if (
            mark
            and 0.42 < mark.depth < 17
            and -350 < mark.x < W + 350
            and -140 < mark.feet < H + 140
        ):
            shadow(game.screen, cast.cover, mark, scale)


@lru_cache(maxsize=1)
def _motes() -> Any:
    """Repeat a sparse cube around the viewer without touching gameplay RNG."""
    return np.random.default_rng(3423).uniform(0, 1, (4, 520)).astype("f4")


def weather(cast: Any, game: Game) -> None:
    """World-anchored sparks, rain, floating spores, snow and petals."""
    p = game.player
    t = game.sector.clock / 60
    sector = (game.level - 1) % 13
    wet = sector in (4, 8)
    ember = sector in (1, 3, 7, 11)
    soft = sector in (2, 12)
    if cast.land and cast.land.site:
        from .foundry import SOFFIT, over

        if cast.eye < SOFFIT and over(cast.land, p.x, p.y):
            return
    if ember:
        color = (255, 149, 59)
    elif sector == 12:
        color = (255, 169, 202)
    else:
        color = (212, 241, 255) if soft else (118, 215, 255)
    a, b, c, seed = _motes()
    x = (a * 14 - p.x + (0.64 if wet else 0.22) * t + 7) % 14 - 7
    y = (b * 14 - p.y + 0.16 * np.sin(t * 1.2 + seed * 58) + 7) % 14 - 7
    drift = -8 if wet else 0.98 if ember else -0.74 if soft else 0.11
    z = (c * 6 + (drift * (1 + seed * 0.25)) * t - cast.eye + 3) % 6 - 3
    ca, sa = math.cos(p.angle), math.sin(p.angle)
    d = x * ca + y * sa
    v = y * ca - x * sa
    idx = np.flatnonzero((d > 0.68) & (np.abs(v) < d * math.tan(cast.half)))
    ratio = v[idx] / d[idx]
    unit = H * visibility.magnification(cast.half) / d[idx]
    px = (
        W
        * 0.5
        * (
            1
            + (
                ratio / math.tan(cast.half)
                if cast.world
                else np.arctan(ratio) / cast.half
            )
        )
    )
    py = cast.horizon - z[idx] * unit
    for n in np.flatnonzero((px > 6) & (px < W - 6) & (py > 18) & (py < H - 18)):
        j = idx[n]
        u, w = int(px[n]), int(py[n])
        if cast.cover.depth[u, w] < d[j]:
            continue
        size = 1 + int(min(2, unit[n] * 0.0038) * seed[j]) if soft or ember else 1
        opacity = int(80 + 100 * seed[j])
        length = 12 if wet else size
        if not (
            cast.cover.depth[u - size : u + size + 1, w - size : w + length + 1] >= d[j]
        ).all():
            continue
        flake = _particle(color, size, length, opacity // 32)
        game.screen.blit(flake, (u - size, w - size), special_flags=pg.BLEND_RGB_ADD)


@lru_cache(maxsize=64)
def _particle(
    color: tuple[int, int, int], r: int, length: int, power: int
) -> pg.Surface:
    """Small additive streaks stay legible against dark materials."""
    dot = pg.Surface((2 * r + 1, r + length + 1))
    tint = tuple(round(c * power * 0.105) for c in color)
    if length > r:
        pg.draw.aaline(dot, tuple(k // 2 for k in tint), (r + 1, 0), (0, length))
    else:
        pg.draw.circle(dot, tint, (r, r), r)
    return dot


def haze(sky: pg.Surface, level: int) -> pg.Surface:
    """Fade a reflected sky strip into this sector's atmospheric colour."""
    from .breach import SKY_HEIGHT

    image = pg.transform.flip(
        sky.subsurface((0, SKY_HEIGHT - 144, sky.get_width(), 144)), False, True
    )
    mist = np.asarray(MIST[(level - 1) % 13], dtype="f4")
    alpha = np.linspace(0, 1, 144, dtype="f4")[None, :, None]
    color = pg.surfarray.pixels3d(image)
    color[:] = color * (1 - alpha) ** 2 + mist * (2 * alpha - alpha**2)
    return image


def materials(panel: pg.Surface, deck: pg.Surface) -> tuple[Any, Any]:
    """Cache thirteen directional shades for wall and ground texels."""

    def shades(texture: pg.Surface) -> Any:
        layers = []
        for shade in range(48, 256, 16):
            layer = texture.copy()
            layer.fill(
                (shade, shade, min(255, shade + 22)), special_flags=pg.BLEND_RGB_MULT
            )
            layers.append(pg.surfarray.array2d(layer))
        return np.stack(layers).view(np.uint32)

    return shades(panel), shades(deck)
