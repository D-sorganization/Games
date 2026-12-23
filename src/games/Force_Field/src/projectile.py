from __future__ import annotations

import math
from typing import TYPE_CHECKING

from games.shared.projectile_base import ProjectileBase

if TYPE_CHECKING:
    from games.shared.interfaces import Map

    from .bot import Bot
    from .player import Player


class Projectile(ProjectileBase):
    """Projectile shot by bots or player."""

    attached: Bot | None = None
    shooter = ""
    planted = False
    age = 0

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
        if isinstance(land, Terrain) and not arena.is_wall(x, y):
            self.z += land.floor(self.x, self.y) - land.floor(x, y)
        if self.z <= 0 or self.age >= 100:
            self.alive = False
            return
        if arena.is_wall(x, y) and (
            self.z <= 1 or not (1 <= x < arena.size - 1 and 1 <= y < arena.size - 1)
        ):
            self.alive = False
            return
        self.x, self.y = x, y

    def update(self, game_map: Map) -> None:
        if not self.alive:
            return
        if self.weapon_type in ("slimer", "snot", "diaper") and self.gravity:
            self._arc(game_map)
            return
        if self.weapon_type != "c4":
            super().update(game_map)
            return
        if self.attached is not None:
            self.x, self.y = self.attached.x, self.attached.y
        if not self.planted:
            super().update(game_map)
            self.age += 1
            self.planted = not self.alive or self.age >= 32
            self.alive = True
