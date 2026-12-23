"""A shared field suit can hand off control between the friendly runners."""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import pygame as pg

from games.shared.utils import has_line_of_sight

from . import armory, crew, rig
from .breach_ui import AMBER, DARK, ICE, WHITE, font, label, panel
from .scouts import Scout, project
from .visibility import place

if TYPE_CHECKING:
    from .game import Game
    from .map import Map


Point = tuple[float, float]
ORDERS = ("Seek and destroy", "Defence", "Regroup")


def route(arena: Map, start: Point, goal: Point) -> list[Point]:
    """Shortest walk around cover. Store waypoints in reverse for cheap pops."""
    root = int(start[0]), int(start[1])
    target = int(goal[0]), int(goal[1])
    queue = [root]
    parent = {root: root}
    for cell in queue:
        if cell == target:
            path = []
            while cell != root:
                path.append((cell[0] + 0.5, cell[1] + 0.5))
                cell = parent[cell]
            return path
        x, y = cell
        for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if step not in parent and not arena.is_wall(*step):
                queue.append(step)
                parent[step] = cell
    return []


@dataclass
class Wing(Scout):
    flash: int = 0
    aim: tuple[float, float] = (0, 0)
    path: list[Point] = field(default_factory=list)
    post: Point | None = None

    def advance(self, arena: Map, goal: Point) -> None:
        if self.post != goal:
            self.path = route(arena, (self.x, self.y), goal)
            if not self.path and math.dist((self.x, self.y), goal) > 1.5:
                self.moving = False
                return
            self.post = goal
        if self.path and math.dist((self.x, self.y), self.path[-1]) < 0.19:
            self.path.pop()
        old = self.x, self.y
        self.follow(arena, self.path[-1] if self.path else goal)
        if any(
            arena.is_wall(self.x + i, self.y + j)
            for i in (-0.18, 0.18)
            for j in (-0.18, 0.18)
        ):
            self.x, self.y = old
            self.moving = False
            self.path.append((int(self.x) + 0.5, int(self.y) + 0.5))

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
            game.combat_system.hazard_hit(enemy, 9, self.name)
            return


def stations(arena: Map, center: Point) -> Iterator[Point]:
    x, y = map(int, center)
    for i in range(x - 5, x + 6):
        for j in range(y - 5, y + 6):
            pos = i + 0.5, j + 0.5
            if not arena.is_wall(i, j) and math.dist(pos, center) > 1:
                yield pos


