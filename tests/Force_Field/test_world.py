"""Exercise the real 3D pipeline outside the unit suite's SDL stub."""

import os
import subprocess
import sys


def test_depth_and_flash() -> None:
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, "-c", SCENE], env=env, check=True, timeout=75)


SCENE = """
from games.Force_Field.src import world
import pygame as pg, math, numpy as np
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
g.enhanced=True
g.start_game()
p,c=g.player,g.raycaster
p.x,p.y,p.angle=20.5,17.5,math.pi/2
g.entity_manager.reset()
shape=world.mesh(c.game_map)
assert shape.shape[0]%3==0 and np.isfinite(shape).all()
if world.device():
    p.pitch=-150
    c.draw(g,0)
    assert c.world and c.cover.depth[640,630]<2
    assert c.cover.depth[640,275]>4
    before=pg.surfarray.array3d(g.screen)
    g.particle_system.blast(20.5,19,"c4")
    c.draw(g,0)
    assert pg.surfarray.array3d(g.screen)[:,400:].mean()>before[:,400:].mean()
    c.set_render_scale(4)
    c.draw(g,0)
    assert c.cover.depth[640,630]<2
    assert c.world.ctx.error == "GL_NO_ERROR"
    del c
    g.selected_start_level=2
    g.start_game()
    for scale in (1,2,4):
        g.raycaster.set_render_scale(scale)
        g.raycaster.draw(g,0)
        assert g.raycaster.world.ctx.error == "GL_NO_ERROR"
g.enhanced=False
g.start_game()
g.raycaster.draw(g,0)
assert not getattr(g.raycaster,'world',None)
"""
