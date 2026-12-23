"""Boozer's cloud lifetime, exposure, detonation and visor effects."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from games.shared import constants as cfg
from games.shared.utils import has_line_of_sight

if TYPE_CHECKING:
    from .game import Game


@dataclass
class Cloud:
    x: float
    y: float
    ticks: int = 360

    def covers(self, game: Game, x: float, y: float, radius: float) -> bool:
        return math.hypot(self.x - x, self.y - y) < radius and has_line_of_sight(
            self.x, self.y, x, y, game.game_map
        )


@lru_cache(maxsize=1)
def companion() -> pg.Surface:
    from .breach import art

    return pg.transform.smoothscale(art("boozer"), (675, 380))


@lru_cache(maxsize=1)
def haze() -> pg.Surface:
    puff = pg.Surface((220, 220), pg.SRCALPHA)
    for r in range(110, 0, -2):
        pg.draw.circle(
            puff, (172, 220, 52, int(75 * (1 - r / 110) ** 1.6)), (110, 110), r
        )
    return puff


class Gas:
    def __init__(self) -> None:
        self.clouds: list[Cloud] = []
        self.dizzy = 0
        self.flash = 0
        self.pulse = 0

    def release(self, game: Game) -> None:
        p = game.player
        x, y = p.x, p.y
        for _ in range(10):
            a = x + 0.25 * math.cos(p.angle)
            b = y + 0.25 * math.sin(p.angle)
            if game.game_map.is_wall(a, b):
                break
            x, y = a, b
        self.clouds.append(Cloud(x, y))
        self.clouds = self.clouds[-5:]
        game.sound_manager.play_sound("poot")

    def ignite(self, game: Game) -> None:
        if not self.clouds:
            return
        if not game.player.shield_active:
            raise ValueError("Raise the field before ignition")
        self.flash = 28
        game.screen_shake = 12
        game.sound_manager.play_sound("boom_real")
        for bot in game.entity_manager.get_active_enemies():
            if any(c.covers(game, bot.x, bot.y, 9) for c in self.clouds):
                game.combat_system.hazard_hit(bot, 520)
        self.clouds.clear()
        self.dizzy = 0

    def tick(self, game: Game) -> None:
        self.flash = max(0, self.flash - 1)
        self.dizzy = max(0, self.dizzy - 1)
        if not self.clouds:
            return
        self.pulse = (self.pulse + 1) % 84
        p = game.player
        for cloud in self.clouds:
            cloud.ticks -= 1
        self.clouds = [c for c in self.clouds if c.ticks > 0]
        if not p.shield_active and any(
            c.covers(game, p.x, p.y, 5) for c in self.clouds
        ):
            self.dizzy = 45
            if self.pulse in (1, 43):
                p.take_damage(3)
            if self.pulse == 1:
                game.sound_manager.play_sound("cough")
        if self.pulse in (1, 22, 43, 64):
            for bot in game.entity_manager.get_active_enemies():
                if any(c.covers(game, bot.x, bot.y, 5) for c in self.clouds):
                    game.combat_system.hazard_hit(bot, 13)

    def draw(self, game: Game) -> None:
        if not (self.dizzy or self.clouds or self.flash):
            return
        from .breach_ui import label

        screen, p = game.screen, game.player
        w, h = screen.get_size()
        if self.flash:
            layer = pg.Surface((w, h), pg.SRCALPHA)
            layer.fill((255, 118, 23, self.flash * 5))
            screen.blit(layer, (0, 0))
            for i in range(32):
                dist = (29 - self.flash) * (12 + i % 7)
                pg.draw.circle(
                    screen,
                    (255, 185, 47),
                    (
                        int(w / 2 + dist * math.cos(i * 2)),
                        int(h / 2 + dist * math.sin(i * 2)),
                    ),
                    self.flash,
                )
        for c in self.clouds:
            if not c.covers(game, p.x, p.y, 35):
                continue
            a = math.remainder(math.atan2(c.y - p.y, c.x - p.x) - p.angle, math.tau)
            if abs(a) > cfg.HALF_FOV + 0.35:
                continue
            size = min(420, int(1050 / max(0.5, math.hypot(c.x - p.x, c.y - p.y))))
            x = w / 2 * (1 + a / cfg.HALF_FOV)
            puff = pg.transform.scale(haze(), (size, size))
            if c.ticks < 43:
                puff.set_alpha(c.ticks * 6)
            for i in range(7):
                t = c.ticks * 0.02 + i * 3.7
                center = (
                    x + size * math.sin(t) * 0.7,
                    h * 0.55 + p.pitch + size * math.sin(i + t / 2) * 0.3,
                )
                screen.blit(puff, puff.get_rect(center=center))
        if self.dizzy:
            smear = screen.copy()
            smear.set_alpha(72)
            screen.blit(
                smear, (round(self.dizzy * 0.45 * math.sin(self.pulse * 0.22)), 5)
            )
            screen.fill((12, 22, 0), special_flags=pg.BLEND_RGB_ADD)
            label(
                screen,
                "TOXIC CLOUD   /   Move or raise field",
                (w // 2 - 170, 110),
                (26, "#caff4a"),
            )
