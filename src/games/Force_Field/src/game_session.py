"""Session lifecycle helpers for Force Field."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

import pygame

from . import constants as cfg
from .breach import Breach
from .crew import NAMES
from .gas import Gas
from .map import Map
from .player import Player
from .sector import Sector

if TYPE_CHECKING:
    from .game import Game


STARTER_WEAPONS = (
    "slimer",
    "c4",
    "blower",
    "polesaw",
    "rifle",
    "shotgun",
    "minigun",
    "plasma",
    "laser",
    "rocket",
    "flamethrower",
    "pulse",
    "freezer",
)
LEVEL_MUSIC_TRACKS = (
    "music_loop",
    "music_drums",
    "music_wind",
    "music_horror",
    "music_piano",
    "music_action",
)


SIGNATURE = ("snot", "diaper")


def kit(game: Game, hero: str | None = None) -> list[str]:
    """Deduplicate known selections without losing preferred starting order."""
    chosen = getattr(game, "loadout", None)
    if not isinstance(chosen, list):
        return [random.choice(STARTER_WEAPONS), "pistol"]
    if (hero or getattr(game, "hero", None)) == "William":
        chosen = [
            *(n for n in SIGNATURE if n in getattr(game, "william_kit", SIGNATURE)),
            *(n for n in chosen if n not in SIGNATURE),
        ]
    return list(
        dict.fromkeys(name for name in [*chosen, "pistol"] if name in cfg.WEAPONS)
    )


def start_game(game: Game) -> None:
    """Reset top-level run state and begin the selected starting level."""
    game.player = None
    game.level = game.selected_start_level
    game.lives = game.selected_lives
    game.kills = 0
    game.tally = dict.fromkeys(NAMES, 0)
    game.announced = 0
    game.voice_ticks = 0
    game.level_times = []
    game.paused = False
    game.particle_system.particles = []
    game.damage_texts = []
    game.entity_manager.reset()
    game.unlocked_weapons = set(kit(game))
    game.god_mode = False
    game.cheat_mode_active = False
    _reset_atmosphere(game)
    game.last_death_pos = None
    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)
    start_level(game)


def start_level(game: Game) -> None:
    """Start the current level while preserving the existing loadout."""
    if game.level < 1:
        raise ValueError("Invalid sector")
    game.game_map = Map(game.selected_map_size)
    from .terrain import Terrain

    if game.enhanced is True and game.game_map.size >= 16:
        game.game_map.terrain = Terrain(game.game_map, game.level)
        from . import foundry, world
        from .edition import Edition

        if (
            game.edition is Edition.BREACH
            or game.cpu_foundry is True
            or game.gpu_scenery
            and world.device()
        ):
            foundry.build(game.game_map)
    game.raycaster = Breach(game.game_map, game.raycaster_config)
    game.raycaster.set_render_scale(game.render_scale)
    previous = game.player if getattr(game, "squad_mode", False) is True else None
    reserves = game.sector.squad.members or game.sector.squad.bench if previous else {}
    _reset_level_state(game)
    game.sector.squad.bench = reserves
    player_pos = game._get_best_spawn_point()
    land = game.game_map.terrain
    if isinstance(land, Terrain) and land.site:
        c = game.game_map.size // 2
        player_pos = (c + 0.5, c - min(7, c - 2) + 0.5, 1.5707963267948966)
    elif isinstance(land, Terrain) and land.unsafe(*player_pos[:2]):
        player_pos = (game.game_map.size // 2 + 0.5, player_pos[1], player_pos[2])
    previous_ammo, previous_weapon = _previous_loadout(game)
    game.player = previous or Player(*player_pos)
    if previous:
        previous.x, previous.y, previous.angle = player_pos
        previous.reset_respawn()
    player = _require_player(game)
    _restore_player_loadout(game, previous_ammo, previous_weapon)
    if previous_ammo is None:
        _equip_starter_weapon(game)
    player.foothold = player.x, player.y
    player.falling = 0
    player.god_mode = game.god_mode
    if hasattr(game, "sound_manager"):
        player.impact_sound = game.sound_manager.play_sound
    game._update_fog_of_war()
    game.entity_manager.reset()
    game.spawn_manager.spawn_all(
        player_pos,
        game.game_map,
        game.level,
        game.selected_difficulty,
    )
    if isinstance(land, Terrain):
        for item in game.bots:
            if land.unsafe(item.x, item.y):
                item.x = game.game_map.size // 2 + 0.5
    if hasattr(game, "sound_manager"):
        game.sound_manager.start_music(random.choice(LEVEL_MUSIC_TRACKS))


def _reset_atmosphere(game: Game) -> None:
    """Reset combo and atmosphere timers for a new run."""
    game.kill_combo_count = 0
    game.kill_combo_timer = 0
    game.heartbeat_timer = 0
    game.breath_timer = 0
    game.groan_timer = 0
    game.beast_timer = 0


def _reset_level_state(game: Game) -> None:
    """Reset per-level transient state before spawning entities."""
    game.exit_started = None
    game.combat_system.gas = Gas()
    game.level_start_time = pygame.time.get_ticks()
    game.total_paused_time = 0
    game.pause_start_time = 0
    game.particle_system.particles = []
    game.particle_system.blasts = []
    game.particle_system.scars = []
    game.damage_texts = []
    game.damage_flash_timer = 0
    game.screen_shake = 0.0
    game.visited_cells = set()
    if hasattr(game, "wheel"):
        game.wheel.reset()
    game.sector = Sector()
    game.portal = None
    game.last_death_pos = None
    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)


def _previous_loadout(game: Game) -> tuple[dict[str, int] | None, str]:
    """Capture ammo and weapon selection from the current player, if any."""
    if game.player is None:
        return None, "pistol"
    return game.player.ammo, game.player.current_weapon


def _restore_player_loadout(
    game: Game,
    previous_ammo: dict[str, int] | None,
    previous_weapon: str,
) -> None:
    """Restore the previous ammo state and valid weapon selection."""
    player = _require_player(game)
    if previous_ammo is not None:
        player.ammo = previous_ammo
        if previous_weapon in game.unlocked_weapons:
            player.current_weapon = previous_weapon
        else:
            player.current_weapon = "pistol"
    if player.current_weapon not in game.unlocked_weapons:
        player.current_weapon = "pistol"


def _equip_starter_weapon(game: Game) -> None:
    """Equip the random starter weapon on the first level of a new run."""
    player = _require_player(game)
    if isinstance(getattr(game, "loadout", None), list):
        player.switch_weapon(kit(game)[0])
        return
    for weapon_name in game.unlocked_weapons:
        if weapon_name != "pistol":
            player.current_weapon = weapon_name
            return


def _require_player(game: Game) -> Player:
    """Return the current player or raise when level state is incomplete."""
    if game.player is None:
        raise ValueError("DbC Blocked: Precondition failed.")
    return game.player
