"""Breach edition. Share the campaign, DDA, minimap and projectile projection."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import pygame as pg

from games.shared.raycaster import Raycaster
from games.shared.raycaster_rendering import collect_visible_runs

from . import constants as cfg

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .player import Player

WIDTH, HEIGHT = cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT
TILE = 256
SKY_WIDTH = WIDTH * 2
SKY_HEIGHT = HEIGHT + 90
SPECIMENS = {
    "raider": 1,
    "sniper": 1,
    "minigunner": 1,
    "ghost": 2,
    "ball": 2,
    "demon": 3,
    "boss": 3,
    "baby_zombie": 4,
    "mutant_baby": 4,
    "dinosaur": 4,
    "cyber_demon": 5,
    "ice_zombie": 5,
    "beast": 5,
}
MODELS = {
    "pistol": 0,
    "rifle": 1,
    "shotgun": 1,
    "minigun": 2,
    "rocket": 2,
    "flamethrower": 2,
}


@lru_cache(maxsize=5)
def art(name: str) -> pg.Surface:
    """Load each bundled atlas once after display initialization."""
    root = Path(__file__).resolve().parents[1]
    return pg.image.load(root / "assets" / "breach" / f"{name}.png").convert_alpha()


@lru_cache(maxsize=16)
def model(sheet: str, index: int) -> pg.Surface:
    """Extract a single cell of a two-row atlas."""
    atlas = art(sheet)
    columns = 3 if sheet == "enemies" else 2
    width, height = atlas.get_width() // columns, atlas.get_height() // 2
    left = index % columns * width
    top = index // columns * height
    if sheet == "titans":
        split = round(atlas.get_height() * 0.45)
        y0, y1 = (0, split) if index < 2 else (split, atlas.get_height())
        return atlas.subsurface(left, y0, width, y1 - y0).copy()
    if sheet in ("guns", "implements"):
        return pg.transform.smoothscale(
            atlas.subsurface(left, top, width, height), (650, 350)
        )
    if not top:
        height = 463
    else:
        top, height = 463, 561
    region = atlas.subsurface(left, top, width, height)
    return pg.transform.smoothscale(region, (460, 460))


@lru_cache(maxsize=1)
def materials() -> tuple[Any, Any]:
    """Bake distance shading into 32-bit texture banks outside the frame loop."""
    panel = pg.transform.smoothscale(art("wall"), (TILE, TILE)).convert()
    deck = pg.Surface((TILE, TILE))
    deck.fill("#263447")
    for inset, color, width in [
        (0, "#080e1c", 5),
        (6, "#496079", 2),
        (16, "#152338", 3),
    ]:
        pg.draw.rect(
            deck, color, (inset, inset, TILE - 2 * inset, TILE - 2 * inset), width
        )
    for x in (27, 209):
        pg.draw.rect(deck, "#61c2d2", (x, 29, 20, 5))
        pg.draw.rect(deck, "#57758a", (x, 222, 20, 5))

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


class Breach(Raycaster):
    """Render a perspective deck and shaded panels using the original wall hits."""

    def draw(self, game: Game, offset: float) -> None:
        player = game.player
        if player is None:
            raise ValueError("Breach requires an active player")
        self.minimap_size = 132
        self.minimap_scale = self.minimap_size / self.map_size
        self._update_map_cache_if_needed()
        self.update_cache()
        self.horizon = HEIGHT // 2 + int(player.pitch + offset)
        self.zoom = 2 if player.zoomed else 1
        self.half = self.config.HALF_FOV / self.zoom
        self._landscape(game.screen, player)
        self._panels(game.screen, player)
        self._specimens(game)
        self.view_surface.fill((0, 0, 0, 0))
        items = [
            bot for bot in game.bots if bot.type_data.get("visual_style") == "item"
        ]
        if not items and not game.projectiles:
            return
        self._render_sprites(player, items, game.projectiles, [], self.half, offset)
        self._blit_view_to_screen(game.screen)

    def _landscape(self, screen: pg.Surface, player: Player) -> None:
        if not hasattr(self, "sky"):
            half = pg.transform.smoothscale(
                art("sky"), (SKY_WIDTH, SKY_HEIGHT)
            ).convert()
            self.sky = pg.Surface((SKY_WIDTH * 2, SKY_HEIGHT))
            self.sky.blit(half, (0, 0))
            self.sky.blit(pg.transform.flip(half, True, False), (SKY_WIDTH, 0))
        screen.fill("#08142b")
        shift = int(player.angle % math.tau / math.tau * self.sky.get_width())
        for x in (-shift, self.sky.get_width() - shift):
            screen.blit(self.sky, (x, self.horizon - SKY_HEIGHT))
        depth = HEIGHT - max(0, self.horizon)
        if depth <= 0:
            return
        # Sample the floor in world space at half vertical resolution.
        rays = self.deltas_zoomed if player.zoomed else self.deltas
        rows = np.arange(max(1, 1 - self.horizon), HEIGHT - self.horizon + 1, 2)
        dist = HEIGHT * self.zoom * 0.5 / rows
        forward = dist.astype(np.float32)[None, :] / np.cos(rays[:, None]).astype(
            np.float32
        )
        angles = (player.angle + rays[:, None]).astype(np.float32)
        u = ((player.x + forward * np.cos(angles)) * TILE).astype(np.int32) & (TILE - 1)
        v = ((player.y + forward * np.sin(angles)) * TILE).astype(np.int32) & (TILE - 1)
        light = np.clip(12 - dist, 0, 12).astype(int)
        addresses = (light.astype(np.int32) * TILE + u) * TILE + v
        pixels = materials()[1].ravel()[addresses]
        surface = pg.Surface(pixels.shape, depth=32)
        pg.surfarray.blit_array(surface, pixels)
        screen.blit(pg.transform.scale(surface, (WIDTH, depth)), (0, HEIGHT - depth))

    def _panels(self, screen: pg.Surface, player: Player) -> None:
        distances, _, hits, side, correction = self._calculate_rays(player)
        self.z_buffer = distances
        heights = HEIGHT * self.zoom / np.maximum(0.01, distances * correction)
        span = int(heights.max() / 2) + 1
        top, bottom = max(0, self.horizon - span), min(HEIGHT, self.horizon + span)
        if bottom <= top:
            return
        # Pack each lit column contiguously and gather once, without sparse
        # coordinate lists or an extra full-frame alpha compositing pass.
        rows = np.arange(top, bottom, dtype=np.float32) - self.horizon
        vertical = (
            rows[None, :] * (TILE / heights.astype(np.float32))[:, None] + TILE / 2
        )
        valid = (vertical >= 0) & (vertical < TILE)
        light = np.clip(12 - distances * 0.45 - side * 3, 0, 12).astype(np.int32)
        u = np.clip(hits * TILE, 0, TILE - 1).astype(np.int32)
        offsets = ((light * TILE + u) * TILE)[:, None] + vertical.astype(np.int32)
        colors = np.take(materials()[0], offsets, mode="clip")
        if self.render_scale == 1:
            pixels = pg.surfarray.pixels2d(screen)
            np.copyto(pixels[:, top:bottom], colors, where=valid)
            del pixels
            return
        self.view_surface.fill((0, 0, 0, 0))
        pixels = pg.surfarray.pixels2d(self.view_surface)
        pixels[:, top:bottom] = np.where(valid, colors | np.uint32(0xFF000000), 0)
        del pixels
        self._blit_view_to_screen(screen)

    def _specimens(self, game: Game) -> None:
        player = game.player
        targets = game.entity_manager.get_active_enemies()
        for bot in sorted(
            targets,
            key=lambda b: math.hypot(b.x - player.x, b.y - player.y),
            reverse=True,
        ):
            dx, dy = bot.x - player.x, bot.y - player.y
            angle = math.remainder(math.atan2(dy, dx) - player.angle, math.tau)
            if abs(angle) > self.half + 0.5:
                continue
            dist = max(0.1, math.hypot(dx, dy))
            center = int(WIDTH / 2 * (1 + angle / self.half))
            self._monster(game.screen, bot, (dist, center))

    def _monster(
        self, screen: pg.Surface, bot: Bot, projection: tuple[float, int]
    ) -> None:
        dist, center = projection
        unit = HEIGHT * self.zoom / dist
        size = max(1, min(1000, int(unit * float(bot.type_data.get("scale", 1)))))
        left = center - size // 2
        runs, _ = collect_visible_runs(
            max(0, left // self.render_scale),
            min(self.num_rays, (left + size) // self.render_scale + 1),
            dist,
            self.z_buffer,
        )
        if not runs:
            return
        if bot.variant >= 0:
            frame = model("titans", bot.variant)
        elif bot.enemy_type in ("raider", "sniper", "minigunner"):
            frame = model("titans", 3)
        else:
            frame = model("enemies", SPECIMENS.get(bot.enemy_type, 0))
        sprite = pg.transform.smoothscale(frame, (size, size))
        if bot.gel or bot.burning:
            color = (70, 255, 30) if bot.gel else (255, 101, 6)
            sprite.fill(
                (color[0] // 2, color[1] // 2, 0), special_flags=pg.BLEND_RGB_ADD
            )
            for i in range(9):
                x = int(size * (0.5 + 0.26 * math.sin(i * 3.5)))
                y = int(size * (0.15 + ((i * 13 + bot.gel + bot.burning) % 70) / 100))
                pg.draw.circle(sprite, color, (x, y), max(1, size // 28))
        elif bot.frozen or bot.pain_timer or bot.shoot_animation:
            tint = (10, 90, 170) if bot.frozen else (125, 35, 15)
            sprite.fill(tint, special_flags=pg.BLEND_RGB_ADD)
        feet = self.horizon + int(
            unit * 0.49 + math.sin(bot.walk_animation) * size * 0.025
        )
        for start, end in runs:
            x = max(left, start * self.render_scale)
            screen.blit(
                sprite,
                (x, feet - size),
                (x - left, 0, end * self.render_scale - x, size),
            )
