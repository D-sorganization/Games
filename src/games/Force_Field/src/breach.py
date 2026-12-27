"""Breach edition. Share the campaign, DDA, minimap and projectile projection."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
import pygame as pg

from games.shared.bot_renderer import BotRenderer
from games.shared.raycaster import Raycaster

from . import constants as cfg
from . import firelight, illumination, visibility
from .edition import Edition, uses_models

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .player import Player

WIDTH, HEIGHT = cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT
TILE = 256
SKY_WIDTH = WIDTH * 2
SKY_HEIGHT = HEIGHT + 90
SKY_BAND = 464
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


@lru_cache(maxsize=12)
def art(name: str) -> pg.Surface:
    """Load each bundled atlas once after display initialization."""
    root = Path(__file__).resolve().parents[1]
    return pg.image.load(root / "assets" / "breach" / f"{name}.png").convert_alpha()


@lru_cache(maxsize=4)
def artifact(name: str) -> pg.Surface:
    """Select the requested enemy or weapon from the two-row atlas."""
    sheet = art("menagerie")
    w = sheet.get_width() // 2
    row, col = divmod(("shardback", "manta", "magnet", "prism").index(name), 2)
    return sheet.subsurface(col * w, row * w, w, w)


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


def atlas_cell(sheet: str, index: int, columns: int) -> pg.Surface:
    if not 0 <= index < 4 * columns:
        raise ValueError("Invalid environment tile")
    atlas = art(sheet)
    width, height = atlas.get_size()
    x = round(index % columns * width / columns)
    y = round(index // columns * height / 4)
    return atlas.subsurface(x + 3, y + 3, width // columns - 6, height // 4 - 6)


def environment(level: int) -> tuple[pg.Surface, pg.Surface, pg.Surface]:
    """Thirteen base locations, with seeded architecture and lighting beyond."""
    if level < 1:
        raise ValueError("Sector numbering starts at one")
    lap, zone = divmod(level - 1, 13)
    if zone:
        group, row = divmod(zone - 1, 4)
        sky = atlas_cell(f"realm{group}", row, 1)
    else:
        sky = art("sky")
    wall = (zone + 5 * lap) % 13
    panel = atlas_cell("realm3", wall - 1, 4) if wall else art("wall")
    index = (2, 0, 3, 1, 2, 0, 2, 1, 0, 3, 0, 2, 3)[zone]
    deck = atlas_cell("realm3", 12 + (index + lap) % 4, 4)
    panel = pg.transform.smoothscale(panel, (TILE, TILE)).convert()
    deck = pg.transform.smoothscale(deck, (TILE, TILE)).convert()
    tint = pg.transform.average_color(panel)
    deck.fill(
        tuple(min(185, 75 + c // 2) for c in tint[:3]), special_flags=pg.BLEND_RGB_MULT
    )
    half = pg.Surface((SKY_WIDTH, SKY_HEIGHT))
    height = SKY_BAND if zone else SKY_HEIGHT
    strip = pg.transform.smoothscale(sky, (SKY_WIDTH, height))
    if zone:
        half.blit(
            pg.transform.scale(
                strip.subsurface(0, 0, SKY_WIDTH, 2), (SKY_WIDTH, SKY_HEIGHT - height)
            ),
            (0, 0),
        )
    half.blit(strip, (0, SKY_HEIGHT - height))
    if lap:
        # Additional sectors combine a new facade with a distinct sky grade.
        grade = tuple(176 + (lap * step + zone * 19) % 80 for step in (13, 43, 67))
        half.fill(grade, special_flags=pg.BLEND_RGB_MULT)
        panel.fill(grade, special_flags=pg.BLEND_RGB_MULT)
        for i in range(1 + lap % 7):
            x = (level * 373 + i * 697) % SKY_WIDTH
            y = SKY_HEIGHT - 230 - (level * 17 + i * 37) % 104
            pg.draw.circle(half, grade, (x, y), 4 + (level + i) % 13)
            pg.draw.circle(half, "#243448", (x + 3, y - 2), 3 + (level + i) % 13)
    sky = pg.Surface((2 * SKY_WIDTH, SKY_HEIGHT))
    sky.blit(half, (0, 0))
    sky.blit(pg.transform.flip(half, True, False), (SKY_WIDTH, 0))
    return sky, panel, deck


class Breach(Raycaster):
    """Render a perspective deck and shaded panels using the original wall hits."""

    world: Any = None
    wall_top: Any

    def set_render_scale(self, scale: int) -> None:
        """Let F11 restore full resolution after sustained slow frames."""
        super().set_render_scale(scale)
        self.slow = 0
        if self.world is not None:
            self.world.slow = 0

    def draw(self, game: Game, offset: float) -> None:
        player = game.player
        if player is None:
            raise ValueError("Breach requires an active player")
        self.minimap_size = 132
        self.minimap_scale = self.minimap_size / self.map_size
        self._update_map_cache_if_needed()
        self.update_cache()
        self.horizon = HEIGHT // 2 + int(player.pitch + offset)
        degrees = 60 if game.third_person else game.input_manager.fov
        fov = math.radians(degrees)
        if self.config.FOV != fov:
            from dataclasses import replace

            self.config = replace(self.config, FOV=fov, HALF_FOV=fov / 2)
            self._update_ray_angles()
        self.half = self.config.HALF_FOV / (2 if player.zoomed else 1)
        self.zoom = visibility.magnification(self.half)
        from . import relief
        from .terrain import Terrain

        land = getattr(game.game_map, "terrain", None)
        self.land = land if game.enhanced and isinstance(land, Terrain) else None
        self.eye = self.land.eye(player) if self.land else 0.5
        key = (game.level, game.edition, game.gpu_scenery)
        if getattr(self, "sector_number", None) != key:
            self.sky, panel, deck = environment(game.level)
            from .world import World, device

            self.world = None
            if (
                game.gpu_scenery
                and getattr(game.game_map, "terrain", None)
                and device()
            ):
                import moderngl as gl

                try:
                    self.world = World(
                        device(),
                        self,
                        panel,
                        deck,
                        models=game.edition is Edition.BREACH,
                    )
                except (gl.Error, OSError, RuntimeError) as exc:
                    import logging

                    logging.warning("GPU initialization failed: %s", exc)
            if not self.world:
                self.wall_bank, self.deck_bank = illumination.materials(panel, deck)
                self.haze = illumination.haze(self.sky, game.level)
            self.sector_number = key
        if not self.world or not self.land:
            self._landscape(game.screen, player)
        if self.land:
            if not hasattr(self, "cover"):
                self.cover = visibility.Visibility()
            if self.world:
                self.world.draw(self, game)
            else:
                relief.draw(self, game.screen, player)
        else:
            self._panels(game.screen, player)
        if not (self.world and self.land):
            illumination.software(self, game)
        illumination.contacts(self, game)
        if not uses_models(self):
            self._specimens(game)
        illumination.weather(self, game)
        firelight.draw(self, game)

    def _landscape(self, screen: pg.Surface, player: Player) -> None:
        screen.fill("#08142b")
        shift = int(player.angle % math.tau / math.tau * self.sky.get_width())
        for x in (-shift, self.sky.get_width() - shift):
            screen.blit(self.sky, (x, self.horizon - SKY_HEIGHT))
        if self.land:
            # Reflected haze connects the sky and the far perimeter below eye level.
            if self.horizon < HEIGHT:
                for x in (-shift, self.sky.get_width() - shift):
                    screen.blit(self.haze, (x, self.horizon))
            return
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
        pixels = self.deck_bank.ravel()[addresses]
        surface = pg.Surface(pixels.shape, depth=32)
        pg.surfarray.blit_array(surface, pixels)
        screen.blit(pg.transform.scale(surface, (WIDTH, depth)), (0, HEIGHT - depth))

    def _panels(self, screen: pg.Surface, player: Player) -> None:
        distances, _, hits, side, correction = self._calculate_rays(player)
        self.z_buffer = distances
        heights = HEIGHT * self.zoom / np.maximum(0.01, distances * correction)
        if not hasattr(self, "cover"):
            self.cover = visibility.Visibility()
        self.cover.walls(distances * correction, heights, self.horizon)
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
        colors = np.take(self.wall_bank, offsets, mode="clip")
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

    def above(self, x: float, y: float) -> float:
        return self.eye - self.land.floor(x, y) if self.land else 0.5

    def _specimens(self, game: Game) -> None:
        actors = []
        for bot in game.entity_manager.get_active_enemies():
            pos = visibility.project(
                game.player, bot.x, bot.y, self.half, bool(self.world)
            )
            if pos:
                actors.append((pos, bot))
        for pos, bot in sorted(actors, key=lambda pair: -pair[0].depth):
            if game.animated_sprites or game.edition is Edition.BREACH:
                from . import turntable

                turntable.draw(game, bot, pos)
            else:
                self._monster(game, bot, pos)

    def _monster(self, game: Game, bot: Bot, pos: visibility.Projection) -> None:
        scale = float(bot.type_data.get("scale", 1))
        size = max(1, min(1000, round(pos.unit * scale)))
        # Cap the foot offset together with the image, even at contact range.
        feet = self.horizon + round(
            min(pos.unit, 1000) * self.above(bot.x, bot.y)
            + math.sin(bot.walk_animation) * size * 0.025
        )
        modern = game.enhanced or bot.enemy_type in ("shardback", "manta")
        pad = 0 if modern else max(4, size // 5)
        bounds = pg.Rect(pos.x - size // 2, feet - size, size, size).inflate(
            2 * pad, 2 * pad
        )
        if bot.enemy_type == "manta":
            bounds.y -= round((0.15 + 0.07 * math.sin(bot.orbit * 0.1)) * size)
        if not self.cover.visible(bounds, pos.depth):
            return
        if modern:
            sprite = self._specimen_frame(bot, size)
        else:
            sprite = pg.Surface(bounds.size, pg.SRCALPHA)
            BotRenderer.render_sprite(sprite, bot, pad, pad, size, self.config)
            shade = int(255 * max(0.2, 1 - pos.depth / 50))
            sprite.fill((shade,) * 3, special_flags=pg.BLEND_RGB_MULT)
            if bot.frozen:
                sprite.fill((150, 200, 255), special_flags=pg.BLEND_RGB_MULT)
        if bot.saturated and size > 6:
            sprite.fill((5, 74, 0), special_flags=pg.BLEND_RGB_ADD)
            for i in range(16):
                x = pad + round(size * (0.5 + 0.31 * math.sin(i * 8)))
                y = pad + round(size * (0.19 + ((i * 91 - bot.gel) % 260) / 475))
                if sprite.get_at((x, y)).a < 150:
                    continue
                r = max(1, size // (40 + i % 4 * 8))
                v = y + (3 + i % 5) * r
                pg.draw.line(sprite, "#82c916", (x, y), (x, v), r)
                for cy in (y, v):
                    pg.draw.circle(sprite, "#449825", (x, cy), r + 1)
                    pg.draw.circle(sprite, "#a7ef16", (x, cy), r)
                    pg.draw.circle(
                        sprite, "#f6ffbb", (x - r // 3, cy - r // 3), max(1, r // 3)
                    )
        self.cover.actor(game.screen, sprite, bounds, pos.depth)

    @staticmethod
    def _specimen_frame(bot: Bot, size: int) -> pg.Surface:
        if bot.enemy_type in ("shardback", "manta"):
            frame = artifact(bot.enemy_type)
        elif bot.variant >= 0:
            frame = model("titans", bot.variant)
        elif bot.enemy_type in ("raider", "sniper", "minigunner"):
            frame = model("titans", 3)
        else:
            frame = model("enemies", SPECIMENS.get(bot.enemy_type, 0))
        sprite = pg.transform.smoothscale(frame, (size, size))
        if not bot.saturated and (bot.gel or bot.burning):
            color = (70, 255, 30) if bot.gel else (255, 101, 6)
            sprite.fill(
                (color[0] // 2, color[1] // 2, 0), special_flags=pg.BLEND_RGB_ADD
            )
            for i in range(9):
                x = int(size * (0.5 + 0.26 * math.sin(i * 3.5)))
                y = int(size * (0.15 + ((i * 13 + bot.gel + bot.burning) % 70) / 100))
                pg.draw.circle(sprite, color, (x, y), max(1, size // 28))
        elif bot.frozen or bot.pain_timer:
            tint = (10, 90, 170) if bot.frozen else (125, 35, 15)
            sprite.fill(tint, special_flags=pg.BLEND_RGB_ADD)
        return sprite
