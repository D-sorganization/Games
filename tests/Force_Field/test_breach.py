"""Exercise the real SDL renderer outside the repository's pygame stub."""

import os
import subprocess
import sys
from pathlib import Path


def test_both_editions_headless() -> None:
    source = Path(__file__).resolve().parents[2] / "src"
    env = dict(
        os.environ,
        PYTHONPATH=str(source),
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
    )
    subprocess.run([sys.executable, "-c", SCENARIO], env=env, check=True, timeout=40)


SCENARIO = """
import random
import pygame as pg
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.shared.constants import GameState as State
from games.Force_Field.src import constants as cfg
from games.shared.sound_manager_base import NullSoundManager

def key(code):
    pg.event.post(pg.event.Event(pg.KEYDOWN, key=code))
    run_frame(game)

pg.init()
random.seed(17)
game = Game(NullSoundManager())
assert game.screen.get_size() == (1280,720)
assert game.render_scale==1
key(pg.K_SPACE)
assert game.state == State.MENU
run_frame(game)
assert game.enhanced
key(pg.K_DOWN)
assert not game.enhanced
key(pg.K_RETURN)
key(pg.K_RETURN)
assert game.state == State.PLAYING
run_frame(game)
game.state = State.MENU
key(pg.K_UP)
key(pg.K_RETURN)
key(pg.K_RETURN)
assert game.enhanced and game.state == State.PLAYING
game.player.pitch = 0
game.renderer.render_game(game)
deck = pg.surfarray.array3d(game.screen)[280:480,450:590]
assert deck[:,:,0].mean() < 100 and deck[:,:,2].mean() > deck[:,:,0].mean()
sky = game.raycaster.sky
assert sky.get_at((0, 180)) == sky.get_at((sky.get_width()-1, 180))
for weapon in cfg.WEAPONS:
    game.player.current_weapon = weapon
    game.player.pitch = 380 if weapon == "freezer" else -380 if weapon == "pulse" else 0
    run_frame(game)
    assert pg.surfarray.array3d(game.screen).std() > 10
key(pg.K_z)
key(pg.K_F9)
key(pg.K_ESCAPE)
assert game.paused
pg.quit()
"""
