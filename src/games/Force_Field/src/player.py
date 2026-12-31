from __future__ import annotations

import math
from collections.abc import Callable
from typing import TYPE_CHECKING

from games.shared.player_base import PlayerBase

from . import constants as C  # noqa: N812

if TYPE_CHECKING:
    from .bot import Bot
    from .impacts import Direction
    from .map import Map


class Player(PlayerBase):
    """Player with position, rotation, and shooting capabilities"""

    camera_origin: tuple[float, float] | None = None
    upper = False
    falling = 0
    foothold = (1.5, 1.5)
    health: int
    alive: bool
    pitch: float
    impact_sound: Callable[[str], None] | None = None

    def __init__(self, x: float, y: float, angle: float):
        """Initialize player"""
        super().__init__(x, y, angle, C.WEAPONS, C)

        self.bob_phase = 0.0

        # Dash Constants
        self.DASH_SPEED_MULT = 2.5
        self.DASH_STAMINA_COST = 20
        self.DASH_DURATION = 10
        self.DASH_COOLDOWN = 60

        # Melee attack system
        self.melee_cooldown = 0
        self.melee_active = False
        self.melee_timer = 0

        # Invincibility system
        self.reset_respawn()

        # Weapon Sway / Turn tracking
        self.sway_timer = 0

        # Dash mechanics
        self.dash_cooldown = 0
        self.dash_active = False
        self.dash_timer = 0

        # Visual Effects
        self.damage_flash_timer = 0

    def reset_respawn(self) -> None:
        """Protect a fresh spawn and cancel any pending delayed resurrection."""
        self.upper = False
        self.support = 0.0
        self.directions: list[Direction] = []
        self.invincible = True
        self.invincibility_timer = 300
        self.respawn_delay = 0
        self.respawning = False
        self.headroom = float("inf")
        self.field_lock = 0
        self.alt_shot = 0
        self.impact_ticks = 0
        self.absorb_ticks = 0
        self.damage_flash_timer = 0
        self.last_fired = self.current_weapon
        self.elevation = self.vertical_speed = self.duck_depth = 0.0
        self.crouched = False
        self.zoomed = False
        self.pitch = 0.0

    def move(
        self,
        game_map: Map,
        bots: list[Bot],
        forward: bool = True,
        speed: float = C.PLAYER_SPEED,
    ) -> None:
        self._travel(game_map, bots, self.angle, speed if forward else -speed)

    def strafe(
        self,
        game_map: Map,
        bots: list[Bot],
        right: bool = True,
        speed: float = C.PLAYER_SPEED,
    ) -> None:
        self._travel(
            game_map, bots, self.angle + math.pi / 2, speed if right else -speed
        )

    def _travel(
        self, game_map: Map, bots: list[Bot], angle: float, speed: float
    ) -> None:
        """Overlaps cannot cage us. Dash passes mobs but still checks walls."""
        from games.shared.utils import try_move_entity

        from .solids import (
            BODY_RADIUS,
            Footprint,
            cuts_corner,
            pier_collision,
            tower_collision,
        )

        if self.falling:
            return
        blockers = []
        if self.upper or self.elevation > 0.5:
            bots = []
        if self.dash_active:
            speed *= C.DASH_SPEED_MULT
        else:
            if self.zoomed or self.shield_active or self.crouched:
                speed *= 0.55
            for bot in bots:
                if not bot.alive or bot.enemy_type.startswith(
                    ("pickup_", "health_", "ammo_", "bomb_")
                ):
                    continue
                if (bot.x - self.x) ** 2 + (bot.y - self.y) ** 2 >= 0.25:
                    blockers.append(bot)
        steps = max(1, math.ceil(abs(speed) / 0.5))
        dx, dy = math.cos(angle) * speed / steps, math.sin(angle) * speed / steps
        walls = Footprint(game_map)
        for _ in range(steps):
            # Test the leading edge on each axis so the other remains free to slide.
            x, y = self.x, self.y
            try_move_entity(self, dx, dy, walls, blockers, radius=0.5)
            if cuts_corner(game_map, x, y, self.x, self.y, BODY_RADIUS):
                # The first axis was already checked by try_move_entity.
                self.y = y
            from .foundry import traverse
            from .terrain import Terrain

            land = getattr(game_map, "terrain", None)
            prior = self.upper, self.elevation
            if isinstance(land, Terrain) and land.site:
                traverse(land, self, x, y)
                previous = (x, y) if prior[0] and self.upper else None
                if tower_collision(land, self, previous) or pier_collision(land, self):
                    self.x, self.y = x, y
                    self.upper, self.elevation = prior
            self.check_clearance(game_map)
            if self.headroom < self.elevation + 0.8 - self.duck_depth:
                self.x, self.y = x, y
                self.upper, self.elevation = prior
                self.check_clearance(game_map)

    FIELD_PULSE = 36

    def can_arm_field(self) -> bool:
        return self.shield_timer >= self.FIELD_PULSE

    def arm_field(self) -> bool:
        """Require sufficient energy for the entire automatic shield pulse."""
        if not self.can_arm_field():
            return False
        self.field_lock = self.FIELD_PULSE
        self.shield_recharge_delay = 0
        self.shield_active = True
        return True

    def set_shield(self, active: bool) -> None:
        super().set_shield(active or self.field_lock > 0)

    def check_clearance(self, arena: Map) -> None:
        self.support = 0.0
        if isinstance(getattr(arena, "ceilings", None), dict):
            from .solids import TOP, upper_clearance, upper_support

            if self.upper:
                self.support = upper_support(
                    arena.terrain, self.x, self.y, self.elevation
                )
                self.headroom = upper_clearance(arena.terrain, self.x, self.y)
                return
            self.headroom = arena.headroom(self.x, self.y)
            if (
                not self.upper
                and self.elevation > 0.75
                and getattr(arena, "terrain", None)
            ):
                self.headroom = arena.ceilings.get((int(self.x), int(self.y)), math.inf)
            land = getattr(arena, "terrain", None)
            if land and land.site:
                canopy = upper_clearance(land, self.x, self.y)
                if math.isfinite(canopy):
                    self.headroom = min(
                        self.headroom, TOP + canopy - land.floor(self.x, self.y)
                    )

    def jump(self, arena: Map | None = None) -> bool:
        """A grounded takeoff always leaves the crouched stance."""
        if arena is not None:
            self.check_clearance(arena)
        if (
            self.headroom <= 0.8 + self.support
            or self.falling
            or not self.alive
            or self.elevation > self.support + 1e-6
            or self.vertical_speed > 0
        ):
            return False
        self.crouched = False
        self.vertical_speed = 0.076
        return True

    def duck(self, held: bool) -> None:
        self.crouched = (
            (held or self.headroom < 0.8)
            and self.elevation == self.support
            and self.vertical_speed == 0
        )

    def _update_height(self) -> None:
        self.elevation = max(self.support, self.elevation + self.vertical_speed)
        if self.elevation + 0.8 > self.headroom:
            self.elevation = max(0.0, self.headroom - 0.8)
            self.vertical_speed = min(0.0, self.vertical_speed)
        self.vertical_speed = (
            self.vertical_speed - 0.0045 if self.elevation > self.support else 0
        )
        self.duck_depth = max(
            0.0, min(0.36, self.duck_depth + (0.06 if self.crouched else -0.06))
        )

    @property
    def eye_offset(self) -> float:
        return self.elevation - self.duck_depth

    def exposed_to(self, height: float) -> bool:
        return self.elevation <= height <= self.elevation + 0.8 - self.duck_depth

    def dash(self) -> None:
        """Attempt to perform a dash."""
        if self.dash_cooldown <= 0 and self.stamina >= C.DASH_STAMINA_COST:
            self.stamina -= C.DASH_STAMINA_COST
            self.dash_active = True
            self.dash_timer = C.DASH_DURATION
            self.dash_cooldown = C.DASH_COOLDOWN
            self.stamina_recharge_delay = C.DASH_COOLDOWN

    def melee_attack(self) -> bool:
        """Execute melee attack"""
        if self.melee_cooldown <= 0:
            self.melee_cooldown = 30
            self.melee_active = True
            self.melee_timer = 15
            return True
        return False

    def take_damage(self, damage: int) -> bool:
        """Take damage and return True if player died"""
        if self.shield_active and self.alive:
            if self.impact_sound and not self.absorb_ticks:
                self.impact_sound("field_hit")
            self.absorb_ticks = 12
            self.damage_flash_timer = 0
            return False
        if self.invincible or not self.alive or self.god_mode:
            return False

        self.absorb_ticks = 0
        if self.impact_sound and not self.damage_flash_timer:
            self.impact_sound("oww")
        self.health -= damage
        self.damage_flash_timer = 15

        if self.health <= 0:
            self.health = 0
            self.alive = False
            self.respawning = True
            self.respawn_delay = 180
            return True
        return False

    def _update_bob_and_sway(self) -> None:
        """Update head bob and idle sway, then constrain pitch."""
        if self.is_moving:
            bob_speed = 0.15 if self.dash_active else 0.1
            self.bob_phase += bob_speed
        else:
            target_phase = round(self.bob_phase / math.pi) * math.pi
            self.bob_phase = self.bob_phase * 0.9 + target_phase * 0.1
        self.pitch = max(-C.PITCH_LIMIT, min(C.PITCH_LIMIT, self.pitch))

    def _update_dash_and_melee(self) -> None:
        """Tick dash timer/cooldown and melee timer/cooldown."""
        if self.dash_active:
            self.dash_timer -= 1
            if self.dash_timer <= 0:
                self.dash_active = False
        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1
        if self.melee_cooldown > 0:
            self.melee_cooldown -= 1
        if self.melee_timer > 0:
            self.melee_timer -= 1
            if self.melee_timer <= 0:
                self.melee_active = False

    def _update_respawn(self) -> None:
        """Tick invincibility, respawn delay, and damage flash timers."""
        if self.invincibility_timer > 0:
            self.invincibility_timer -= 1
            if self.invincibility_timer <= 0:
                self.invincible = False
        if self.respawn_delay > 0:
            self.respawn_delay -= 1
            if self.respawn_delay <= 0:
                self.respawning = False
                self.alive = True
                self.health = self.max_health
                self.invincible = True
                self.invincibility_timer = 300
        if self.damage_flash_timer > 0:
            self.damage_flash_timer -= 1

    def update(self) -> None:
        """Update player state (timers, etc)"""
        self.field_lock = max(0, self.field_lock - 1)
        if self.directions:
            for marker in self.directions:
                marker.remaining -= 1
            self.directions = [
                marker for marker in self.directions if marker.remaining > 0
            ]
        self.absorb_ticks = max(0, self.absorb_ticks - 1)
        self.impact_ticks = max(0, self.impact_ticks - 1)
        self.alt_shot = max(0, self.alt_shot - 1)
        self._update_height()
        self.update_timers()
        self._update_bob_and_sway()
        self._update_dash_and_melee()
        self._update_respawn()
        self.update_weapon_state()
