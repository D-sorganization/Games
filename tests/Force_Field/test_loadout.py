from types import SimpleNamespace

import pygame

from games.Force_Field.src import constants as cfg
from games.Force_Field.src import game_session, screen_flow


def test_kit_preserves_order_and_always_provides_a_sidearm():
    game = SimpleNamespace(loadout=["rocket", "pulse"])
    assert game_session.kit(game) == ["rocket", "pulse", "pistol"]
    game.loadout = ["unknown", "pistol", "pistol"]
    assert game_session.kit(game) == ["pistol"]


def test_keyboard_and_pointer_pick_the_same_weapon(monkeypatch):
    game = SimpleNamespace(loadout=[], setup_row=0, arsenal_index=None)

    def key(code):
        return SimpleNamespace(type=pygame.KEYDOWN, key=code)

    events = [key(pygame.K_TAB), key(pygame.K_RIGHT), key(pygame.K_SPACE)]
    monkeypatch.setattr(pygame.event, "get", lambda: events)
    from unittest.mock import MagicMock

    game.ui_renderer = MagicMock()
    game.ui_renderer.is_start_button_clicked.return_value = False
    screen_flow.handle_map_select_events(game)
    assert game.loadout == [list(cfg.WEAPONS)[1]]
    from games.Force_Field.src import outfitter

    events[:] = [
        SimpleNamespace(
            type=pygame.MOUSEBUTTONDOWN, button=1, pos=outfitter.slot(1).center
        )
    ]
    screen_flow.handle_map_select_events(game)
    assert not game.loadout
