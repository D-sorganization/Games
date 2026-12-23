"""Sector encounters, escape rifts and guardian barrages."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

import pygame as pg

from games.shared import constants as cfg
from games.shared.utils import has_line_of_sight

from .bot import Bot
from .projectile import Projectile
from .scouts import Scouts
from .squad import Squad

if TYPE_CHECKING:
    from .game import Game
    from .map import Map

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
            if not arena.is_wall(i, j):
                seen.add((i, j))
                todo.append((i, j))
    return seen


class Sector:
    def __init__(self) -> None:
        self.guard: Bot | None = None
        self.scouts = Scouts()
        self.squad = Squad()
        self.anchor: tuple[float, float] | None = None
        self.cooldown = 0
        self.flash = 0
        self.timer = 90
        self.volley = 0
        self.lost = 0

    def destination(self, game: Game, escape: bool) -> tuple[float, float] | None:
        p = game.player
        cells = connected(game.game_map, p.x, p.y)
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
            self.cooldown = 900
        p.x, p.y = target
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

    def tick(self, game: Game) -> None:
        self.squad.tick(game)
        self.scouts.tick(game)
        self.cooldown = max(0, self.cooldown - 1)
        self.flash = max(0, self.flash - 1)
        if self.cooldown <= 540:
            self.anchor = None
        guard = self.guard
        if guard is None or guard.dead or guard.gel or guard.frozen:
            return
        if not guard.has_line_of_sight(game.game_map, game.player):
            self.lost += 1
            if self.lost >= 150:
                guard.x, guard.y = self.destination(game, False) or (guard.x, guard.y)
                self.lost = 0
                self.timer = 60
            return
        self.lost = 0
        self.timer -= 1
        if self.timer > 0:
            return
        self.volley += 1
        variant = guard.variant
        self.timer = (94, 120, 50)[variant]
        if guard.health * 2 < guard.max_health:
            self.timer = int(self.timer * 0.7)
        aim = math.atan2(game.player.y - guard.y, game.player.x - guard.x)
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
        from .breach_ui import DARK, ICE, label

        if game.paused:
            return
        screen = game.screen
        width, height = screen.get_size()
        if self.flash:
            pg.draw.circle(
                screen,
                ICE,
                (width // 2, height // 2),
                int(width * (1 - self.flash / 23)),
                max(1, self.flash // 2),
            )
        key = game.input_manager.get_key_name("warp")
        status = f"{key}   RIFT"
        if self.anchor:
            status = f"{key}   RETURN  {math.ceil((self.cooldown-540)/60)}s"
        elif self.cooldown:
            status = f"RIFT  {math.ceil(self.cooldown/60)}s"
        pg.draw.rect(screen, DARK, (22, height - 150, 180, 30))
        label(screen, status, (32, height - 143), (22, ICE))
        g = self.guard
        if not g or g.dead:
            return
        x = width // 2 - 175
        pg.draw.rect(screen, DARK, (x, 28, 350, 54))
        color = COLORS[g.variant]
        text = GUARDS[g.variant].upper()
        if self.timer <= 42 and not self.lost:
            text += "    /    " + ("JUMP" if self.volley % 2 == 0 else "DUCK")
        label(screen, text, (x + 10, 38), (26, ICE))
        pg.draw.rect(
            screen, color, (x + 10, 65, round(330 * g.health / g.max_health), 7)
        )

    def draw_rift(self, game: Game) -> None:
        """Render the return anchor only while in sight."""
        if not self.anchor:
            return
        x, y = self.anchor
        p = game.player
        angle = math.remainder(math.atan2(y - p.y, x - p.x) - p.angle, math.tau)
        half = cfg.HALF_FOV / (2 if p.zoomed else 1)
        if abs(angle) > half or not has_line_of_sight(x, y, p.x, p.y, game.game_map):
            return
        distance = max(1, math.hypot(x - p.x, y - p.y))
        w, h = game.screen.get_size()
        radius = round(h * 0.38 / distance)
        center = (int(w * 0.5 * (1 + angle / half)), round(h * 0.5 + p.pitch))
        for i in range(3):
            rect = pg.Rect(0, 0, radius + 2 * i, radius * 2 + 2 * i)
            rect.center = center
            start = self.cooldown * 0.08 + i * 2
            pg.draw.arc(game.screen, (255, 165 + i * 34, 90), rect, start, start + 4, 3)
