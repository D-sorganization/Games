"""Indexed terrain materials and perspective rasterization for Breach."""

from __future__ import annotations

import logging
import math
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pygame as pg

from .constants import SCREEN_HEIGHT as H
from .constants import SCREEN_WIDTH as W
from .illumination import MIST, lightmap

LOG = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def device() -> Any:
    """Share one offscreen context across levels. SDL owns the window."""
    if (
        os.environ.get("FF_SOFTWARE") == "1"
        or os.getenv("LIBGL_ALWAYS_SOFTWARE") == "1"
    ):
        return None
    try:
        import moderngl as gl
    except ImportError:
        return None
    try:
        if sys.platform.startswith("linux"):
            create: Any = gl.create_standalone_context
            return create(backend="egl")
        return gl.create_standalone_context()
    # glcontext's native EGL loader raises plain Exception on driver failure.
    except Exception as exc:
        LOG.warning("Using software terrain: %s", exc)
        return None


class Geometry:
    """Build triangle lists with per-face UVs and texture array layers."""

    def __init__(self) -> None:
        self.vertices: list[tuple[float, ...]] = []

    def face(self, layer: int, corners: list[Any], u: float = 1, v: float = 1) -> None:
        """Tessellate a quad, preserving seams at material boundaries."""
        uv = [(0, 0), (u, 0), (u, v), (0, v)]
        for i in (0, 1, 2, 2, 3, 0):
            self.vertices.append((*corners[i], *uv[i], layer))

    def slab(
        self, layer: int, x: float, y: float, z: float, w: float, d: float, h: float
    ) -> None:
        """Emit a box including its soffit, so it can be seen from below."""
        base = [(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)]
        top = [(a, b, z + h) for a, b, _ in base]
        self.face(layer, base, w, d)
        self.face(layer, top, w, d)
        for i in range(4):
            self.face(
                layer,
                [top[i - 1], top[i], base[i], base[i - 1]],
                d if i % 2 == 0 else w,
                h,
            )


