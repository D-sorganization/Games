"""Weapon firing, hit detection, and damage application for Force Field.

Explosion/AoE helpers live in combat_system_explosions.py
(_CombatSystemExplosionsMixin).
"""

from __future__ import annotations

import logging
import math
import random
from typing import TYPE_CHECKING

import pygame

from games.shared.constants import COMBO_TIMER_FRAMES

from . import constants as C
from . import hive, midway
from .combat_actions import credit
from .combat_system_explosions import _CombatSystemExplosionsMixin
from .gas import Gas
from .projectile import Projectile
from .terrain import has_line_of_sight

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .player import Player

logger = logging.getLogger(__name__)


class CombatSystem(_CombatSystemExplosionsMixin):
    """Handles weapon firing, hit detection, and damage application."""

    def __init__(self, game: Game):
        self.game = game
        self.gas = Gas()

    @property
    def player(self) -> Player:
        """Return the active player, raising ValueError if none exists."""
        if self.game.player is None:
            raise ValueError("Player is None")
        return self.game.player

    _FIRE_DISPATCH: dict[str, str] = {
        "hitscan": "_fire_hitscan",
        "projectile": "_fire_projectile",
        "spread": "_fire_spread",
        "beam": "_fire_beam",
        "burst": "_fire_burst",
    }

    _RECOIL: dict[str, float] = {
        "minigun": 0.5,
        "shotgun": 4.0,
        "rocket": 5.0,
    }

    UNSHIELDED = ("bands", "snot", "slimer", "blower", "polesaw")

    def secondary_blocker(self) -> str:
        """Shared read-only detonation prerequisites for the trigger and visor."""
        name = self.player.current_weapon
        if name == "bubble" and not midway.trapped(self.game):
            return "Trap a target first"
        if name == "c4" and not any(
            c.alive and c.weapon_type == "c4"
            for c in self.game.entity_manager.projectiles
        ):
            return "Plant a charge first"
        if name in ("boozer", "diaper") and not self.gas.primed(self.game):
            return (
                "Land a diaper first" if name == "diaper" else "Release a cloud first"
            )
        if name not in self.UNSHIELDED and not self.player.can_arm_field():
            return "Field recharging"
        return ""

    def fire_weapon(self, is_secondary: bool = False) -> None:
        """Handle weapon firing via data-driven dispatch."""
        weapon_name = self.player.current_weapon
        weapon_data = C.WEAPONS[weapon_name]

        if not is_secondary and weapon_name not in ("boozer", "blower", "polesaw"):
            from .targeting import align

            if (
                weapon_name not in ("slimer", "diaper", "snot")
                or abs(self.player.pitch) < 25
            ):
                align(self.game)
        if is_secondary and weapon_name not in self.UNSHIELDED:
            reason = self.secondary_blocker()
            if reason or not self.player.arm_field():
                self.player.secondary_cooldown = 0
                self.game.add_message(reason or "Field recharging", C.YELLOW)
                return
        self.player.last_fired = weapon_name
        self.player.alt_shot = int(weapon_data["cooldown"]) if is_secondary else 0
        # Recoil Effect
        if self.player.zoomed:
            recoil_amount = 0.5
        else:
            recoil_amount = self._RECOIL.get(weapon_name, 2.0)
        self.player.pitch += recoil_amount

        if self._use_tool(weapon_name, is_secondary):
            return
        # Sound
        self.game.sound_manager.play_sound(f"shoot_{weapon_name}")

        if is_secondary:
            self.check_shot_hit(is_secondary=True)
            return

        fire_mode = weapon_data.get("fire_mode", "hitscan")
        handler = getattr(self, self._FIRE_DISPATCH[fire_mode])
        handler(weapon_data, weapon_name)

    def _use_tool(self, name: str, secondary: bool) -> bool:
        if name in midway.MIDWAY:
            midway.fire(self.game, name, secondary)
        elif name in ("magnet", "prism"):
            from .poles import discharge

            target, _, _ = self._find_closest_bot(
                self.player.angle, C.WEAPONS[name]["range"]
            )
            discharge(self.game, name, target, secondary)
        elif name == "lightning":
            from .storm import strike

            target, _, _ = self._find_closest_bot(
                self.player.angle, C.WEAPONS[name]["range"]
            )
            strike(self.game, target, secondary)
        elif name == "bands":
            self.game.sound_manager.play_sound("shoot_bands")
            data = C.WEAPONS[name]
            for i in range(-4, 5) if secondary else range(1):
                self._launch(
                    Projectile(
                        self.player.x,
                        self.player.y,
                        self.player.angle + i * 0.056,
                        data["damage"],
                        data["projectile_speed"],
                        True,
                        ((255, 82, 55), (85, 255, 149), (255, 206, 47))[i % 3],
                        0.21,
                        "bands",
                    )
                )
        elif name == "diaper" and secondary:
            self.gas.ignite(self.game)
        elif name in ("snot", "diaper"):
            self.launch_payload(self.player, self.game.hero, secondary)
        elif name == "hive":
            hive.launch(self.game, secondary)
        elif name == "boozer":
            if secondary:
                self.gas.ignite(self.game)
            else:
                self.gas.release(self.game)
        elif name == "c4" and secondary:
            self._detonate()
        elif name == "slimer" and secondary:
            self.game.sound_manager.play_sound("shoot_flamethrower")
            for _ in range(5):
                self._fire_flamethrower()
        elif name in ("blower", "polesaw"):
            self._sweep(name, secondary)
        else:
            return False
        return True

    def launch_payload(self, actor: Player, shooter: str, spread: bool) -> None:
        name = actor.current_weapon
        if name not in ("snot", "diaper") or (spread and name != "snot"):
            raise ValueError("Unknown payload")
        data = C.WEAPONS[name]
        self.game.sound_manager.play_sound(f"shoot_{name}")
        for offset in (-0.18, 0, 0.18) if spread else (0,):
            shot = Projectile(
                actor.x,
                actor.y,
                actor.angle + offset,
                data["damage"],
                float(data["projectile_speed"]),
                True,
                data["projectile_color"],
                0.28,
                name,
            )
            shot.shooter = shooter
            shot.lob(actor)
            self.game.entity_manager.add_projectile(shot)

    def hazard_hit(self, bot: Bot, damage: int, shooter: str = "") -> None:
        if bot.take_damage(damage):
            self._handle_kill(bot, shooter)

    def _detonate(self) -> None:
        for charge in self.game.entity_manager.projectiles:
            if charge.weapon_type != "c4" or not charge.alive:
                continue
            from .foundry import impact

            for x, y in list(
                getattr(getattr(self.game.game_map, "terrain", None), "crates", {})
            ):
                if math.hypot(x + 0.5 - charge.x, y + 0.5 - charge.y) < 2.5:
                    impact(self.game, x, y, 100)
            charge.alive = False
            self.game.particle_system.blast(charge.x, charge.y, "c4")
            self.game.sound_manager.play_sound("boom_real")
            self.game.screen_shake = 8
            for bot in self.game.entity_manager.get_active_enemies():
                distance = math.hypot(bot.x - charge.x, bot.y - charge.y)
                if distance < 5 and has_line_of_sight(
                    charge.x,
                    charge.y,
                    bot.x,
                    bot.y,
                    self.game.game_map,
                    source_height=charge.z,
                ):
                    self.hazard_hit(
                        bot, int(charge.damage * (1 - distance / 5)), charge.shooter
                    )

    def _sweep(self, name: str, secondary: bool) -> None:
        player = self.player
        wind = name == "blower"
        self.game.sound_manager.play_sound("music_wind" if wind else "shoot_minigun")
        if wind and secondary:
            for _ in range(12):
                player.move(self.game.game_map, [], False, 0.32)
            return
        reach = player.get_current_weapon_range()
        arc = 0.58 if wind else (1.5 if secondary else 0.38)
        for bot in self.game.entity_manager.get_active_enemies():
            dx, dy = bot.x - player.x, bot.y - player.y
            angle = math.atan2(dy, dx)
            if (
                math.hypot(dx, dy) > reach
                or abs(math.remainder(angle - player.angle, math.tau)) > arc
            ):
                continue
            if not bot.has_line_of_sight(self.game.game_map, player):
                continue
            if wind:
                bot.gust, bot.gust_angle = 1.25, angle
            if bot.take_damage(player.get_current_weapon_damage()):
                self._handle_kill(bot)

    def _fire_hitscan(self, weapon_data: dict, weapon_name: str) -> None:
        """Fire a single hitscan ray."""
        self.check_shot_hit(is_secondary=False)

    def _fire_projectile(self, weapon_data: dict, weapon_name: str) -> None:
        """Spawn a projectile, delegating to weapon-specific handlers."""
        _projectile_handlers = {
            "plasma": self._fire_plasma,
            "pulse": self._fire_pulse,
            "rocket": self._fire_rocket,
            "flamethrower": self._fire_flamethrower,
            "freezer": self._fire_freezer,
        }
        handler = _projectile_handlers.get(weapon_name)
        if handler:
            handler()
        else:
            self._fire_generic_projectile(weapon_data, weapon_name)

    def _fire_generic_projectile(self, weapon_data: dict, weapon_name: str) -> None:
        """Fallback projectile spawner for weapons without a specific handler."""
        p = Projectile(
            self.player.x,
            self.player.y,
            self.player.angle,
            speed=float(weapon_data.get("projectile_speed", 0.5)),
            damage=self.player.get_current_weapon_damage(),
            is_player=True,
            color=weapon_data.get("projectile_color", (0, 255, 255)),
            size=0.3,
            weapon_type=weapon_name,
        )
        if weapon_name == "slimer":
            p.lob(self.player)
        self._launch(p)

    def _fire_spread(self, weapon_data: dict, weapon_name: str) -> None:
        """Fire multiple pellets with spread."""
        pellets = int(weapon_data.get("pellets", 8))
        spread = float(weapon_data.get("spread", 0.15))
        for _ in range(pellets):
            angle_off = random.uniform(-spread, spread)
            self.check_shot_hit(angle_offset=angle_off)

    def _fire_beam(self, weapon_data: dict, weapon_name: str) -> None:
        """Fire a hitscan beam with visual trail."""
        self.check_shot_hit(is_secondary=False, is_laser=True)

    def _fire_burst(self, weapon_data: dict, weapon_name: str) -> None:
        """Fire a burst of fast projectiles via minigun handler."""
        self._fire_minigun()

    def _launch(self, p: Projectile) -> None:
        p.shooter = self.game.hero
        if getattr(self.player, "upper", False) is True:
            from .foundry import TOP

            p.loft = True
            p.z += TOP - self.game.game_map.terrain.floor(p.x, p.y)
            if not p.gravity:
                p.vz = p.speed * min(-0.1, self.player.pitch / 720)
        self.game.entity_manager.add_projectile(p)

    def _fire_plasma(self) -> None:
        p = Projectile(
            self.player.x,
            self.player.y,
            self.player.angle,
            speed=float(C.WEAPONS["plasma"].get("projectile_speed", 0.5)),
            damage=self.player.get_current_weapon_damage(),
            is_player=True,
            color=C.WEAPONS["plasma"].get("projectile_color", (0, 255, 255)),
            size=0.225,
            weapon_type="plasma",
        )
        self._launch(p)

    def _fire_pulse(self) -> None:
        p = Projectile(
            self.player.x,
            self.player.y,
            self.player.angle,
            speed=float(C.WEAPONS["pulse"].get("projectile_speed", 0.6)),
            damage=self.player.get_current_weapon_damage(),
            is_player=True,
            color=C.WEAPONS["pulse"].get("projectile_color", (100, 100, 255)),
            size=0.3,
            weapon_type="pulse",
        )
        self._launch(p)

    def _fire_rocket(self) -> None:
        p = Projectile(
            self.player.x,
            self.player.y,
            self.player.angle,
            speed=float(C.WEAPONS["rocket"].get("projectile_speed", 0.3)),
            damage=self.player.get_current_weapon_damage(),
            is_player=True,
            color=C.WEAPONS["rocket"].get("projectile_color", (255, 100, 0)),
            size=0.6,
            weapon_type="rocket",
        )
        self._launch(p)

    def _fire_flamethrower(self) -> None:
        damage = self.player.get_current_weapon_damage()
        # Spawn multiple flame particles
        for _ in range(2):
            angle_off = random.uniform(-0.15, 0.15)
            final_angle = self.player.angle + angle_off
            speed = float(C.WEAPONS["flamethrower"].get("projectile_speed", 0.35))

            # Add slight speed variation
            speed *= random.uniform(0.8, 1.2)

            p = Projectile(
                self.player.x,
                self.player.y,
                final_angle,
                damage,
                speed=speed,
                is_player=True,
                color=C.WEAPONS["flamethrower"].get("projectile_color", (255, 140, 0)),
                size=0.4,
                weapon_type="flamethrower",
            )
            self._launch(p)

    def _fire_freezer(self) -> None:
        damage = self.player.get_current_weapon_damage()
        angle_off = random.uniform(-0.05, 0.05)
        final_angle = self.player.angle + angle_off
        speed = float(C.WEAPONS["freezer"].get("projectile_speed", 0.4))

        p = Projectile(
            self.player.x,
            self.player.y,
            final_angle,
            damage,
            speed=speed,
            is_player=True,
            color=C.WEAPONS["freezer"].get("projectile_color", (200, 255, 255)),
            size=0.25,
            weapon_type="freezer",
        )
        self._launch(p)

    def _fire_minigun(self) -> None:
        damage = self.player.get_current_weapon_damage()
        num_bullets = 3
        for _ in range(num_bullets):
            angle_off = random.uniform(-0.15, 0.15)
            final_angle = self.player.angle + angle_off

            p = Projectile(
                self.player.x,
                self.player.y,
                final_angle,
                damage,
                speed=2.0,
                is_player=True,
                color=(255, 255, 0),
                size=0.1,
                weapon_type="minigun",
            )
            self._launch(p)

        self.game.particle_system.add_explosion(
            C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT // 2, count=8, color=(255, 255, 0)
        )

    def _find_closest_bot(
        self,
        aim_angle: float,
        wall_dist: float,
    ) -> tuple[Bot | None, float, bool]:
        """Scan all alive bots and return the closest one in the aim cone.

        Returns:
            (closest_bot, closest_dist, is_headshot)
        """
        closest_bot = None
        closest_dist = float("inf")
        is_headshot = False
        wall_dist_sq = wall_dist * wall_dist

        for bot in self.game.bots:
            if not bot.alive or getattr(bot, "is_item", False) is True:
                continue
            dx = bot.x - self.player.x
            dy = bot.y - self.player.y
            dist_sq = dx * dx + dy * dy
            if dist_sq > wall_dist_sq:
                continue
            distance = math.sqrt(dist_sq)
            bot_angle = math.atan2(dy, dx)
            angle = bot_angle if bot_angle >= 0 else bot_angle + 2 * math.pi
            angle_diff = abs(angle - aim_angle)
            if angle_diff > math.pi:
                angle_diff = 2 * math.pi - angle_diff
            if (
                angle_diff < 0.15
                and distance < closest_dist
                and bot.has_line_of_sight(self.game.game_map, self.player)
            ):
                closest_bot = bot
                closest_dist = distance
                is_headshot = angle_diff < C.HEADSHOT_THRESHOLD

        return closest_bot, closest_dist, is_headshot

    def check_shot_hit(
        self,
        is_secondary: bool = False,
        angle_offset: float = 0.0,
        is_laser: bool = False,
    ) -> None:
        """Check if player's shot hit a bot"""
        if not (self.game.raycaster is not None):
            raise ValueError("DbC Blocked: Precondition failed.")

        weapon_range = self.player.get_current_weapon_range()
        if is_secondary:
            weapon_range = 100

        weapon_damage = self.player.get_current_weapon_damage()
        aim_angle, wall_dist = self._compute_aim_and_wall_dist(
            angle_offset, weapon_range
        )
        closest_bot, closest_dist, is_headshot = self._find_closest_bot(
            aim_angle, wall_dist
        )

        if closest_bot is None and wall_dist < weapon_range:
            from . import scars
            from .foundry import impact

            reach = wall_dist + 0.001
            p = self.player
            end = (p.x + reach * math.cos(aim_angle), p.y + reach * math.sin(aim_angle))
            height = 0.5 + p.eye_offset + wall_dist * p.pitch / 720
            if p.upper is True:
                from .solids import TOP

                height += TOP - self.game.game_map.terrain.floor(p.x, p.y)
            scars.stamp(self.game, (p.x, p.y), end, height, p.current_weapon)
            impact(self.game, *end, weapon_damage)
        if is_secondary:
            self._handle_secondary_hit(closest_bot, closest_dist, wall_dist)
            return

        if is_laser:
            self.game.particle_system.add_laser(
                start=(C.SCREEN_WIDTH - 200, C.SCREEN_HEIGHT - 180),
                end=(C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT // 2),
                color=(255, 0, 0),
                timer=5,
                width=3,
            )

        if closest_bot:
            self._apply_damage(
                closest_bot, closest_dist, weapon_range, weapon_damage, is_headshot
            )

    def _compute_aim_and_wall_dist(
        self, angle_offset: float, weapon_range: float
    ) -> tuple[float, float]:
        """Compute spread-adjusted aim angle and clamped wall distance."""
        current_spread = C.SPREAD_ZOOM if self.player.zoomed else C.SPREAD_BASE
        if angle_offset == 0.0:
            spread_offset = random.uniform(-current_spread, current_spread)
            aim_angle = self.player.angle + spread_offset
        else:
            aim_angle = self.player.angle + angle_offset
        aim_angle %= 2 * math.pi

        wall_dist, _, _, _, _ = self.game.raycaster.cast_ray(
            self.player.x, self.player.y, aim_angle
        )
        if wall_dist > weapon_range:
            wall_dist = float(weapon_range)
        return aim_angle, wall_dist

    def _handle_secondary_hit(
        self, closest_bot: Bot | None, closest_dist: float, wall_dist: float
    ) -> None:
        impact_dist = wall_dist
        if closest_bot and closest_dist < wall_dist:
            impact_dist = closest_dist

        ray_angle = self.player.angle
        impact_x = self.player.x + math.cos(ray_angle) * impact_dist
        impact_y = self.player.y + math.sin(ray_angle) * impact_dist

        try:
            self.explode_laser(impact_x, impact_y)
        except (ValueError, AttributeError, pygame.error):
            logger.exception("Error in explode_laser")

        self.game.particle_system.add_laser(
            start=(C.SCREEN_WIDTH - 200, C.SCREEN_HEIGHT - 180),
            end=(C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT // 2),
            color=(0, 255, 255),
            timer=C.LASER_DURATION,
            width=C.LASER_WIDTH,
        )

    def _add_blood_particles(self, bot: Bot) -> None:
        """Spawn blood splatter particles for a hit bot."""
        blood_color = (200, 0, 0)
        if bot.enemy_type in ["ball", "minigunner"]:
            blood_color = (20, 20, 20)
        elif bot.enemy_type == "demon":
            blood_color = (0, 200, 0)
        for _ in range(15):
            speed = random.uniform(2, 8)
            angle = random.uniform(0, 2 * math.pi)
            self.game.particle_system.add_particle(
                x=C.SCREEN_WIDTH // 2,
                y=C.SCREEN_HEIGHT // 2,
                dx=math.cos(angle) * speed,
                dy=math.sin(angle) * speed,
                color=blood_color,
                timer=random.randint(20, 40),
                size=random.randint(3, 6),
                gravity=0.2,
            )

    def _apply_damage(
        self,
        bot: Bot,
        distance: float,
        weapon_range: float,
        base_damage: int,
        is_headshot: bool,
    ) -> None:
        final_damage = self._compute_final_damage(
            bot, distance, weapon_range, base_damage
        )
        self.player.impact_ticks = 9
        previous = bot.health
        bot.take_damage(final_damage, is_headshot=is_headshot)

        if self.game.show_damage:
            self.game.damage_texts.append(
                {
                    "x": C.SCREEN_WIDTH // 2 + random.randint(-20, 20),
                    "y": C.SCREEN_HEIGHT // 2 - 50,
                    "text": str(previous - bot.health) + ("!" if is_headshot else ""),
                    "color": C.RED if is_headshot else C.DAMAGE_TEXT_COLOR,
                    "timer": 60,
                    "vy": -1.0,
                }
            )

        self.game.particle_system.add_explosion(
            C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT // 2, count=5
        )
        self._add_blood_particles(bot)

        if not bot.alive:
            self._handle_kill(bot)

    def _compute_final_damage(
        self,
        bot: Bot,
        distance: float,
        weapon_range: float,
        base_damage: int,
    ) -> int:
        """Calculate range- and accuracy-adjusted damage for a hit."""
        range_factor = max(0.3, 1.0 - (distance / weapon_range))
        dx = bot.x - self.player.x
        dy = bot.y - self.player.y
        bot_angle = math.atan2(dy, dx)
        angle = bot_angle if bot_angle >= 0 else bot_angle + 2 * math.pi
        angle_diff = abs(angle - self.player.angle)
        if angle_diff > math.pi:
            angle_diff = 2 * math.pi - angle_diff
        accuracy_factor = max(0.5, 1.0 - (angle_diff / 0.15))
        return int(base_damage * range_factor * accuracy_factor)

    def _handle_kill(self, bot: Bot, shooter: str = "") -> None:  # type: ignore
        credit(self.game, shooter)
        self.game.kill_combo_count += 1
        self.game.kill_combo_timer = COMBO_TIMER_FRAMES
        self.game.last_death_pos = (bot.x, bot.y)
        self.game.sound_manager.play_sound("scream")
        self.game.event_bus.emit("bot_killed", x=bot.x, y=bot.y)

    # Explosion methods are inherited from _CombatSystemExplosionsMixin
    # (see combat_system_explosions.py).