class Squad:
    def __init__(self) -> None:
        self.members: dict[str, Wing] = {}
        self.ticks = 0
        self.order = ""
        self.posts: dict[str, Point] = {}
        self.anchor: Point = (0, 0)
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
        changed = game.orders != self.order
        if changed:
            self.order, self.anchor = game.orders, self.leader
        if changed or self.ticks % 18 == 1:
            self.deploy(game)
        for i, mate in enumerate(self.members.values()):
            mate.flash = max(0, mate.flash - 1)
            # Stagger expensive path searches, even on the first deployment.
            goal = self.posts[mate.name] if (self.ticks - 1) % 18 == i else mate.post
            if goal is not None:
                mate.advance(game.game_map, goal)
            if (self.ticks + 7 * i) % 65 == 0:
                mate.assist(game)

    def deploy(self, game: Game) -> None:
        """Divide reachable firing positions and reserve a separate lane per runner."""
        p, arena = game.player, game.game_map
        threats = (
            game.entity_manager.get_active_enemies() if self.order == ORDERS[0] else []
        )
        assigned: list[Point] = []
        self.posts.clear()
        options: dict[Point, list[Point]] = {}
        for i, mate in enumerate(self.members.values()):
            center: Point = self.anchor if self.order == "Defence" else (p.x, p.y)
            if threats:
                center = min(
                    ((e.x, e.y) for e in threats),
                    key=lambda pos: (
                        assigned.count(pos),
                        math.dist(pos, (mate.x, mate.y)),
                    ),
                )
                assigned.append(center)
            angle = math.tau * (i + 0.5) / len(self.members)
            radius = 4 if self.order == "Defence" else 2.7
            x, y = center
            desired = x + radius * math.cos(angle), y + radius * math.sin(angle)
            if center not in options:
                options[center] = list(stations(arena, center))
            nearby = sorted(options[center], key=lambda pos: math.dist(pos, desired))
            self.posts[mate.name] = next(
                (
                    pos
                    for pos in nearby
                    if pos not in self.posts.values()
                    and has_line_of_sight(*pos, *center, arena)
                ),
                center,
            )

    def switch(self, game: Game, target: str | None = None) -> None:
        if not self.members or not game.player.alive:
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
        self.posts[old] = self.posts.pop(target)
        game.hero = target
        self.leader = p.x, p.y
        game.announced = game.kills
        game.add_message(f"{target}  /  Taking point", (104, 248, 255))

    def draw(self, scene: Game) -> None:
        p = scene.player
        tags: list[pg.Rect] = []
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
                nameplate = tag.get_rect(midbottom=(x, rect.top))
                if nameplate.collidelist(tags) < 0:
                    mark.label(scene, tag, rect.top, size // 2)
                    tags.append(nameplate)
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

    def hud(self, game: Game, results: bool = False) -> None:
        if not self.members or game.cheat_mode_active:
            return
        screen = game.screen
        wide = game.paused or results
        x, y, w, h = EXPANDED if wide else (20, 82, 230, 30)
        panel(screen, pg.Rect(x, y, w, h * 10 + 78), ICE)
        label(screen, "LEADERBOARD", (x + 14, y + 14), (22, WHITE))
        label(screen, "KILLS", (x + w - 56, y + 15), (20, AMBER))
        for rank, name in enumerate(ranking(game)):
            row = score_row(rank, (x, y, w, h))
            active = name == game.hero
            hover = game.paused and row.collidepoint(pg.mouse.get_pos())
            pg.draw.rect(
                screen,
                ICE if active else "#215263" if hover else "#102437",
                row,
                border_radius=4,
            )
            color = DARK if active else WHITE
            top = row.centery - 8
            label(screen, str(rank + 1), (x + 12, top), (19, DARK if active else AMBER))
            screen.blit(crew.sprite(name, 0, h - 3), (x + 32, row.y))
            label(screen, name, (x + h + 36, top), (22, color))
            label(
                screen,
                f"F{crew.NAMES.index(name)+1}",
                (x + w - 86, top + 2),
                (17, DARK if active else ICE),
            )
            count = font(24).render(str(game.tally[name]), True, color)
            screen.blit(count, count.get_rect(midright=(row.right - 12, row.centery)))
        hint = (
            f"Squad total    {game.kills}"
            if results
            else (
                "Click to swap    /    F1–F10    /    C or RB"
                if wide
                else game.orders.upper()
            )
        )
        label(screen, hint, (x + 14, y + 10 * h + 48), (20, ICE))
        if game.paused:
            panel(screen, pg.Rect(888, 122, 350, 518), AMBER)
            label(screen, "SQUAD ORDERS", (910, 149), (32, WHITE))
            label(screen, "O  /  RS    Cycle orders", (910, 186), (21, AMBER))
            for i, name in enumerate(ORDERS):
                box = order_box(i)
                selected = name == game.orders
                pg.draw.rect(
                    screen, "#13404c" if selected else "#102437", box, border_radius=6
                )
                if selected or box.collidepoint(pg.mouse.get_pos()):
                    pg.draw.rect(
                        screen, ICE if selected else AMBER, box, 2, border_radius=6
                    )
                label(screen, name, (922, box.y + 17), (31, ICE if selected else WHITE))
                label(screen, BRIEF[i], (922, box.y + 54), (20, WHITE))


EXPANDED = (42, 122, 350, 44)


def score_row(rank: int, layout: tuple[int, int, int, int]) -> pg.Rect:
    x, y, w, h = layout
    return pg.Rect(x + 6, y + 40 + rank * h, w - 12, h - 2)


BRIEF = (
    "Split up and hunt hostiles.",
    "Hold a perimeter at this position.",
    "Follow and cover your flank.",
)


def order_box(i: int) -> pg.Rect:
    return pg.Rect(906, 231 + i * 121, 314, 100)


def cycle(game: Game) -> None:
    game.orders = ORDERS[(ORDERS.index(game.orders) + 1) % len(ORDERS)]


def ranking(game: Game) -> list[str]:
    return sorted(crew.NAMES, key=lambda name: -game.tally[name])


def click(game: Game, pos: tuple[int, int]) -> bool:
    for i, name in enumerate(ORDERS):
        if order_box(i).collidepoint(pos):
            game.orders = name
            return True
    for i, name in enumerate(ranking(game)):
        if score_row(i, EXPANDED).collidepoint(pos):
            game.sector.squad.switch(game, name)
            return True
    return False
