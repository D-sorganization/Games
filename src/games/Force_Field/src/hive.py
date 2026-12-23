"""Heat seekers fly directly when clear and follow open cells around cover."""

from __future__ import annotations

import math
from collections import deque
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame as pg

from games.shared.utils import has_line_of_sight

from . import constants as cfg
from .projectile import Projectile

if TYPE_CHECKING:
    from .game import Game
    from .map import Map

AMBER = (255, 186, 31)
SWARM = 9


def launch(game: Game, lob: bool) -> None:
    p = game.player
    if lob:
        shot = Projectile(
            p.x,
            p.y,
            p.angle,
            0,
            0.275,
            True,
            AMBER,
            0.46,
            "hive",
            z=0.5,
            vz=0.079,
            gravity=0.008,
        )
        game.sound_manager.play_sound("shoot_shotgun")
        game.screen_shake = 3
    else:
        shot = drone(p.x, p.y, p.angle)
        game.sound_manager.play_sound("buzz")
    game.entity_manager.add_projectile(shot)


def drone(x: float, y: float, angle: float) -> Projectile:
    return Projectile(
        x, y, angle, cfg.WEAPONS["hive"]["damage"], 0.165, True, AMBER, 0.15, "bee"
    )


def burst(game: Game, shot: Projectile) -> None:
    """The shell expires on the first impact. All bees start on the open side."""
    shot.alive = False
    game.sound_manager.play_sound("swarm")
    for i in range(SWARM):
        bee = drone(shot.x, shot.y, math.tau * i / SWARM)
        bee.z = 0.22 + i * 0.065
        bee.speed += 0.008 * (i % 4)
        game.entity_manager.add_projectile(bee)


def waypoint(arena: Map, shot: Projectile, tx: float, ty: float) -> tuple[float, float]:
    start = int(shot.x), int(shot.y)
    goal = int(tx), int(ty)
    todo = deque([start])
    first = {start: start}
    while todo and len(first) < 180:
        pos = todo.popleft()
        x, y = pos
        for cell in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if cell in first or arena.is_wall(*cell):
                continue
            first[cell] = cell if pos == start else first[pos]
            if cell == goal:
                a, b = first[cell]
                return a + 0.5, b + 0.5
            todo.append(cell)
    return shot.x, shot.y


def advance(game: Game, shot: Projectile) -> None:
    """Advance a live shell or drone by one tick. A sting consumes its drone."""
    if not shot.alive:
        return
    arena = game.game_map
    targets = game.entity_manager.get_active_enemies()
    if shot.weapon_type == "hive":
        shot.update(arena)
        if (
            not shot.alive
            or shot.z <= 0
            or any(
                shot.z < 1 and math.hypot(b.x - shot.x, b.y - shot.y) < 0.48
                for b in targets
            )
        ):
            burst(game, shot)
        return
    shot.age += 1
    if shot.age >= 144:
        shot.alive = False
        return
    target = shot.attached
    if target is None or not target.alive:

        def score(x: float, y: float) -> float:
            dx, dy = x - shot.x, y - shot.y
            return math.hypot(dx, dy) + 2 * abs(
                math.remainder(math.atan2(dy, dx) - shot.angle, math.tau)
            )

        target = min(
            (
                b
                for b in targets
                if math.hypot(b.x - shot.x, b.y - shot.y) < cfg.WEAPONS["hive"]["range"]
            ),
            key=lambda b: score(b.x, b.y),
            default=None,
        )
        shot.attached = target
    if shot.age > 5:
        shot.z = 0.52 + 0.13 * math.sin(shot.age * 0.28 + shot.speed * 372)
    if target is not None:
        tx, ty = target.x, target.y
        clear = has_line_of_sight(shot.x, shot.y, tx, ty, arena)
        distance = math.hypot(tx - shot.x, ty - shot.y)
        if clear and shot.age > 4 and distance < 0.44:
            game.combat_system.hazard_hit(target, shot.damage)
            shot.alive = False
            return
        if not clear:
            tx, ty = waypoint(arena, shot, tx, ty)
        if shot.age > 4:
            heading = math.atan2(ty - shot.y, tx - shot.x)
            shot.angle = heading + (0.13 * math.sin(shot.age * 0.5) if clear else 0)
    else:
        shot.angle += 0.042
    x = shot.x + math.cos(shot.angle) * shot.speed
    y = shot.y + math.sin(shot.angle) * shot.speed
    if arena.is_wall(x, y) or arena.is_wall(shot.x, y) or arena.is_wall(x, shot.y):
        shot.angle += math.pi / 2
        return
    shot.x, shot.y = x, y


@lru_cache(maxsize=1)
def launcher() -> pg.Surface:
    from .breach import art

    return pg.transform.smoothscale(art("hive"), (562, 375))


def draw(
    screen: pg.Surface, shot: Projectile, center: tuple[int, int], radius: int
) -> None:
    x, y = center
    r = radius
    if shot.weapon_type == "hive":
        for i in range(-2, 3):
            width = r * (4 - abs(i) * 0.65)
            box = pg.Rect(x - width / 2, y + i * r * 0.63 - r / 2, width, r)
            pg.draw.ellipse(screen, "#91411b", box)
            pg.draw.ellipse(screen, AMBER, box, max(1, r // 4))
        pg.draw.circle(screen, "#46281c", (x, y + r // 2), max(2, r // 2))
        return
    height = r * (2 + shot.age % 3)
    for sign in (-1, 1):
        pg.draw.ellipse(
            screen, "#b5ffff", (x + sign * r - r, y - height, 2 * r, height)
        )
    pg.draw.ellipse(screen, "#241a29", (x - 2 * r, y - r, 4 * r, 2 * r))
    for i in (-1, 0, 1):
        pg.draw.ellipse(
            screen, AMBER, (x + i * r - r // 3, y - r, max(2, r * 2 // 3), 2 * r)
        )
    pg.draw.circle(screen, "#e3ffff", (x + r, y - r // 2), max(1, r // 3))
