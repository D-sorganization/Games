"""Regression tests for the playable campaign and its input boundaries."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pygame
import pytest

from games.Force_Field.src import constants as cfg
from games.Force_Field.src import game_session, gameplay_runtime, screen_flow
from games.Force_Field.src.game_input import GameInputHandler
from games.Force_Field.src.input_manager import InputManager
from games.Force_Field.src.player import Player
from games.Force_Field.src.weapon_renderer import WeaponRenderer
from games.shared.constants import GameState


@pytest.mark.parametrize("row", range(4))
def test_setup_hit_boxes_follow_drawn_rows(row):
    assert screen_flow._map_select_row(150 + 50 * row) == row
    assert screen_flow._map_select_row(480) is None


def test_start_button_does_not_change_lives(monkeypatch):
    game = MagicMock(selected_lives=3)
    click = SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, pos=(500, 490), button=1)
    monkeypatch.setattr(pygame.event, "get", lambda: [click])
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: click.pos)
    monkeypatch.setattr(pygame.mouse, "set_visible", MagicMock())
    monkeypatch.setattr(pygame.event, "set_grab", MagicMock())
    screen_flow.handle_map_select_events(game)
    assert game.selected_lives == 3


def test_pause_routes_to_real_states():
    game = MagicMock(paused=True, cheat_mode_active=False)
    handler = GameInputHandler(game)
    game.ui_renderer.render_subtitle_text.return_value.get_width.return_value = 240
    for y, state in [(345, GameState.KEY_CONFIG), (405, GameState.MENU)]:
        handler._handle_pause_menu_click(SimpleNamespace(pos=(512, y)))
        assert game.state is state
    assert not game.paused


def test_special_keys_and_wheel(monkeypatch, tmp_path):
    manager = InputManager(str(tmp_path / "keys.json"))
    monkeypatch.setattr(pygame, "MOUSEWHEEL", 1027, raising=False)
    manager.bindings["turn_left"] = 1073741904
    keys = MagicMock()
    keys.__len__.return_value = 512
    keys.__getitem__.side_effect = lambda key: key == 1073741904
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: keys)
    assert manager.is_action_pressed("turn_left")
    game = MagicMock(paused=False, cheat_mode_active=False, input_manager=manager)
    game.player.current_weapon = "pistol"
    game.unlocked_weapons = {"pistol", "freezer"}
    wheel = SimpleNamespace(type=pygame.MOUSEWHEEL, y=-1)
    monkeypatch.setattr(pygame.event, "get", lambda: [wheel])
    GameInputHandler(game).handle_game_events()
    game.switch_weapon_with_message.assert_called_once_with("freezer")


def test_new_run_resets_inventory(monkeypatch):
    game = MagicMock(player=Player(1, 1, 0), selected_start_level=3, level=3)
    game.player.ammo["rifle"] = 999
    for name in ("Map", "Breach"):
        monkeypatch.setattr(game_session, name, MagicMock())
    monkeypatch.setattr(pygame.mouse, "set_visible", MagicMock())
    monkeypatch.setattr(pygame.event, "set_grab", MagicMock())
    game._get_best_spawn_point.return_value = (1, 1, 0)
    game_session.start_game(game)
    assert game.player.ammo["rifle"] == cfg.WEAPONS["rifle"]["ammo"]
    assert game.player.current_weapon != "pistol"


def test_respawn_does_not_reheal_later():
    player = Player(1, 1, 0)
    player.invincible = False
    player.take_damage(200)
    game = MagicMock(player=player, lives=2)
    game.respawn_player.side_effect = lambda: setattr(player, "alive", True)
    assert gameplay_runtime.check_game_over(game)
    assert player.invincible and not player.respawning and player.respawn_delay == 0


@pytest.mark.parametrize("weapon", cfg.WEAPONS)
def test_all_weapons_have_visible_models(weapon, monkeypatch):
    draw = MagicMock()
    monkeypatch.setattr(pygame, "draw", draw)
    screen = pygame.Surface((cfg.SCREEN_WIDTH, cfg.SCREEN_HEIGHT), pygame.SRCALPHA)
    player = Player(1, 1, 0)
    player.current_weapon = weapon
    renderer = WeaponRenderer(screen)
    glyph = renderer.font.render.return_value
    glyph.get_width.return_value = glyph.get_height.return_value = 12
    renderer.render_weapon(player)
    assert draw.mock_calls


@pytest.mark.parametrize("weapon", ["pulse", "freezer", "bomb"])
def test_blast_on_contact_and_wall(weapon):
    from games.Force_Field.src.entity_manager import EntityManager

    manager = EntityManager()
    game = MagicMock()
    projectile = MagicMock(x=1, y=1, weapon_type=weapon)
    target = MagicMock(alive=True, x=1, y=1)
    target.take_damage.return_value = False
    manager.get_nearby_bots = MagicMock(return_value=[target])
    manager._handle_player_projectile(projectile, game.player, game)
    manager._trigger_aoe_on_wall_death(projectile, game)
    assert getattr(game.combat_system, "explode_" + weapon).call_count == 2


def test_no_idle_aim_drift():
    player = Player(1, 1, 0)
    player.update()
    assert player.angle == player.pitch == 0


def test_level_checkpoint_round_trip(tmp_path, monkeypatch):
    from games.Force_Field.src.game import Game

    monkeypatch.chdir(tmp_path)
    game = Game.__new__(Game)
    game.damage_texts = []
    game.C = cfg
    game.level = 7
    game.selected_start_level = 1
    game.save_game()
    game.selected_start_level = 2
    assert game.load_checkpoint()
    assert game.selected_start_level == 7
    game.save_game("unwritable/slot")
    assert game.load_checkpoint()


def test_rebinding_persists_and_swaps(tmp_path):
    path = str(tmp_path / "controls.json")
    manager = InputManager(path)
    manager.bind_key("move_forward", pygame.K_s)
    reloaded = InputManager(path)
    assert reloaded.bindings["move_forward"] == pygame.K_s
    assert reloaded.bindings["move_backward"] == pygame.K_w
