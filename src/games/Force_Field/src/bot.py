from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

from games.shared.constants import DEATH_ANIMATION_FRAMES, DISINTEGRATE_FRAMES

from . import constants as C  # noqa: N812
from .bot_behaviors import BotBehaviorMixin
from .projectile import Projectile
from .solids import walkable
from .terrain import has_line_of_sight

if TYPE_CHECKING:
    from .custom_types import EnemyData
    from .map import Map
    from .player import Player


class Bot(BotBehaviorMixin):
    """Enemy bot with AI"""

    dance = 0
    stuck = 0
    detour = False
    waypoint: tuple[float, float] | None = None
    x: float
    y: float
    z: float
    angle: float
    enemy_type: str
    type_data: EnemyData
    health: int
    max_health: int
    variant: int = -1
    scent = 0
    orbit = 0
    speed: float
    alive: bool
    attack_timer: int
    level: int
    walk_animation: float
    shoot_animation: float
    last_x: float
    last_y: float
    vx: float
    vy: float
    mouth_open: bool
    mouth_timer: int
    eye_rotation: float
    drool_offset: float
    dead: bool
    death_timer: float
    disintegrate_timer: float
    removed: bool
    pain_timer: int
    frozen: bool
    frozen_timer: int

    # Dispatch table: enemy_type -> method name for type-specific behavior.
    # Each handler accepts (game_map, player, dist_sq, other_bots) and returns
    # Projectile | None.  Adding a new enemy type only requires a new handler
    # method and one entry here.
    _BEHAVIOR_DISPATCH: dict[str, str] = {
        "ball": "_update_behavior_ball",
        "ninja": "_update_behavior_ninja",
        "beast": "_update_behavior_beast",
        "minigunner": "_update_behavior_minigunner",
        "sniper": "_update_behavior_sniper",
        "ice_zombie": "_update_behavior_standard",
    }

    def __init__(
        self,
        x: float,
        y: float,
        level: int,
        enemy_type: str | None = None,
        difficulty: str = "NORMAL",
    ):
        """Initialize bot
        Args:
            x, y: Position
            level: Current level (affects stats)
            enemy_type: Type of enemy (zombie, boss, demon, dinosaur, raider)
            difficulty: EASY, NORMAL, HARD, NIGHTMARE
        """
        self.x = x
        self.y = y
        self.z = 0.0
        self.angle: float = 0.0
        if enemy_type:
            self.enemy_type = enemy_type
        else:
            options = [k for k in C.ENEMY_TYPES if k != "health_pack"]
            self.enemy_type = random.choice(options)
        self.type_data = C.ENEMY_TYPES[self.enemy_type]
        self._init_stats(level, difficulty)
        self._init_visual_state(x, y)
        self._init_combat_state()

    def _init_stats(self, level: int, difficulty: str) -> None:
        """Compute and store health, damage, and speed from level and difficulty."""
        diff_stats = C.DIFFICULTIES.get(difficulty, C.DIFFICULTIES["NORMAL"])  # type: ignore
        type_data: EnemyData = self.type_data
        base_health = int(C.BASE_BOT_HEALTH * float(type_data.get("health_mult", 1.0)))
        self.health = int((base_health + (level - 1) * 3) * diff_stats["health_mult"])
        self.max_health = self.health
        base_damage = int(C.BASE_BOT_DAMAGE * float(type_data.get("damage_mult", 1.0)))
        self.damage = int((base_damage + (level - 1) * 2) * diff_stats["damage_mult"])
        self.speed = float(C.BOT_SPEED * float(type_data.get("speed_mult", 1.0)))
        self.alive = True
        self.attack_timer = 0
        self.level = level

    def _init_visual_state(self, x: float, y: float) -> None:
        """Initialize animation and position-tracking state."""
        self.walk_animation = 0.0
        self.last_x = x
        self.last_y = y
        self.shoot_animation = 0.0
        self.vx = 0.0
        self.vy = 0.0
        if self.enemy_type == "ball":
            self.damage = int(self.damage * 1.5)  # Impact damage
        self.mouth_open = False
        self.mouth_timer = 0
        self.eye_rotation = 0.0
        self.drool_offset = 0.0

    def _init_combat_state(self) -> None:
        """Initialize death, pain, and frozen state flags."""
        self.dead = False
        self.death_timer = 0
        self.disintegrate_timer = 0
        self.removed = False
        self.pain_timer = 0
        self.frozen = False
        self.frozen_timer = 0
        self.saturated = False
        self.gel = self.burning = self.suds = 0
        self.gust = 0.0
        self.gust_angle = 0.0

    def update(
        self, game_map: Map, player: Player, other_bots: list[Bot]
    ) -> Projectile | None:
        """Update bot AI"""
        if self.alive:
            self.dance = max(0, self.dance - 1)
            self.scent = max(0, self.scent - 1)
            self.burning = max(0, self.burning - 1)
            if self.suds:
                self.suds -= 1
                return None
            if self.gel:
                self.gel -= 1
                if not self.gel:
                    self.saturated = False
                return None
            if self.gust > 0.04:
                for _ in range(3):
                    x = self.x + math.cos(self.gust_angle) * self.gust / 3
                    y = self.y + math.sin(self.gust_angle) * self.gust / 3
                    if not walkable(game_map, self.x, self.y, x, y):
                        self.gust = 0
                        break
                    self.x, self.y = x, y
                self.gust *= 0.92
                return None
        if self._check_status_effects():
            return None

        self._update_visual_animations()

        if self.is_item:
            return None

        # Calculate squared distance to player (avoid sqrt for comparisons)
        dx = player.x - self.x
        dy = player.y - self.y
        dist_sq = dx * dx + dy * dy

        # Face player
        self.angle = float(math.atan2(dy, dx))

        if self.variant >= 0:
            if dist_sq > 36:
                self._update_default_movement(game_map, player, other_bots)
            return None

        if self.enemy_type in ("shardback", "manta"):
            return self._hunt(game_map, player, dist_sq, other_bots)
        # Dispatch to type-specific behavior
        handler_name = self._BEHAVIOR_DISPATCH.get(self.enemy_type)
        if handler_name is not None:
            handler = getattr(self, handler_name)
            return handler(game_map, player, dist_sq, other_bots)

        # Default behavior for types without a dedicated handler
        return self._update_behavior_standard(game_map, player, dist_sq, other_bots)

    def _hunt(
        self, arena: Map, p: Player, d2: float, others: list[Bot]
    ) -> Projectile | None:
        flying = self.enemy_type == "manta"
        self.orbit += 1
        if d2 > (65 if flying else 8) or not self.has_line_of_sight(arena, p):
            self._update_default_movement(arena, p, others)
        else:
            self.attack_timer = max(0, self.attack_timer - 1)
            if flying:
                side = 0.058 if self.orbit % 120 < 60 else -0.058
                x = self.x - side * math.sin(self.angle)
                y = self.y + side * math.cos(self.angle)
                if walkable(arena, self.x, self.y, x, y):
                    self.x, self.y = x, y
        shot = self._try_attack(
            arena,
            p,
            d2,
            attack_range_sq=144,
            damage=self.damage,
            speed=0.32 if flying else 0.14,
            cooldown=66 if flying else 105,
            color=(166, 98, 255) if flying else (255, 120, 40),
            size=0.19 if flying else 0.39,
        )
        if shot:
            shot.z = 0.68 if flying else 0.21
        return shot

    def _check_status_effects(self) -> bool:
        """Check pain, frozen, and death states.

        Returns:
            bool: True if bot should skip update.
        """
        if self.frozen:
            self.frozen_timer -= 1
            if self.frozen_timer <= 0:
                self.frozen = False
            return True

        if self.pain_timer > 0:
            self.pain_timer -= 1
            return True

        if self.dead:
            self._update_death_animation()
            return True
        return False

    def _update_death_animation(self) -> None:
        """Advance the death / disintegration timers."""
        self.death_timer += 1
        if self.death_timer > DEATH_ANIMATION_FRAMES:
            self.disintegrate_timer += 1
            if self.disintegrate_timer > DISINTEGRATE_FRAMES:
                self.removed = True

    def _update_visual_animations(self) -> None:
        """Update shoot animation decay, eye rotation, drool, and mouth toggle."""
        if self.shoot_animation > 0:
            self.shoot_animation -= 0.1
            self.shoot_animation = max(self.shoot_animation, 0)

        self.eye_rotation += 0.1
        self.eye_rotation %= 2 * math.pi
        self.drool_offset += 0.2
        self.mouth_timer += 1
        if self.mouth_timer > 30:
            self.mouth_open = not self.mouth_open
            self.mouth_timer = 0

    @property
    def cue_length(self) -> int:
        return {"sniper": 24, "beast": 20, "minigunner": 4}.get(self.enemy_type, 12)

    def winding_up(self, timer: int) -> bool:
        return 0 < timer <= self.cue_length and not (
            self.suds
            or self.gel
            or self.frozen
            or self.pain_timer
            or self.gust > 0.04
            or self.enemy_type == "ball"
        )

    def _try_attack(
        self,
        game_map: Map,
        player: Player,
        dist_sq: float,
        *,
        attack_range_sq: float,
        damage: int,
        speed: float,
        cooldown: int,
        color: tuple[int, int, int] = (255, 0, 0),
        size: float = 0.2,
    ) -> Projectile | None:
        """Attempt a ranged attack if in range, off cooldown, and has LOS.

        Returns:
            A new Projectile on success, otherwise None.
        """
        if dist_sq >= attack_range_sq or self.attack_timer > 0:
            return None
        if not self.has_line_of_sight(game_map, player):
            return None

        projectile = Projectile(
            self.x,
            self.y,
            self.angle,
            damage,
            speed,
            is_player=False,
            color=color,
            size=size,
        )
        self.attack_timer = cooldown
        self.shoot_animation = 1.0
        return projectile

    def _check_bot_collisions(
        self,
        other_bots: list[Bot],
        new_x: float,
        new_y: float,
        move_dx: float,
        move_dy: float,
        game_map: Map,
    ) -> tuple[bool, bool]:
        """Check collisions against other bots and optionally push them (beast)."""
        collision_radius = 0.5 + (0.5 if self.enemy_type == "beast" else 0)
        col_sq = collision_radius * collision_radius
        can_move_x = walkable(game_map, self.x, self.y, new_x, self.y)
        can_move_y = walkable(game_map, self.x, self.y, self.x, new_y)

        for other_bot in other_bots:
            if other_bot is self or other_bot.dead or other_bot.is_item is True:
                continue
            if (
                abs(self.x - other_bot.x) > C.MAX_COLLISION_DIST
                or abs(self.y - other_bot.y) > C.MAX_COLLISION_DIST
            ):
                continue
            can_move_x, can_move_y = self._test_bot_collision(
                other_bot,
                new_x,
                new_y,
                move_dx,
                move_dy,
                col_sq,
                can_move_x,
                can_move_y,
                game_map,
            )
            if not can_move_x and not can_move_y:
                break
        return can_move_x, can_move_y

    def _test_bot_collision(
        self,
        other_bot: Bot,
        new_x: float,
        new_y: float,
        move_dx: float,
        move_dy: float,
        col_sq: float,
        can_move_x: bool,
        can_move_y: bool,
        game_map: Map,
    ) -> tuple[bool, bool]:
        """Test one bot pair for x/y collision and apply beast push if needed."""
        if can_move_x:
            if (new_x - other_bot.x) ** 2 + (self.y - other_bot.y) ** 2 < col_sq:
                can_move_x = False
                if self.enemy_type == "beast":
                    push_x = other_bot.x + move_dx * 2
                    if walkable(
                        game_map, other_bot.x, other_bot.y, push_x, other_bot.y
                    ):
                        other_bot.x = push_x
        if can_move_y:
            if (self.x - other_bot.x) ** 2 + (new_y - other_bot.y) ** 2 < col_sq:
                can_move_y = False
                if self.enemy_type == "beast":
                    push_y = other_bot.y + move_dy * 2
                    if walkable(
                        game_map, other_bot.x, other_bot.y, other_bot.x, push_y
                    ):
                        other_bot.y = push_y
        return can_move_x, can_move_y

    def _update_walk_animation(self) -> None:
        """Advance walk animation if the bot moved this frame."""
        if abs(self.x - self.last_x) > 0.001 or abs(self.y - self.last_y) > 0.001:
            self.walk_animation += 0.3
            if self.walk_animation > 2 * math.pi:
                self.walk_animation -= 2 * math.pi
        self.last_x = self.x
        self.last_y = self.y

    def _update_default_movement(
        self, game_map: Map, player: Player, other_bots: list[Bot]
    ) -> None:
        from . import navigation

        old = (self.x, self.y)
        course = navigation.bearing(self, game_map, player)
        move_dx = math.cos(course) * self.speed
        move_dy = math.sin(course) * self.speed
        new_x = self.x + move_dx
        new_y = self.y + move_dy

        can_move_x, can_move_y = self._check_bot_collisions(
            other_bots, new_x, new_y, move_dx, move_dy, game_map
        )

        if can_move_x:
            self.x = new_x
        if can_move_y and walkable(game_map, self.x, self.y, self.x, new_y):
            self.y = new_y

        navigation.progress(self, game_map, old)
        self._update_walk_animation()

        if self.attack_timer > 0:
            self.attack_timer -= 1

    def has_line_of_sight(self, game_map: Map, player: Player) -> bool:
        """Check if bot has line of sight to player"""
        return has_line_of_sight(
            self.x,
            self.y,
            player.x,
            player.y,
            game_map,
            getattr(player, "upper", False) is True,
        )

    @property
    def is_item(self) -> bool:
        """Pickups are inert and must never enter combat."""
        return self.type_data.get("visual_style") == "item"

    def freeze(self, duration: int) -> None:
        """Freeze the bot for a duration."""
        if not self.dead:
            self.frozen = True
            self.frozen_timer = duration

    def take_damage(self, damage: int, is_headshot: bool = False) -> bool:
        """Take damage
        Args:
            damage: Base damage amount
            is_headshot: If True, do 3x damage instead of instant kill

        Returns:
            bool: True if this damage killed the bot
        """
        if self.dead or self.is_item:
            return False

        amount = damage * (3 if is_headshot else 1)
        if self.scent:
            amount = (amount * 3 + 1) // 2
        elif self.enemy_type == "shardback" and not (is_headshot or self.frozen):
            amount = (amount * 2 + 2) // 3
        self.health -= amount
        if self.gel and not self.saturated and damage > 0:
            self.gel = 0
            self.burning = 35
            self.health -= 165

        # Trigger Pain State
        if self.health > 0:
            # Chance to flinch based on damage
            if damage > 20 or random.random() < 0.3:
                self.pain_timer = 15  # Stun for 15 frames

        if self.health <= 0:
            self.health = 0
            self.dead = True
            self.alive = False
            return True
        return False
