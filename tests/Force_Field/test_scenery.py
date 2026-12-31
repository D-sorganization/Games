"""Sector transitions must replace both the cached scene and physical maze."""

import os
import subprocess
import sys


def test_sector_scenery():
    subprocess.run(
        [sys.executable, "-c", PLAY],
        check=True,
        timeout=60,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
    )


PLAY = """
import pygame as pg
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager
pg.init()
from games.Force_Field.src.visibility import project
from types import SimpleNamespace
import math
assert project(SimpleNamespace(x=0,y=0,angle=math.pi/2),1,0,.55,True) is None
g=Game(NullSoundManager())
g.start_game()
previous=g.game_map
skies=set()
walls=set()
for level in range(1,15):
    g.level=level
    g.start_level()
    if level>1:
        assert previous is not g.game_map
    previous=g.game_map
    g.renderer.render_game(g)
    cast=g.raycaster
    assert cast.game_map is g.game_map
    skies.add(hash(pg.image.tobytes(pg.transform.scale(cast.sky,(128,32)),"RGB")))
    if cast.world:
        panel = cast.world.atlas.read()[:256*256*4]
    else:
        panel = cast.wall_bank[-1].tobytes()
    walls.add(hash(panel))
assert len(skies)==len(walls)==14
"""
