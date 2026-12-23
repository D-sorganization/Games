"""A shared field suit can hand off control between the friendly runners."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pygame as pg

from games.shared.utils import has_line_of_sight

from . import armory, crew, rig
from .breach_ui import AMBER, DARK, ICE, WHITE, font, label
from .scouts import Scout, project
from .visibility import place

if TYPE_CHECKING:
    from .game import Game
    from .map import Map


@dataclass
class Wing(Scout):
    flash: int = 0
    aim: tuple[float, float] = (0, 0)
    lost: int = 0

    def advance(
        self, arena: Map, origin: tuple[float, float], goal: tuple[float, float]
    ) -> None:
        # Regroup at a rift or after losing the leader around a corner.
        clear = has_line_of_sight(self.x, self.y, *origin, arena)
        self.lost = 0 if clear else self.lost + 1
        if self.lost > 35 or math.dist((self.x, self.y), origin) > 7:
            self.x, self.y = origin
            self.lost = 0
        if not has_line_of_sight(self.x, self.y, *goal, arena):
            goal = origin
        old = self.x, self.y
        self.follow(arena, goal)
        if any(
            arena.is_wall(self.x + i, self.y + j)
            for i in (-0.18, 0.18)
            for j in (-0.18, 0.18)
        ):
            self.x, self.y = old
            self.moving = False

    def assist(self, game: Game) -> None:
        targets = game.entity_manager.get_active_enemies()
        for enemy in sorted(
            targets, key=lambda e: math.hypot(e.x - self.x, e.y - self.y)
        ):
            if math.hypot(enemy.x - self.x, enemy.y - self.y) > 8:
                break
            if not has_line_of_sight(self.x, self.y, enemy.x, enemy.y, game.game_map):
                continue
            self.flash = 7
            self.aim = enemy.x, enemy.y
            kills = game.kills
            game.combat_system.hazard_hit(enemy, 9)
            if game.hero == "William":
                game.announced += game.kills - kills
            return


class Squad:
    def __init__(self) -> None:
        self.members: dict[str, Wing] = {}
        self.ticks = 0
        self.leader: tuple[float, float] | None = None

    def tick(self, game: Game) -> None:
        if getattr(game, "squad_mode", False) is not True or not game.player.alive:
            return
        p = game.player
        if not self.members:
            self.members = {
                name: Wing(name, p.x, p.y) for name in crew.NAMES if name != game.hero
            }
        self.ticks += 1
        self.leader = p.x, p.y
        for i, mate in enumerate(self.members.values()):
            mate.flash = max(0, mate.flash - 1)
            # Fan out on both sides of the firing line.
            rank = i // 2
            angle = (
                p.angle
                + (-1 if i % 2 == 0 else 1) * (0.39, 0.78, 1.73, 2.48, math.pi)[rank]
            )
            reach = (3.6, 2.3, 2.6, 3.2, 3.7)[rank]
            goal = p.x + reach * math.cos(angle), p.y + reach * math.sin(angle)
            mate.advance(game.game_map, (p.x, p.y), goal)
            if (self.ticks + 19 * i) % (19 * len(self.members)) == 0:
                mate.assist(game)

    def switch(self, game: Game, target: str | None = None) -> None:
        if not self.members or game.paused or not game.player.alive:
            return
        names = crew.NAMES
        target = target or names[(names.index(game.hero) + 1) % len(names)]
        if target not in self.members:
            return
        p = game.player
        mate = self.members.pop(target)
        old = game.hero
        self.members[old] = Wing(old, p.x, p.y)
        if all(
            math.hypot(e.x - mate.x, e.y - mate.y) > 0.65
            for e in game.entity_manager.get_active_enemies()
        ):
            p.x, p.y = mate.x, mate.y
        game.hero = target
        self.leader = p.x, p.y
        game.announced = game.kills
        game.add_message(f"{target}  /  Taking point", (104, 248, 255))

    def draw(self, scene: Game) -> None:
        p = scene.player
        for mate in sorted(
            self.members.values(), key=lambda m: -math.hypot(m.x - p.x, m.y - p.y)
        ):
            if (
                self.leader is not None
                and math.dist((mate.x, mate.y), self.leader) < 0.75
            ):
                continue
            mark = place(scene, mate.x, mate.y)
            if mark is None:
                continue
            x, y, scale, depth = mark
            frame, sway = (
                crew.stride(mate.name, self.ticks * 0.13) if mate.moving else (1, 0)
            )
            size = round(
                min(scale, 310)
                * 0.88
                * rig.HEIGHTS[mate.name]
                / max(rig.HEIGHTS.values())
            )
            size = max(32, 8 * (size // 8))
            if mate.flash:
                frame = 7 if mate.flash >= 5 else 8
            sprite, tip = armory.support(mate.name, frame, size)
            x += round(sway * size / 360)
            if abs(x - scene.screen.get_width() // 2) < size * 0.35:
                sprite = sprite.copy()
                sprite.set_alpha(85)
            box = mark.bounds(size + 42, size // 2)
            aim = project(scene, *mate.aim) if mate.flash else None
            if aim and aim[0] < x:
                sprite = pg.transform.flip(sprite, True, False)
                tip = (sprite.get_width() - 1 - tip[0], tip[1])
            if aim:
                box.union_ip(pg.Rect(aim[0] - 3, scene.raycaster.horizon - 3, 7, 7))
            with scene.raycaster.cover.overlay(scene.screen, depth, box):
                pg.draw.ellipse(
                    scene.screen, DARK, (x - size // 5, y - 6, size * 2 // 5, 10)
                )
                rect = sprite.get_rect(midbottom=(x, y))
                scene.screen.blit(sprite, rect)
                tag = font(18).render(mate.name, True, ICE, DARK)
                mark.label(scene, tag, rect.top, size // 2)
                if mate.flash:
                    start = rect.left + tip[0], rect.top + tip[1]
                    pg.draw.circle(scene.screen, AMBER, start, 6)
                    if aim:
                        pg.draw.line(
                            scene.screen,
                            ICE,
                            start,
                            (aim[0], round(aim[1] - 0.5 * aim[2])),
                            2,
                        )

    def hud(self, game: Game) -> None:
        if not self.members or game.paused:
            return
        s = game.screen
        pg.draw.rect(s, DARK, (22, 82, 154, 36 + 32 * len(crew.NAMES)), border_radius=6)
        key = game.input_manager.get_key_name("swap")
        label(s, f"{key}   /   NEXT", (32, 91), (21, AMBER))
        for i, name in enumerate(crew.NAMES):
            y = 114 + 32 * i
            active = name == game.hero
            if active:
                pg.draw.rect(s, ICE, (26, y, 146, 30), border_radius=4)
            s.blit(crew.sprite(name, 0, 30), (54, y))
            label(s, f"F{i+1}", (31, y + 9), (18, DARK if active else ICE))
            label(s, name, (88, y + 7), (22, DARK if active else WHITE))
