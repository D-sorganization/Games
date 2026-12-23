from types import SimpleNamespace
from unittest.mock import MagicMock

import pygame

from games.Force_Field.src.game_input import GameInputHandler
from games.Force_Field.src.player import Player
from games.Force_Field.src.screen_flow import menu_events


def test_scroll_is_one_action(monkeypatch):
    game = MagicMock(
        paused=False, cheat_mode_active=False, unlocked_weapons={"rifle", "pistol"}
    )
    game.player = Player(2, 2, 0)
    game.player.current_weapon = "rifle"
    monkeypatch.setattr(pygame, "MOUSEWHEEL", 1027, raising=False)
    events = [
        SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, button=4),
        SimpleNamespace(type=pygame.MOUSEWHEEL, y=1),
    ]
    monkeypatch.setattr(pygame.event, "get", lambda: events)
    handler = GameInputHandler(game)
    handler.handle_game_events()
    game.sector.warp.assert_not_called()
    game.switch_weapon_with_message.assert_called_once_with("pistol")
    events[:] = [SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, button=6)]
    handler.handle_game_events()
    game.sector.warp.assert_called_once_with(game)


def test_scroll_cannot_deploy(monkeypatch):
    events = [SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, button=i) for i in (4, 5, 1)]
    monkeypatch.setattr(pygame.event, "get", lambda: events)
    assert list(menu_events()) == events[-1:]


def test_slide_along_wall_then_back_out():
    p = Player(2.75, 2.5, 0)
    arena = SimpleNamespace(is_wall=lambda x, y: x >= 3)
    p.move(arena, [], speed=0.24)
    assert p.x <= 2.85
    p.strafe(arena, [])
    assert p.y > 2.5
    p.move(arena, [], False)
    assert p.x < 2.75


def test_pad_cycles_custom_loadout(monkeypatch):
    game = MagicMock(
        paused=False, cheat_mode_active=False, unlocked_weapons={"rifle", "boozer"}
    )
    game.player = Player(2, 2, 0)
    game.player.current_weapon = "rifle"
    monkeypatch.setattr(pygame, "JOYHATMOTION", 1538, raising=False)
    events = [
        SimpleNamespace(type=pygame.JOYHATMOTION, value=value)
        for value in [(1, 0), (0, 0)]
    ]
    monkeypatch.setattr(pygame.event, "get", lambda: events)
    GameInputHandler(game).handle_game_events()
    game.switch_weapon_with_message.assert_called_once_with("boozer")


def test_spawn_clear_of_neighbouring_wall(monkeypatch):
    from games.Force_Field.src.game import Game
    from games.shared.fps_game_base import FPSGameBase

    monkeypatch.setattr(FPSGameBase, "_get_best_spawn_point", lambda self: (3, 4, 1.5))
    assert Game.__new__(Game)._get_best_spawn_point() == (3.5, 4.5, 1.5)