def mesh(arena: Any, grid: Any = None) -> Any:
    """Close every exposed edge of the height map, including perimeter walls."""
    geo = Geometry()
    land = arena.terrain
    if grid is None:
        grid = arena.grid
    heights = land.z + np.asarray(grid, dtype=bool)
    for y, row in enumerate(grid):
        for x, wall in enumerate(row):
            z = heights[y, x]
            if wall:
                layer = 0
            elif land.deck[y, x]:
                layer = 5
            else:
                layer = 2 + land.index if land.pits[y, x] else 1
            if (x, y) in land.crates:
                layer = 9
            if (
                land.site
                and abs(x - arena.size // 2) == land.radius
                and -6 <= y - arena.size // 2 < 2
            ):
                layer = 8
            corners = [(x, y, z), (x + 1, y, z), (x + 1, y + 1, z), (x, y + 1, z)]
            geo.face(layer, corners)
            for i, (a, b) in enumerate(
                ((x - 1, y), (x, y - 1), (x + 1, y), (x, y + 1))
            ):
                if not (0 <= a < arena.size and 0 <= b < arena.size):
                    continue
                low = heights[b, a]
                if low >= z:
                    continue
                left, right = corners[i - 1], corners[i]
                geo.face(
                    layer if layer in (8, 9) else 0,
                    [left, right, (*right[:2], low), (*left[:2], low)],
                    1,
                    z - low,
                )
    if land.site:
        from .foundry import structures

        structures(geo, land)
    geo.vertices.extend([(x, y, 0, 0, 0, 10) for x, y in [(-1, -1), (3, -1), (-1, 3)]])
    return np.asarray(geo.vertices, dtype="f4")


def lights(game: Any, land: Any) -> tuple[Any, Any]:
    """Upload a single palette for actors, projectiles and scenery."""
    from .illumination import sources

    lamps = np.zeros((4, 4), dtype="f4")
    tints = np.zeros_like(lamps)
    for i, (x, y, z, k, hue) in enumerate(sources(game, land, land.eye(game.player))):
        lamps[i] = (x, y, z, k)
        tints[i, :3] = hue[:3]
    return lamps, tints / 255.0


class World:
    """GPU world pass with linear eye depth for sprite and effect compositing."""

    def __init__(
        self,
        ctx: Any,
        cast: Any,
        panel: pg.Surface,
        deck: pg.Surface,
        *,
        models: bool = True,
    ):
        from .models import Cast
        from .relief import tiles

        self.buffers: tuple[Any, ...] = ()
        self.slow = 0
        self.ctx = ctx
        ctx.gc_mode = "auto"
        root = Path(__file__).resolve().parents[1] / "assets"
        self.actors = Cast(ctx, root) if models else None
        self.shader = ctx.program(
            vertex_shader=(root / "scene.vert").read_text(),
            fragment_shader=(root / "scene.frag").read_text(),
        )
        data = pg.image.tobytes(panel, "RGBA") + pg.image.tobytes(deck, "RGBA")
        for tile in tiles():
            surface = pg.Surface((256, 256), depth=32)
            pg.surfarray.blit_array(surface, tile)
            data += pg.image.tobytes(surface, "RGBA")
        from .breach import art

        atlas = art("foundry")
        n = atlas.get_width() // 2
        for i in range(4):
            cell = atlas.subsurface((i % 2) * n + 3, (i // 2) * n + 3, n - 6, n - 6)
            data += pg.image.tobytes(pg.transform.smoothscale(cell, (256, 256)), "RGBA")
        self.atlas = ctx.texture_array((256, 256, 10), 4, data)
        self.atlas.build_mipmaps()
        self.atlas.anisotropy = 4
        self.background = ctx.texture(
            cast.sky.get_size(), 3, pg.image.tobytes(cast.sky, "RGB")
        )
        self.background.repeat_y = False
        self.shader["sky"].value = 1
        self.shader["shadowMap"].value = 2
        self.shader["mapSize"].value = float(len(cast.np_grid))
        field = lightmap(cast)
        self.occlusion = ctx.texture(field.shape[:2], 2, field, dtype="f4")
        self.occlusion.repeat_x = self.occlusion.repeat_y = False
        self.tiles = cast.np_grid.copy()
        self.vbo = ctx.buffer(mesh(cast.game_map, self.tiles))
        self.batch = ctx.vertex_array(self.shader, [(self.vbo, "3f 3f", "pos", "tex")])
        self.scale = 0

    def resize(self, scale: int) -> None:
        """Resize the world buffers independently of the HUD."""
        if self.scale == scale:
            return
        self.scale = scale
        size = W // scale, H // scale
        color = self.ctx.texture(size, 4)
        depth = self.ctx.texture(size, 1, dtype="f4")
        test = self.ctx.depth_renderbuffer(size)
        self.frame = self.ctx.framebuffer([color, depth], test)
        # Bind the replacement before releasing the active framebuffer.
        self.frame.use()
        for item in self.buffers:
            item.release()
        self.buffers = (self.frame, color, depth, test)
        self.layer = pg.Surface(size, depth=32)
        if self.actors is not None:
            self.raw = bytearray(size[0] * size[1] * 4)
            self.hands = pg.image.frombuffer(self.raw, size, "BGRA")
            self.overlay = pg.Surface((W, H), pg.SRCALPHA, 32, self.hands.get_masks())
        raw = bytearray(size[0] * size[1] * 4)
        self.depth = np.frombuffer(raw, dtype="f4").reshape(size[::-1])
        self.small = pg.image.frombuffer(raw, size, "RGBA")
        self.full = pg.Surface((W, H), pg.SRCALPHA, 32, self.small.get_masks())
        self.linear = pg.surfarray.pixels2d(self.full).view("f4")

    def draw(self, cast: Any, game: Any) -> None:
        """Transform world-space triangles, then transfer colour and depth."""
        p = game.player
        from time import perf_counter

        start = perf_counter()
        self.resize(max(cast.render_scale, 2 if self.slow >= 12 else 1))
        if not np.array_equal(self.tiles, cast.np_grid):
            self.tiles = cast.np_grid.copy()
            data = mesh(cast.game_map, self.tiles)
            self.occlusion.write(lightmap(cast))
            self.vbo.orphan(data.nbytes)
            self.vbo.write(data)
            self.batch.vertices = len(data)
        self.frame.use()
        self.frame.clear()
        self.ctx.enable(self.ctx.DEPTH_TEST)
        self.shader["eye"].value = (p.x, p.y, cast.eye)
        self.shader["view"].value = (
            math.cos(p.angle),
            math.sin(p.angle),
            1 / math.tan(cast.half),
            2 * cast.zoom,
        )
        self.shader["shift"].value = 2 * cast.horizon / H - 1
        self.shader["biome"].value = cast.land.index
        self.shader["time"].value = cast.land.clock / 60
        lamps, tints = lights(game, cast.land)
        self.shader["lamps"].write(lamps)
        self.shader["tints"].write(tints)
        self.shader["heading"].value = p.angle / math.tau
        self.shader["mist"].value = tuple(c / 255 for c in MIST[(game.level - 1) % 13])
        self.occlusion.use(2)
        self.background.use(1)
        self.atlas.use()
        self.batch.render()
        if self.actors is not None:
            self.actors.draw(self, game)
        self.frame.read_into(self.layer.get_view("0"), components=4)
        self.frame.read_into(self.depth, components=1, attachment=1, dtype="f4")
        if self.scale == 1:
            game.screen.blit(self.layer, (0, 0))
            cast.cover.depth = self.depth.T
            # Ignore isolated shader warmup spikes and preserve manual F9 changes.
            self.slow = max(
                0, self.slow + (1 if perf_counter() - start > 0.016 else -1)
            )
        else:
            pg.transform.scale(self.layer, (W, H), game.screen)
            pg.transform.scale(self.small, (W, H), self.full)
            cast.cover.depth = self.linear
