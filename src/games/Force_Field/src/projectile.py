from __future__ import annotations

from typing import TYPE_CHECKING

from games.shared.projectile_base import ProjectileBase

if TYPE_CHECKING:
    from games.shared.interfaces import Map

    from .bot import Bot


class Projectile(ProjectileBase):
    """Projectile shot by bots or player."""

    attached: Bot | None = None
    shooter = ""
    planted = False
    age = 0

    def update(self, game_map: Map) -> None:
        if not self.alive:
            return
        if self.weapon_type != "c4":
            super().update(game_map)
            if self.weapon_type in ("snot", "diaper"):
                self.age += 1
                if self.z <= 0 or self.age >= 40:
                    self.alive = False
            return
        if self.attached is not None:
            self.x, self.y = self.attached.x, self.attached.y
        if not self.planted:
            super().update(game_map)
            self.age += 1
            self.planted = not self.alive or self.age >= 32
            self.alive = True
