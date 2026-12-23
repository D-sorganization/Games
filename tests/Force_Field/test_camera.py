from types import SimpleNamespace
from unittest.mock import MagicMock

import pygame
import pytest

from games.Force_Field.src import camera
from games.Force_Field.src.game_input import GameInputHandler
from games.Force_Field.src.input_manager import InputManager
from games.Force_Field.src.player import Player


@pytest.fixture
def scene():
    return SimpleNamespace(
        player=Player(5, 4, 0),
        game_map=MagicMock(is_wall=lambda x, y: x < 3),
        third_person=True,
    )


def test_sweep_does_not_change_shot_origin(scene):
    rear = camera.perspective(scene)
    assert rear is not scene and rear.player is not scene.player
    assert 3.1 < rear.player.x < 4
    assert rear.player.y > 4
    assert scene.player.x == 5 and scene.player.y == 4 and scene.player.angle == 0


def test_wall_keeps_shoulder_and_zoom_uses_eyes(scene):
    scene.player.zoomed = True
    assert camera.perspective(scene) is scene
    scene.player.zoomed = False
    scene.player.x = 3.5
    assert camera.perspective(scene) is not scene


def test_toggle_in_pause_or_combat(scene, tmp_path):
    scene.input_manager = InputManager(str(tmp_path / "keys.json"))
    handler = GameInputHandler(scene)
    for paused in (False, True):
        scene.paused = paused
        handler._handle_gameplay_input(
            SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_v)
        )
        assert scene.third_person is paused


def test_tool_shortcuts_are_distinct(scene, tmp_path):
    scene.input_manager = InputManager(str(tmp_path / "keys.json"))
    scene.switch_weapon_with_message = MagicMock()
    handler = GameInputHandler(scene)
    for name, key in zip(
        ("slimer", "c4", "blower", "polesaw", "boozer"), "jkuib", strict=True
    ):
        handler._handle_weapon_switch_keys(
            SimpleNamespace(type=pygame.KEYDOWN, key=ord(key))
        )
        scene.switch_weapon_with_message.assert_called_with(name)
