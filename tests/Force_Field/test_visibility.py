"""Compare real SDL pixels with and without cover, using the same camera."""

import os
import subprocess
import sys
from pathlib import Path


def test_finite_cover_in_both_editions():
    env = dict(
        os.environ,
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
        PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"),
    )
    subprocess.run([sys.executable, "-c", SCENE], env=env, check=True, timeout=40)


SCENE = """
import random
import numpy as np
import pygame as pg
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager

pg.init()
random.seed(71)
game = Game(NullSoundManager())
game.start_game()
game.entity_manager.reset()
cast, p = game.raycaster, game.player
p.x, p.y, p.angle = 4.5, 9.0, 0
cast.np_grid[1:20, 1:20] = 0
cast.np_grid[1:20, 19] = 1
giant = Bot(11.5, 9, 1, "beast")
game.entity_manager.add_bot(giant)

def capture(wall, alive):
    cast.np_grid[8, 8] = wall
    giant.alive = alive
    cast.draw(game, 0)
    return pg.surfarray.array2d(game.screen)

for game.enhanced in (True, False):
    cases = [(1,False,0), (2,False,-35), (4,True,200), (8,False,60)]
    for quality, p.zoomed, p.pitch in cases:
        cast.set_render_scale(quality)
        clear = capture(0, True)
        backdrop = capture(0, False)
        wall = capture(1, False)
        actual = capture(1, True)
        silhouette = clear != backdrop
        roof = 360 + p.pitch - int(360*(2 if p.zoomed else 1)/3.5)
        # Left half of the monster crosses the near wall. A narrow gap
        # around the roof and the center ray avoids rounding ambiguity.
        exposed = np.s_[550:636, :roof-2]
        hidden = np.s_[550:636, roof+2:360+p.pitch]
        assert silhouette[exposed].sum() > 100
        assert silhouette[hidden].sum() > 100
        assert np.array_equal(actual[exposed], clear[exposed]), (game.enhanced,quality)
        assert np.array_equal(actual[hidden], wall[hidden])
        assert np.array_equal(actual[645:720], clear[645:720])
    p.zoomed, p.pitch = False, 0
    giant.x = 4.69
    assert np.count_nonzero(capture(0,True) != capture(0,False)) > 100
    giant.x = 11.5

# Even when the center is visible, bright shot effects must stop at the wall.
from games.Force_Field.src.projectile import Projectile
from games.Force_Field.src.firelight import project
cast.set_render_scale(1)
baseline = capture(1, False)
shot = Projectile(11.5,9.04,0,5,0.1,z=0.5)
game.entity_manager.add_projectile(shot)
image = capture(1,False)
assert np.array_equal(image[:636],baseline[:636])
assert np.any(image[645:]!=baseline[645:])
# An airborne shot behind a wall is visible only above the roof.
assert project(cast,p,11.5,8.9,0.5) is None
assert project(cast,p,11.5,8.9,2) is not None
# A projectile off-axis stays aligned with the floor and monsters.
assert project(cast,p,11.5,11.5,0.5)[2] == 720/7
"""
