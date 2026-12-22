"""Simulation must remain independent of display refresh rate."""

from unittest.mock import MagicMock

import pytest

from games.Force_Field.src import game_loop, gameplay_runtime
from games.Force_Field.src.player import Player
from games.Force_Field.src.renderer import GameRenderer
from games.shared.constants import GameState


def test_catch_up_is_bounded_and_keeps_fractional_time():
    cadence = game_loop.Cadence()
    assert sum(cadence.advance(10) for _ in range(100)) == 60
    assert cadence.advance(5000) == 5
    assert cadence.advance(0) == 0
    with pytest.raises(ValueError):
        cadence.advance(-1)


def test_pause_and_completion_cut_off_catch_up():
    game = MagicMock(state=GameState.PLAYING, paused=False, damage_flash_timer=0)
    game.pending_ticks = 4
    game_loop._run_playing_frame(game)
    assert game.update_game.call_count == 4
    game.update_game.reset_mock()
    game.update_game.side_effect = lambda: setattr(
        game, "state", GameState.LEVEL_COMPLETE
    )
    game_loop._run_playing_frame(game)
    game.update_game.assert_called_once()
    game.state = GameState.PLAYING
    game.paused = True
    game_loop._run_playing_frame(game)
    game.update_game.assert_called_once()


def test_keyboard_diagonal_and_idle_sprint():
    game = MagicMock(player=Player(1, 1, 0), movement_speed_multiplier=1.0, bots=[])
    game.game_map.is_wall.return_value = False
    held = {"sprint"}
    game.input_manager.is_action_pressed.side_effect = held.__contains__
    keys = MagicMock()
    keys.__getitem__.return_value = False
    gameplay_runtime.handle_keyboard_movement(game, keys)
    assert game.player.stamina == game.player.max_stamina
    held.clear()
    held.add("move_forward")
    gameplay_runtime.handle_keyboard_movement(game, keys)
    straight = game.player.x - 1
    game.player.x = 1
    held.add("strafe_right")
    gameplay_runtime.handle_keyboard_movement(game, keys)
    assert (game.player.x - 1) ** 2 + (game.player.y - 1) ** 2 == pytest.approx(
        straight**2
    )


def test_near_portal_does_not_allocate_giant_glows():
    renderer = GameRenderer.__new__(GameRenderer)
    result = renderer._project_portal_to_screen({"x": 1.12, "y": 1}, Player(1, 1, 0))
    assert result is not None and result[2] <= 600


def test_small_arena_has_distinct_spawns_and_one_boss(monkeypatch):
    from games.Force_Field.src.entity_manager import EntityManager
    from games.Force_Field.src.spawn_manager import FFSpawnManager

    arena = MagicMock(size=20)
    arena.is_wall.side_effect = lambda x, y: x < 12 or y < 12
    monkeypatch.setattr("random.randint", lambda low, high: low)
    entities = EntityManager()
    manager = FFSpawnManager(entities)
    manager.spawn_all((2, 2, 0), arena, 1, "NORMAL")
    enemies = entities.get_active_enemies()
    assert len({(bot.x, bot.y) for bot in enemies}) == 8
    assert sum(bot.enemy_type in manager.BOSS_OPTIONS for bot in enemies) == 1
