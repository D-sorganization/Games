from __future__ import annotations

import logging
import math
from typing import TYPE_CHECKING

from games.shared.constants import COMBO_TIMER_FRAMES, PICKUP_RADIUS_SQ
from games.shared.spatial_grid import SpatialGrid

from . import constants as C  # noqa: N812
from . import hive, impacts, midway
from .combat_actions import credit
from .projectile import Projectile
from .terrain import unsafe
from .trace import exposed

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .map import Map
    from .player import Player

logger = logging.getLogger(__name__)


class EntityManager:
    """Manages game entities (Bots and Projectiles)"""

    def __init__(self) -> None:
        """Initialize the entity manager."""
        self.bots: list[Bot] = []
        self.projectiles: list[Projectile] = []

        # Spatial partitioning for optimized collision detection
        self.spatial_grid: SpatialGrid = SpatialGrid(cell_size=5.0)

    def reset(self) -> None:
        """Clear all entities."""
        self.bots = []
        self.projectiles = []
        self.spatial_grid.clear()

    def add_bot(self, bot: Bot) -> None:
        """Add a bot to the manager."""
        self.bots.append(bot)

    def add_projectile(self, projectile: Projectile) -> None:
        """Add a projectile to the manager."""
        self.projectiles.append(projectile)

    def _update_spatial_grid(self) -> None:
        """Rebuild the spatial grid with current alive bot positions."""
        self.spatial_grid.update([b for b in self.bots if b.alive])

    def get_nearby_bots(self, x: float, y: float, radius: float = 1.0) -> list[Bot]:
        """Get bots near a specific location using the spatial grid."""
        return self.spatial_grid.get_nearby(x, y)

    def update_bots(self, game_map: Map, player: Player, game: Game) -> None:
        """Update all bots."""
        self._update_spatial_grid()

        new_projectiles = []

        for bot in self.bots:
            nearby_bots = self.get_nearby_bots(bot.x, bot.y)
            previous = bot.attack_timer
            target = (
                game.sector.squad.target(game, bot)
                if getattr(game, "squad_mode", False) is True
                and bot.type_data.get("visual_style") != "item"
                else player
            )
            old = bot.x, bot.y
            projectile = bot.update(game_map, target, nearby_bots)
            if unsafe(game_map, bot.x, bot.y):
                bot.x, bot.y = old
            if (
                bot.attack_timer != previous
                and bot.attack_timer == bot.cue_length
                and bot.has_line_of_sight(game_map, target)
            ):
                impacts.warning(game, bot, "windup")
            if projectile:
                if getattr(target, "upper", False) is True:
                    from .foundry import TOP

                    projectile.loft = True
                    land = getattr(game_map, "terrain", None)
                    if land is None:
                        raise ValueError("Upper level requires terrain")
                    rise = TOP - land.floor(bot.x, bot.y)
                    projectile.vz = (
                        rise
                        * projectile.speed
                        / max(0.1, math.hypot(target.x - bot.x, target.y - bot.y))
                    )
                new_projectiles.append(projectile)
                impacts.warning(game, bot, "enemy_shoot")

        self.projectiles.extend(new_projectiles)
        self.cleanup_dead_bots()

    def _trigger_aoe_on_wall_death(self, projectile: Projectile, game: Game) -> None:
        """Trigger AoE effects when a projectile dies by hitting a wall."""
        w_type = getattr(projectile, "weapon_type", "normal")
        if w_type == "diaper":
            game.combat_system.gas.land(
                projectile.x,
                projectile.y,
                projectile.shooter,
                height=max(0.5, projectile.z),
            )
            game.sound_manager.play_sound("poot")
        elif w_type == "snot":
            from .gas import Cloud

            splash = Cloud(projectile.x, projectile.y, height=max(0.5, projectile.z))
            for bot in self.get_active_enemies():
                if splash.covers(game, bot.x, bot.y, 2.6):
                    bot.gel, bot.saturated, bot.gust = 360, True, 0
            game.particle_system.blast(splash.x, splash.y, "snot")
        elif w_type == "plasma":
            game.combat_system.explode_plasma(projectile)
        elif w_type == "rocket":
            game.combat_system.explode_rocket(projectile)
        elif w_type == "freezer":
            game.combat_system.explode_freezer(projectile)
        elif w_type == "pulse":
            game.combat_system.explode_pulse(projectile)
        elif w_type == "bomb":
            game.combat_system.explode_bomb(projectile)

    def _handle_enemy_projectile(
        self, projectile: Projectile, player: Player, game: Game
    ) -> None:
        """Check enemy projectile collision against the player."""
        dx = projectile.x - player.x
        dy = projectile.y - player.y
        z = projectile.z
        if dx * dx + dy * dy >= 0.25:
            return
        from .foundry import TOP
        from .terrain import Terrain
        from .trace import contact

        land = getattr(game.game_map, "terrain", None)
        if isinstance(land, Terrain):
            feet = TOP if player.upper else land.floor(player.x, player.y)
            z += land.floor(projectile.x, projectile.y) - feet
        if player.exposed_to(z) and contact(game, projectile, player):
            old_health = player.health
            impacts.strike(player, projectile.damage, projectile.angle + math.pi)
            if player.health < old_health and (
                getattr(game, "squad_mode", False) is not True or player is game.player
            ):
                game.damage_flash_timer = 10
            projectile.alive = False

    def _handle_player_projectile(
        self, projectile: Projectile, player: Player, game: Game
    ) -> None:
        """Check player projectile collision against nearby bots."""
        if (
            projectile.loft is True
            or projectile.weapon_type in ("slimer", "snot", "diaper")
        ) and projectile.z > 1:
            return
        if projectile.weapon_type == "c4" and projectile.planted:
            return
        potential_targets = self.get_nearby_bots(projectile.x, projectile.y)
        for bot in potential_targets:
            if not bot.alive or getattr(bot, "is_item", False) is True:
                continue
            dx = projectile.x - bot.x
            dy = projectile.y - bot.y
            if dx * dx + dy * dy < PICKUP_RADIUS_SQ and exposed(
                game, (projectile.x, projectile.y), bot
            ):
                if projectile.weapon_type == "c4":
                    projectile.attached = bot
                    projectile.planted = True
                    game.sound_manager.play_sound("reload_pistol")
                    return
                if projectile.weapon_type in ("diaper", "snot"):
                    projectile.alive = False
                    self._trigger_aoe_on_wall_death(projectile, game)
                    return
                if projectile.weapon_type == "slimer":
                    bot.saturated = False
                    bot.gel = 300
                    bot.gust = 0
                    projectile.alive = False
                    return
                if bot.take_damage(projectile.damage):
                    game.sound_manager.play_sound("scream")
                    credit(game, projectile.shooter)
                    game.kill_combo_count += 1
                    game.kill_combo_timer = COMBO_TIMER_FRAMES
                    game.last_death_pos = (bot.x, bot.y)
                game.particle_system.add_explosion(
                    C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT // 2, count=5
                )
                projectile.alive = False
                self._trigger_aoe_on_wall_death(projectile, game)
                break

    def update_projectiles(self, game_map: Map, player: Player, game: Game) -> None:
        """Update all projectiles."""
        for projectile in self.projectiles[:]:
            if projectile.weapon_type == "minigun" and projectile.speed > 0.45:
                speed = projectile.speed
                vz = projectile.vz
                steps = math.ceil(speed / 0.45)
                projectile.speed = speed / steps
                projectile.vz = vz / steps
                try:
                    for _ in range(steps):
                        self._advance(projectile, game_map, player, game)
                        if not projectile.alive:
                            break
                finally:
                    projectile.speed = speed
                    projectile.vz = vz
            else:
                self._advance(projectile, game_map, player, game)
        self.projectiles = [p for p in self.projectiles if p.alive]

    def _advance(
        self, projectile: Projectile, game_map: Map, player: Player, game: Game
    ) -> None:
        if isinstance(projectile, midway.Trick):
            midway.advance(game, projectile)
            return
        if projectile.weapon_type in ("bee", "hive"):
            hive.advance(game, projectile)
            return
        was_alive = projectile.alive
        projectile.update(game_map)
        if was_alive and not projectile.alive:
            if projectile.is_player:
                from .foundry import impact

                if isinstance(projectile.collision, tuple):
                    from . import scars

                    a = projectile.angle
                    x, y = projectile.x, projectile.y
                    end = (
                        x + projectile.speed * math.cos(a),
                        y + projectile.speed * math.sin(a),
                    )
                    scars.stamp(game, (x, y), end, projectile.z, projectile.weapon_type)
                    impact(game, *projectile.collision, projectile.damage)
            self._trigger_aoe_on_wall_death(projectile, game)
        if projectile.alive:
            if not projectile.is_player:
                targets = (
                    game.sector.squad.nearby(game, projectile.x, projectile.y)
                    if getattr(game, "squad_mode", False) is True
                    else [player]
                )
                for body in targets:
                    self._handle_enemy_projectile(projectile, body, game)
                    if not projectile.alive:
                        break
            else:
                self._handle_player_projectile(projectile, player, game)

    def cleanup_dead_bots(self) -> None:
        """Remove fully disintegrated bots."""
        self.bots = [b for b in self.bots if not b.removed]

    def get_active_enemies(self) -> list[Bot]:
        """Return list of alive enemies (excluding items)."""
        return [
            b
            for b in self.bots
            if b.alive and b.type_data.get("visual_style") != "item"
        ]

    def get_nearest_enemy_distance(self, x: float, y: float) -> float:
        """Get the distance to the nearest enemy."""
        min_dist_sq = float("inf")

        for bot in self.bots:
            if bot.alive:
                dx = bot.x - x
                dy = bot.y - y
                d_sq = dx * dx + dy * dy
                if d_sq < min_dist_sq:
                    min_dist_sq = d_sq

        return float(min_dist_sq**0.5 if min_dist_sq != float("inf") else float("inf"))
