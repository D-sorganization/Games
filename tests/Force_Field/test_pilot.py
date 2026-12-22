"""Check the standalone launcher and the real menu-to-arena input path."""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.player import Player


def test_launch_from_game_directory():
    folder = Path(__file__).resolve().parents[2] / "src/games/Force_Field"
    env = dict(
        os.environ, PYTHONPATH="", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"
    )
    subprocess.run(
        [sys.executable, "-c", PLAY], cwd=folder, env=env, check=True, timeout=40
    )


def test_ammo_cannot_shoot_or_be_killed():
    pickup = Bot(1, 1, 5, "ammo_box")
    pickup._update_behavior_standard = MagicMock()
    pickup.update(MagicMock(), Player(2, 1, 0), [])
    pickup._update_behavior_standard.assert_not_called()
    assert not pickup.take_damage(10000)
    assert pickup.alive


PLAY = """
import force_field
import pygame as pg
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager

pg.init()
game = Game(NullSoundManager())
def press(key):
    pg.event.post(pg.event.Event(pg.KEYDOWN, key=key))
    run_frame(game)

for phase,step in [(0,0),(1,0),(2,0),(2,1),(2,2),(2,3)]:
    game.ui_renderer.render_intro(phase,step,2900)
    assert game.screen.get_at((5,5))[:3] != (0,0,0)
press(pg.K_RETURN)
assert game.state == GameState.MENU
press(pg.K_RETURN)
press(pg.K_DOWN)
press(pg.K_RIGHT)
assert game.selected_difficulty != 'NORMAL'
press(pg.K_RETURN)
assert game.state == GameState.PLAYING
press(pg.K_ESCAPE)
press(pg.K_RIGHT)
assert game.input_manager.mouse_sensitivity > 1
press(pg.K_UP)
press(pg.K_RETURN)
assert game.state == GameState.MENU
pg.event.post(pg.event.Event(pg.JOYHATMOTION, value=(0,-1)))
run_frame(game)
assert not game.enhanced
pg.event.post(pg.event.Event(pg.JOYBUTTONDOWN, button=0))
run_frame(game)
assert game.state == GameState.MAP_SELECT
pg.quit()
"""
