from __future__ import annotations

import math
from typing import TYPE_CHECKING

from games.shared.projectile_base import ProjectileBase

from .trace import wall

if TYPE_CHECKING:
    from games.shared.interfaces import Map

    from .bot import Bot
    from .player import Player


class Projectile(ProjectileBase):
    """Projectile shot by bots or player."""

    attached: Bot | None = None
    shooter = ""
    planted = False
    collision: tuple[int, int] | None = None
    age = 0
    loft = False

    def lob(self, actor: Player) -> None:
        """Velocity and gravity are in world units per 60 Hz tick."""
        launch, self.gravity = {
            "slimer": (0.044, 0.0032),
            "snot": (0.05, 0.004),
            "diaper": (0.065, 0.006),
        }[self.weapon_type]
        self.z = 0.5 + actor.elevation - actor.duck_depth
        self.vz = launch + max(-0.14, min(0.07, actor.pitch * 0.00042))

    def _arc(self, arena: Map) -> None:
        self.age += 1
        self.z = max(0.0, self.z + self.vz)
        self.vz -= self.gravity
        x = self.x + self.speed * math.cos(self.angle)
        y = self.y + self.speed * math.sin(self.angle)
        from .terrain import Terrain

        land = getattr(arena, "terrain", None)
        if isinstance(land, Terrain):
            self.z += land.floor(self.x, self.y) - land.floor(x, y)
        if isinstance(land, Terrain) and land.site:
            from .foundry import clear

            end = self.z + land.floor(x, y)
            if not clear(land, self.x, self.y, x, y, end - self.vz - self.gravity, end):
                self.alive = False
                return
        if self.z <= 0 or self.age >= 100:
            self.alive = False
            return
        crossed = wall(arena, (self.x, self.y), (x, y))
        if crossed is None and arena.is_wall(x, y):
            crossed = int(x), int(y)
        if crossed and (
            self.z <= 1 or not (1 <= x < arena.size - 1 and 1 <= y < arena.size - 1)
        ):
            self.collision = crossed
            self.alive = False
            return
        self.x, self.y = x, y

    def _follow(self, game_map: Map, host: Bot) -> None:
        """Drop a planted charge if its carrier warps or crosses solid cover."""
        from .solids import obstructed
        from .terrain import Terrain

        start, end = (self.x, self.y), (host.x, host.y)
        land = getattr(game_map, "terrain", None)
        if wall(game_map, start, end):
            self.attached = None
            return
        if isinstance(land, Terrain):
            z0, z1 = land.floor(*start) + self.z, land.floor(*end) + self.z
            if abs(z0 - z1) > 0.34 or obstructed(land, (*start, z0), (*end, z1)):
                self.attached = None
                return
        self.x, self.y = end

    def update(self, game_map: Map) -> None:
        if not self.alive:
            return
        if self.weapon_type in ("slimer", "snot", "diaper") and self.gravity:
            self._arc(game_map)
            return
        if not self.planted:
            end = (
                self.x + self.speed * math.cos(self.angle),
                self.y + self.speed * math.sin(self.angle),
            )
            self.collision = wall(game_map, (self.x, self.y), end)
            if self.collision:
                if game_map.get_wall_type(*self.collision) == 5:
                    self.hit_hidden_pos = self.collision
                self.planted = self.weapon_type == "c4"
                self.alive = self.planted
                return
            if not self.loft:
                from .terrain import Terrain
                from .trace import crossings

                land = getattr(game_map, "terrain", None)
                if isinstance(land, Terrain):
                    start = land.floor(self.x, self.y) + self.z
                    from .solids import obstructed

                    stop = (*end, land.floor(*end) + self.z + self.vz)
                    if obstructed(land, (self.x, self.y, start), stop) or any(
                        land.floor(*cell) >= start + t * self.vz
                        for cell, t in crossings((self.x, self.y), end)
                    ):
                        self.planted = self.weapon_type == "c4"
                        self.alive = self.planted
                        return
        if self.loft and not self.planted:
            from .foundry import clear

            land = getattr(game_map, "terrain", None)
            if land is None:
                raise ValueError("Loft requires terrain")
            a, b = self.x, self.y
            height = self.z
            start = land.floor(a, b) + height
            super().update(game_map)
            self.z += land.floor(a, b) - land.floor(self.x, self.y)
            self.alive = (
                self.alive
                and self.z > 0
                and clear(
                    land,
                    a,
                    b,
                    self.x,
                    self.y,
                    start,
                    land.floor(self.x, self.y) + self.z,
                )
            )
            if not self.alive:
                self.x, self.y, self.z = a, b, height
            if self.weapon_type == "c4":
                self.planted = not self.alive
                self.alive = True
            return
        if self.weapon_type != "c4":
            super().update(game_map)
            return
        if self.attached is not None:
            self._follow(game_map, self.attached)
        if not self.planted:
            super().update(game_map)
            self.age += 1
            self.planted = not self.alive or self.age >= 32
            self.alive = True
