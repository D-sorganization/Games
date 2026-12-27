"""Toxic cloud lifetime, exposure, detonation and visor effects."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .terrain import Terrain, has_line_of_sight
from .trace import wall
from .visibility import project

if TYPE_CHECKING:
    from .game import Game


@dataclass
class Cloud:
    x: float
    y: float
    ticks: int = 360
    shooter: str = ""
    diaper: bool = False
    height: float = 0.5

    def covers(
        self, game: Game, x: float, y: float, radius: float, upper: bool = False
    ) -> bool:
        return math.hypot(self.x - x, self.y - y) < radius and has_line_of_sight(
            self.x, self.y, x, y, game.game_map, upper, source_height=self.height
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
        from .solids import TOP, obstructed

        x, y = p.x, p.y
        land = getattr(game.game_map, "terrain", None)
        high = p.upper is True and isinstance(land, Terrain)
        for _ in range(10):
            a = x + 0.25 * math.cos(p.angle)
            b = y + 0.25 * math.sin(p.angle)
            if wall(game.game_map, (x, y), (a, b)):
                break
            if high:
                if obstructed(land, (x, y, TOP + 0.5), (a, b, TOP + 0.5)):
                    break
            elif not has_line_of_sight(x, y, a, b, game.game_map):
                break
            x, y = a, b
        height = (
            TOP + 0.5 - land.floor(x, y) if high and isinstance(land, Terrain) else 0.5
        )
        self.land(x, y, game.hero, False, height=height)
        game.sound_manager.play_sound("poot")

    def land(
        self,
        x: float,
        y: float,
        shooter: str,
        diaper: bool = True,
        *,
        height: float = 0.5,
    ) -> None:
        self.clouds.append(Cloud(x, y, shooter=shooter, diaper=diaper, height=height))
        same = [c for c in self.clouds if c.diaper == diaper and c.shooter == shooter]
        if len(same) > 5:
            self.clouds.remove(same[0])

    def primed(self, game: Game) -> list[Cloud]:
        diaper = game.player.current_weapon == "diaper"
        return [c for c in self.clouds if c.diaper == diaper and c.shooter == game.hero]

    def ignite(self, game: Game) -> None:
        charges = self.primed(game)
        if not charges:
            return
        if not game.player.shield_active:
            raise ValueError("Raise the field before ignition")
        self.flash = 28
        game.screen_shake = 12
        game.sound_manager.play_sound("boom_real")
        for cloud in charges:
            game.particle_system.blast(
                cloud.x, cloud.y, "diaper" if cloud.diaper else "gas"
            )
        for bot in game.entity_manager.get_active_enemies():
            if source := next(
                (c for c in charges if c.covers(game, bot.x, bot.y, 9)), None
            ):
                game.combat_system.hazard_hit(bot, 520, source.shooter)
        self.clouds = [c for c in self.clouds if c not in charges]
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
            (not c.diaper or c.shooter == game.hero)
            and c.covers(game, p.x, p.y, 5, getattr(p, "upper", False) is True)
            for c in self.clouds
        ):
            self.dizzy = 45
            if self.pulse in (1, 43):
                p.take_damage(3)
            if self.pulse == 1:
                game.sound_manager.play_sound("cough")
        if self.pulse in (1, 22, 43, 64):
            for bot in game.entity_manager.get_active_enemies():
                if source := next(
                    (c for c in self.clouds if c.covers(game, bot.x, bot.y, 5)), None
                ):
                    game.combat_system.hazard_hit(bot, 13, source.shooter)

    def draw(self, game: Game) -> None:
        if not (self.dizzy or self.clouds or self.flash):
            return
        from .breach_ui import label

        screen, p = game.screen, game.player
        w, h = screen.get_size()
        from .motion import reduced

        if self.flash and not reduced(game):
            layer = pg.Surface((w, h), pg.SRCALPHA)
            layer.fill((255, 118, 23, self.flash * 5))
            screen.blit(layer, (0, 0))
        for c in self.clouds:
            pos = project(p, c.x, c.y, game.raycaster.half, bool(game.raycaster.world))
            if pos is None or pos.depth > 35:
                continue
            depth, x, unit = pos
            size = min(420, max(1, round(unit * 1.46)))
            cy = (
                game.raycaster.horizon
                + (game.raycaster.above(c.x, c.y) - c.height) * unit
                + min(36, 0.05 * unit)
            )
            box = pg.Rect(x - size * 1.21, cy - size, size * 2.42, 2 * size)
            if not game.raycaster.cover.visible(box, depth):
                continue
            puff = pg.transform.scale(haze(), (size, size))
            if c.diaper:
                puff.fill((106, 67, 244), special_flags=pg.BLEND_RGB_ADD)
                puff.fill((189, 103, 255), special_flags=pg.BLEND_RGB_MULT)
            if c.ticks < 43:
                puff.set_alpha(c.ticks * 6)
            with game.raycaster.cover.overlay(screen, depth, box):
                for i in range(7):
                    t = c.ticks * 0.02 + i * 3.7
                    center = (
                        x + size * math.sin(t) * 0.7,
                        cy + size * math.sin(i + t / 2) * 0.3,
                    )
                    screen.blit(puff, puff.get_rect(center=center))
                    if c.diaper:
                        r = max(2, round(size * 0.037))
                        u, v = center
                        pg.draw.lines(
                            screen,
                            "#df9aff",
                            True,
                            [(u - r, v), (u, v - 2 * r), (u + r, v), (u, v + 2 * r)],
                            max(1, r // 3),
                        )
                        pg.draw.circle(screen, "#ffef91", center, max(1, r // 3))
        if self.dizzy:
            if not reduced(game):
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
