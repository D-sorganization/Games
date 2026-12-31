"""Sector encounters, escape rifts and guardian barrages."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame as pg

from . import guardian
from .bot import Bot
from .projectile import Projectile
from .scouts import Scouts
from .squad import Squad
from .terrain import has_line_of_sight, unsafe

if TYPE_CHECKING:
    from .game import Game
    from .map import Map

RIFT_COOLDOWN = 900
RETURN_WINDOW = 6 * 60
GUARDS = ("Kilnclaw", "The Veil", "Briar Engine")
COLORS = ((255, 116, 36), (216, 105, 255), (150, 255, 49))


def connected(arena: Map, x: float, y: float) -> set[tuple[int, int]]:
    """Only positions reachable without passing through a wall."""
    seen = {(int(x), int(y))}
    todo = list(seen)
    while todo:
        a, b = todo.pop()
        for i, j in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)):
            if (i, j) in seen or not (
                0 < i < arena.size - 1 and 0 < j < arena.size - 1
            ):
                continue
            if not arena.is_wall(i, j) and not unsafe(arena, i, j):
                seen.add((i, j))
                todo.append((i, j))
    return seen


class Sector:
    def __init__(self) -> None:
        self.guard: Bot | None = None
        self.clock = 0
        self.scouts = Scouts()
        self.squad = Squad()
        self.anchor: tuple[float, float] | None = None
        self.cooldown = 0
        self.flash = 0
        self.timer = 90
        self.volley = 0
        self.lost = 0
        self.landing: tuple[float, float] | None = None
        self.arrived_at = -1

    def destination(self, game: Game, escape: bool) -> tuple[float, float] | None:
        p = game.player
        origin = p.foothold if getattr(p, "upper", False) is True else (p.x, p.y)
        cells = connected(game.game_map, *origin)
        targets = game.entity_manager.get_active_enemies()
        options = []
        fallback = []
        for x, y in cells:
            a, b = x + 0.5, y + 0.5
            dist = math.hypot(a - p.x, b - p.y)
            if dist < 3:
                continue
            if escape:
                clearance = min(
                    (math.hypot(a - t.x, b - t.y) for t in targets), default=6
                )
                if clearance < 2:
                    if clearance >= 0.85:
                        fallback.append((clearance, dist, a, b))
                    continue
                score = min(clearance, 6) + dist
            else:
                if self.guard and (
                    math.hypot(a - self.guard.x, b - self.guard.y) < 2
                    or not guardian.available(game, a, b)
                ):
                    continue
                score = -abs(8 - dist)
                if dist < 13 and has_line_of_sight(a, b, p.x, p.y, game.game_map):
                    score += 20
            options.append((score, a, b))
        if not options:
            if not fallback:
                return None
            _, _, ax, ay = max(fallback)
            return ax, ay
        _, ax, ay = random.choice(sorted(options, reverse=True)[:5])
        return ax, ay

    def warp(self, game: Game) -> bool:
        target: tuple[float, float] | None
        p = game.player
        if unsafe(game.game_map, p.x, p.y) and not p.upper:
            return False
        if self.anchor is not None:
            target = self.anchor
            self.anchor = None
        elif self.cooldown:
            return False
        else:
            target = self.destination(game, True)
            if target is None:
                game.add_message(
                    "No clear landing. Try another passage.", (255, 186, 60)
                )
                return False
            self.anchor = (p.x, p.y)
            self.high_anchor = getattr(p, "upper", False) is True
            self.cooldown = RIFT_COOLDOWN
        p.upper = self.anchor is None and getattr(self, "high_anchor", False)
        p.x, p.y = target
        p.elevation = p.vertical_speed = 0.0
        if p.upper:
            from .solids import upper_support

            p.elevation = upper_support(game.game_map.terrain, p.x, p.y, 0.8)
        p.falling = 0
        p.check_clearance(game.game_map)
        if not p.upper:
            p.foothold = target
        p.invincible = True
        p.invincibility_timer = max(60, p.invincibility_timer)
        self.flash = 22
        game.sound_manager.play_sound("shoot_laser")
        return True

    def challenge(self, game: Game) -> bool:
        """Summon exactly one guardian after the maze is cleared."""
        if self.guard is not None:
            return False
        pos = self.destination(game, False)
        if not pos:
            return False
        guard = Bot(*pos, game.level, "boss", game.selected_difficulty)
        guard.variant = (game.level - 1) % len(GUARDS)
        guard.health = guard.max_health = max(450, guard.health + 250 + game.level * 65)
        self.guard = guard
        game.entity_manager.add_bot(guard)
        game.sound_manager.play_sound("beast")
        return True

    @property
    def return_ticks(self) -> int:
        return (
            max(0, self.cooldown - (RIFT_COOLDOWN - RETURN_WINDOW))
            if self.anchor
            else 0
        )

    def tick(self, game: Game) -> None:
        self.clock += 1
        self.squad.tick(game)
        self.scouts.tick(game)
        self.cooldown = max(0, self.cooldown - 1)
        self.flash = max(0, self.flash - 1)
        if not self.return_ticks:
            self.anchor = None
        guard = self.guard
        if guard is None or guard.dead or guard.gel or guard.frozen or guard.suds:
            self.lost = 0
            self.landing = None
            return
        target = self.squad.target(game, guard)
        if not guard.has_line_of_sight(game.game_map, target):
            self.lost += 1
            if self.lost == guardian.RELOCATE - guardian.WARNING:
                self.landing = self.destination(game, False)
                if self.landing:
                    game.sound_manager.play_sound("windup")
            if self.lost >= guardian.RELOCATE:
                if self.landing and guardian.available(game, *self.landing):
                    for shot in game.entity_manager.projectiles:
                        if shot.attached is guard:
                            shot.attached = None
                    guard.x, guard.y = self.landing
                    guard.waypoint = None
                    guard.detour = False
                    guard.last_x, guard.last_y = self.landing
                    self.arrived_at = self.clock
                    game.sound_manager.play_sound("shoot_plasma")
                self.landing = None
                self.lost = 0
                self.timer = 60
            return
        self.landing = None
        self.lost = 0
        self.timer -= 1
        if self.timer == guard.cue_length:
            game.sound_manager.play_sound("windup")
        if self.timer > 0:
            return
        self.volley += 1
        variant = guard.variant
        self.timer = (94, 120, 50)[variant]
        if guard.health * 2 < guard.max_health:
            self.timer = int(self.timer * 0.7)
        aim = math.atan2(target.y - guard.y, target.x - guard.x)
        low = self.volley % 2 == 1
        if variant == 0:
            angles = [aim + i * 0.13 for i in range(-3, 4)]
        elif variant == 1:
            angles = [aim + i * math.tau / 16 for i in range(16)]
        else:
            angles = [aim - 0.07, aim, aim + 0.07]
        for angle in angles:
            shot = Projectile(
                guard.x,
                guard.y,
                angle,
                14,
                (0.13, 0.10, 0.19)[variant],
                color=COLORS[variant],
                z=0.22 if low else 0.62,
            )
            game.entity_manager.add_projectile(shot)
        guard.shoot_animation = 1
        game.sound_manager.play_sound("enemy_shoot")

    def overlay(self, game: Game) -> None:
        from .design import ICE

        if game.paused:
            return
        screen = game.screen
        width, height = screen.get_size()
        from .motion import reduced

        if self.flash and not reduced(game):
            pg.draw.circle(
                screen,
                ICE,
                (width // 2, height // 2),
                int(width * (1 - self.flash / 23)),
                max(1, self.flash // 2),
            )
        guardian.status(game)

    def draw_rift(self, game: Game) -> None:
        """Render the return anchor only while in sight."""
        from .salvage import gate

        if self.landing:
            guardian.beacon(game)
        if self.anchor:
            gate(game, *self.anchor, anchor=True)
