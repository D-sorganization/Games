"""Midway weapons. Distances are in metres, durations in 60 Hz ticks."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from . import foundry
from .constants import WEAPONS
from .projectile import Projectile
from .terrain import Terrain, has_line_of_sight, unsafe

if TYPE_CHECKING:
    from .bot import Bot
    from .game import Game
    from .player import Player

MIDWAY = ("duck", "pizza", "popcorn", "bubble", "disco", "plunger")
PULSE_TICKS = 18
PULSES = 6
SUDS_TICKS = 240
SPLASH_RADIUS = 2.7
BEAT_RADIUS = 4.25
KERNEL_COUNT = 8
KERNEL_TICKS = 12
BANK_LIMIT = 3
HIT_RADIUS = 0.45
REEL_STEP = 0.21
REEL_TICKS = 22


class Trick(Projectile):
    """Hold per-round state, including the original runner across squad swaps."""

    def __init__(self, game: Game, name: str, offset: float, alt: bool):
        player = game.player
        spec = WEAPONS[name]
        super().__init__(
            player.x,
            player.y,
            player.angle + offset,
            spec["damage"],
            spec["projectile_speed"],
            True,
            spec["projectile_color"],
            0.32,
            name,
            z=0.5 + player.eye_offset,
        )
        self.owner: Player = player
        self.shooter = game.hero
        self.hits: set[Bot] = set()
        self.alt = alt
        self.banks = 0
        self.returning = False
        self.limit = math.ceil(spec["range"] / self.speed)
        if player.upper:
            self.loft = True
            self.z += foundry.TOP - game.game_map.terrain.floor(self.x, self.y)
            self.vz = self.speed * min(-0.1, player.pitch / 720)


def trapped(game: Game) -> list[Bot]:
    """A primed bubble remains visible and can be popped until it expires."""
    return [b for b in game.entity_manager.get_active_enemies() if b.suds]


def _pop(game: Game) -> None:
    """Pop each trap once. Shock waves can overlap but stop at cover."""
    for bot in trapped(game):
        bot.suds = 0
        game.particle_system.blast(bot.x, bot.y, "bubble")
        for other in _near(game, bot, SPLASH_RADIUS):
            damage = 146 if other is bot else 72
            game.combat_system.hazard_hit(other, damage, game.hero)


def fire(game: Game, name: str, alt: bool) -> None:
    """Launch from the current runner after normal trigger and field checks."""
    if name not in MIDWAY:
        raise ValueError("Unknown midway tool")
    game.sound_manager.play_sound(f"shoot_{name}")
    if alt and name == "bubble":
        _pop(game)
        return
    spread = {"duck": 2, "pizza": 1}.get(name, 0) if alt else 0
    for index in range(-spread, spread + 1):
        shot = Trick(game, name, index * 0.145, alt)
        if alt and name == "popcorn":
            shot.limit = 7
        if alt and name == "disco":
            _plant(shot)
        game.entity_manager.add_projectile(shot)


def _near(game: Game, center: Bot | Trick, radius: float) -> list[Bot]:
    targets = []
    for bot in game.entity_manager.get_active_enemies():
        if math.hypot(bot.x - center.x, bot.y - center.y) > radius:
            continue
        if has_line_of_sight(center.x, center.y, bot.x, bot.y, game.game_map):
            targets.append(bot)
    return targets


def _scatter(game: Game, shot: Trick) -> None:
    from copy import copy

    game.particle_system.blast(shot.x, shot.y, "popcorn")
    game.sound_manager.play_sound("pop")
    for i in range(KERNEL_COUNT):
        kernel = copy(shot)
        kernel.age = 0
        kernel.weapon_type = "kernel"
        kernel.angle = shot.angle + math.tau * i / KERNEL_COUNT
        kernel.hits = set()
        kernel.speed, kernel.damage, kernel.size = 0.24, 29, 0.15
        kernel.limit = KERNEL_TICKS
        kernel.alive = True
        game.entity_manager.add_projectile(kernel)


def _plant(shot: Trick) -> None:
    shot.age = 0
    shot.planted = True


def _pulse(game: Game, shot: Trick) -> None:
    if shot.age % PULSE_TICKS:
        return
    if shot.z <= 1.1:
        for bot in _near(game, shot, BEAT_RADIUS):
            bot.dance = PULSE_TICKS
            game.combat_system.hazard_hit(bot, shot.damage, shot.shooter)
    game.sound_manager.play_sound("beat")
    if shot.age >= PULSES * PULSE_TICKS:
        shot.alive = False


def _reel(game: Game, shot: Trick) -> None:
    player = shot.owner
    arena = game.game_map
    dx, dy = shot.x - player.x, shot.y - player.y
    if (
        not player.alive
        or player is not game.player
        or shot.age > REEL_TICKS
        or math.hypot(dx, dy) < HIT_RADIUS
        or player.falling
        or not has_line_of_sight(
            shot.x, shot.y, player.x, player.y, arena, player.upper
        )
    ):
        shot.alive = False
        return
    old = player.x, player.y
    angle = math.atan2(dy, dx)
    step = REEL_STEP * (player.DASH_SPEED_MULT if player.dash_active else 1)
    if unsafe(
        arena, player.x + step * math.cos(angle), player.y + step * math.sin(angle)
    ):
        shot.alive = False
        return
    player._travel(arena, game.bots, angle, REEL_STEP)
    if old == (player.x, player.y):
        shot.alive = False


def _reverse(shot: Trick) -> None:
    shot.angle += math.pi
    shot.returning = True
    shot.hits.clear()
    shot.age = 0
    shot.vz *= -1


def _finish(game: Game, shot: Trick, wall: bool) -> None:
    name = shot.weapon_type
    if name == "pizza" and not shot.returning:
        _reverse(shot)
    elif name == "disco" or (wall and name == "plunger" and shot.alt):
        _plant(shot)
    else:
        shot.alive = False
        if name == "popcorn":
            _scatter(game, shot)


def _wall(game: Game, shot: Trick, target: tuple[float, float]) -> bool:
    """Test both axis crossings to avoid skipping a corner at diagonal incidence."""
    arena = game.game_map
    from .trace import wall

    impact = wall(arena, (shot.x, shot.y), target)
    if not impact:
        return False
    side = impact[0] != int(shot.x)
    end = impact[1] != int(shot.y)
    from . import scars

    scars.stamp(game, (shot.x, shot.y), target, shot.z, shot.weapon_type)
    foundry.impact(game, *impact, shot.damage)
    if shot.weapon_type == "duck" and shot.banks < BANK_LIMIT:
        if side == end:
            shot.angle += math.pi
        elif side:
            shot.angle = math.pi - shot.angle
        else:
            shot.angle *= -1
        shot.banks += 1
        shot.damage += 24
        game.sound_manager.play_sound("bank")
    else:
        _finish(game, shot, True)
    return True


def _step(game: Game, shot: Trick) -> bool:
    x = shot.x + shot.speed * math.cos(shot.angle)
    y = shot.y + shot.speed * math.sin(shot.angle)
    if _wall(game, shot, (x, y)):
        return False
    land = game.game_map.terrain
    if isinstance(land, Terrain):
        start = land.floor(shot.x, shot.y) + shot.z
        end = start + shot.vz
        if not shot.loft and not (land.unsafe(x, y) or land.unsafe(shot.x, shot.y)):
            rise = land.floor(x, y) - land.floor(shot.x, shot.y)
            if abs(rise) <= 0.34:
                end += rise
        if end <= land.floor(x, y) or not foundry.clear(
            land, shot.x, shot.y, x, y, start, end
        ):
            _finish(game, shot, True)
            return False
        shot.z = end - land.floor(x, y)
    shot.x, shot.y = x, y
    return True


def _strike(game: Game, shot: Trick, bot: Bot) -> None:
    name = shot.weapon_type
    shot.hits.add(bot)
    if name == "disco":
        _plant(shot)
        return
    game.combat_system.hazard_hit(bot, shot.damage, shot.shooter)
    if shot.owner is game.player:
        shot.owner.impact_ticks = 9
    if name == "pizza":
        return
    if name == "bubble" and bot.alive:
        bot.suds = SUDS_TICKS
        bot.gust = 0
    if name == "plunger" and bot.alive:
        bot.gust_angle = math.atan2(shot.owner.y - bot.y, shot.owner.x - bot.x)
        bot.gust = min(
            0.45, math.hypot(shot.owner.y - bot.y, shot.owner.x - bot.x) * 0.08
        )
    _finish(game, shot, False)


def advance(game: Game, shot: Trick) -> None:
    """Advance one tick. A returning disc may hit once per target per leg."""
    if not shot.alive:
        return
    shot.age += 1
    if shot.planted:
        if shot.weapon_type == "disco":
            _pulse(game, shot)
        else:
            _reel(game, shot)
        return
    if shot.age > shot.limit:
        _finish(game, shot, False)
        return
    if shot.returning:
        dx, dy = shot.owner.x - shot.x, shot.owner.y - shot.y
        if math.hypot(dx, dy) < HIT_RADIUS:
            shot.alive = False
            return
        shot.angle = math.atan2(dy, dx)
    if not _step(game, shot) or shot.z > 1.05:
        return
    if shot.alt and shot.weapon_type == "plunger":
        return
    for bot in _near(game, shot, HIT_RADIUS):
        if bot not in shot.hits:
            _strike(game, shot, bot)
            if not shot.alive or shot.planted:
                break
