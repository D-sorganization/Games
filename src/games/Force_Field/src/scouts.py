"""Dieter's companions scout ahead without occupying collision or enemy slots."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from .terrain import has_line_of_sight, unsafe
from .visibility import place

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .map import Map


NAMES = ("Pixel", "Jarvis", "Friday")
COLORS = ("#ffaf5b", "#76faff", "#e8d6ff")


@dataclass
class Scout:
    name: str
    x: float
    y: float
    angle: float = 0
    moving: bool = False

    def follow(self, arena: Map, goal: tuple[float, float]) -> None:
        dx, dy = goal[0] - self.x, goal[1] - self.y
        self.moving = math.hypot(dx, dy) > 0.18
        if not self.moving:
            return
        self.angle = math.atan2(dy, dx)
        x = self.x + 0.18 * math.cos(self.angle)
        y = self.y + 0.18 * math.sin(self.angle)
        if not arena.is_wall(x, self.y) and not unsafe(arena, x, self.y):
            self.x = x
        if not arena.is_wall(self.x, y) and not unsafe(arena, self.x, y):
            self.y = y


class Scouts:
    def __init__(self) -> None:
        self.cats: list[Scout] = []
        self.routes: dict[str, tuple[float, float]] = {}
        self.origin: tuple[float, float] | None = None
        self.random = random.Random(712)
        self.marked: list[Bot] = []
        self.ticks = 0

    def tick(self, game: Game) -> None:
        p = game.player
        if getattr(game, "hero", None) != "Dieter":
            if getattr(game, "squad_mode", False) is not True:
                return
            p = game.sector.squad.members.get("Dieter")
            if p is None:
                return
        if not self.cats:
            self.cats = [Scout(n, p.x, p.y) for n in NAMES]
        self.ticks += 1
        center = p.x, p.y
        warped = self.origin is not None and math.dist(center, self.origin) > 6
        self.origin = center
        for i, cat in enumerate(self.cats):
            if warped or math.dist((cat.x, cat.y), center) > 10:
                cat.x, cat.y = center
                self.routes.pop(cat.name, None)
            if cat.name not in self.routes or (self.ticks + i * 47) % 161 == 0:
                # Three broad arcs around the leader with independent pauses.
                for attempt in range(12):
                    angle = (
                        p.angle
                        + (i + 1) * math.pi / 2
                        + self.random.uniform(-0.56, 0.56)
                    )
                    if attempt >= 6:
                        angle = self.random.uniform(0, math.tau)
                    radius = self.random.uniform(4.2, 7.8) - attempt * 0.27
                    dest = (
                        p.x + math.cos(angle) * radius,
                        p.y + math.sin(angle) * radius,
                    )
                    if has_line_of_sight(
                        *center, *dest, game.game_map
                    ) and not game.game_map.is_wall(*dest):
                        self.routes[cat.name] = dest
                        break
            goal = self.routes.get(cat.name, center)
            if not has_line_of_sight(cat.x, cat.y, goal[0], goal[1], game.game_map):
                goal = center
            cat.follow(game.game_map, goal)
        if self.ticks % 10 == 1:
            self.scan(game)

    def scan(self, game: Game) -> None:
        self.marked.clear()
        for enemy in game.entity_manager.get_active_enemies():
            closest = min(
                self.cats, key=lambda c: math.hypot(enemy.x - c.x, enemy.y - c.y)
            )
            dx, dy = enemy.x - closest.x, enemy.y - closest.y
            distance = math.hypot(dx, dy)
            p = game.player
            if distance > 5 or not has_line_of_sight(
                p.x, p.y, enemy.x, enemy.y, game.game_map
            ):
                continue
            if not has_line_of_sight(
                closest.x, closest.y, enemy.x, enemy.y, game.game_map
            ):
                continue
            self.marked.append(enemy)
            # A periodic pounce buys some room without taking credit for the kill.
            if (
                distance < 1.7
                and self.ticks % 90 == 1
                and enemy.variant < 0
                and enemy.gust < 0.1
            ):
                enemy.gust_angle = math.atan2(enemy.y - p.y, enemy.x - p.x)
                enemy.gust = 0.18

    def draw(self, scene: Game) -> None:
        if not self.cats:
            return
        from .breach_ui import DARK, font

        p = scene.player
        for b in self.marked:
            mark = project(scene, b.x, b.y)
            if not b.alive or mark is None:
                continue
            x, y, scale = mark
            y = max(84, int(y - 1.1 * scale))
            pg.draw.polygon(
                scene.screen, COLORS[0], [(x - 8, y), (x + 8, y), (x, y + 8)]
            )
        for i, cat in enumerate(self.cats):
            pos = place(scene, cat.x, cat.y)
            if pos is None:
                continue
            x, y, scale, depth = pos
            size = round(max(36, min(162, scale * 0.56)))
            direction = math.remainder(cat.angle - p.angle, math.tau)
            frame = 0
            if cat.moving:
                frame = 3 if abs(direction) < 0.5 else 1 + (self.ticks // 6) % 2
            box = pos.bounds(size + 36, size // 2)
            with scene.raycaster.cover.overlay(scene.screen, depth, box):
                sprite = tile(i, frame, size, direction < 0)
                if cat.moving:
                    y -= round(4 * abs(math.sin(self.ticks * 0.26 + i)))
                pg.draw.ellipse(
                    scene.screen, "#0a1221", (x - size // 3, y - 7, 2 * size // 3, 10)
                )
                scene.screen.blit(sprite, sprite.get_rect(midbottom=(x, y)))
                caption = font(18).render(cat.name, True, COLORS[i], DARK)
                pos.label(scene, caption, y - size, size)


def project(scene: Game, x: float, y: float) -> tuple[int, int, float] | None:
    """Point markers need a visible center, unlike partially covered sprites."""
    pos = place(scene, x, y)
    if not pos or not 0 <= pos.x < scene.screen.get_width():
        return None
    eye = pos.bounds(1, round(pos.unit * 0.5))
    if not scene.raycaster.cover.visible(eye, pos.depth - 0.001):
        return None
    return pos.x, pos.feet, pos.unit


@lru_cache(maxsize=96)
def tile(row: int, frame: int, size: int, flip: bool) -> pg.Surface:
    """Atlas columns follow the tails rather than cutting at paw tips."""
    from .breach import art

    if not 0 <= row < 3 or not 0 <= frame < 4:
        raise ValueError("Invalid scout frame")
    edges = (0, 245, 640, 978, 1254)
    width = edges[frame + 1] - edges[frame]
    region = art("scouts").subsurface(edges[frame], row * 313, width, 313)
    image = pg.transform.smoothscale(region, (round(size * width / 313), size))
    return pg.transform.flip(image, flip, False)
