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
        # A wall casts a real shadow to either side even on visible ground.
        # Compare the exact actor mask relative to the corresponding background.
        open_side=np.s_[645:720, :]
        assert np.array_equal((actual!=wall)[open_side], silhouette[open_side])
        intact=open_side[0], slice(max(0,roof-20), 360+p.pitch)
        assert np.array_equal(actual[intact],clear[intact])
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

# At this corner a prop can straddle the wall with its origin on either side.
from games.Force_Field.src import salvage
from games.Force_Field.src.gas import Cloud
from games.Force_Field.src.scouts import Scout
from games.Force_Field.src.squad import Wing
from games.Force_Field.src.wildfire import Blast

game.entity_manager.reset()
game.game_map.grid = cast.np_grid.tolist()
for quality in (1,8):
    cast.set_render_scale(quality)
    for y in (9.02, 8.98):
        x = 11.5
        game.entity_manager.reset()
        game.entity_manager.add_bot(Bot(x,y,1,"health_pack"))
        game.sector.scouts.cats = [Scout("Pixel",x,y)]
        game.sector.squad.members = {"Claire": Wing("Claire",x,y)}
        game.combat_system.gas.clouds = [Cloud(x,y)]
        layers = {
            "gate": lambda: salvage.gate(game,x,y),
            "drop": lambda: salvage.drops(game),
            "squad": lambda: game.sector.squad.draw(game),
            "cat": lambda: game.sector.scouts.draw(game),
            "gas": lambda: game.combat_system.gas.draw(game),
            "burst": lambda: Blast(x,y,"rocket",8).draw(game),
        }
        cast.draw(game, 11)
        bg = game.screen.copy()
        for name, draw in layers.items():
            game.screen.blit(bg,(0,0))
            draw()
            diff = pg.surfarray.array2d(game.screen) != pg.surfarray.array2d(bg)
            assert not diff[520:638,275:460].any(), (name, "leak", y)
            assert diff[643:715,275:460].any(), (name, "missing", y)
            assert not game.screen.get_locked()
            assert game.screen.get_rect() == game.screen.get_clip()

# A label near a wall must fit completely on an exposed part of the gate.
from unittest.mock import patch

tag = pg.Surface((36,14))
tag.fill((231,17,89))
game.screen.blit(bg,(0,0))
with patch.object(salvage,"font") as font:
    font.return_value.render.return_value = tag
    salvage.gate(game,9,9.02)
pixels = pg.surfarray.array3d(game.screen)
assert np.count_nonzero((pixels == [231,17,89]).all(axis=2)) == 36*14

# Switching to a shoulder view must use the shifted eye, not the player origin.
from games.Force_Field.src import camera, visibility
game.third_person = True
game.entity_manager.reset()
view = camera.perspective(game)
assert view.player.x < game.player.x
for eye in (view,game):
    for eye.player.zoomed in (True,False):
        eye.player.pitch = 19
        cast.draw(eye,12)
        point = visibility.place(eye,11.5,9.05)
        assert point.feet == round(391 + point.unit/2)
        assert point.unit == 720*cast.zoom/point.depth
        assert point.depth >= 7
        assert visibility.place(eye,1,9) is None

# A newly uncovered column must not keep the previous frame's depth.
p.zoomed = False
p.pitch = 0
cast.np_grid[8:10,8]=1
cast.draw(game,0)
bg = pg.surfarray.array2d(game.screen)
salvage.gate(game,11.5,9.0)
assert np.array_equal(bg,pg.surfarray.array2d(game.screen))
cast.np_grid[8:10,8]=0
cast.draw(game,0)
bg = pg.surfarray.array2d(game.screen)
salvage.gate(game,11.5,9.0)
assert not np.array_equal(bg,pg.surfarray.array2d(game.screen))
"""
