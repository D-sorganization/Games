"""Traverse real Breach sectors outside the suite's stub SDL import."""

import subprocess
import sys


def test_crossings_and_rescue():
    subprocess.run([sys.executable, "-c", SCENE], check=True, timeout=45)


SCENE = """
import os
os.environ.update(SDL_VIDEODRIVER="dummy",SDL_AUDIODRIVER="dummy")
import pygame as pg, random, math
from games.Force_Field.src.game import Game
from games.Force_Field.src.squad import route
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
for level,kind in [(1,'void'),(2,'lava'),(3,'water')]:
    g.selected_start_level=level
    g.enhanced=True
    random.seed(17)
    g.start_game()
    p,m=g.player,g.game_map
    land=m.terrain
    assert land.kind==kind and land.z.max()>=0.8
    assert not land.unsafe(40,40)
    assert not land.unsafe(-1,-1)
    assert not land.unsafe(p.x,p.y)
    assert not any(land.unsafe(b.x,b.y) for b in g.bots)
    path=route(m,(20.5,13.5),(20.5,26.5))
    assert path and not any(land.unsafe(*pt) for pt in path)
    detour=route(m,(23.5,15.5),(23.5,25.5))
    assert detour and not any(land.unsafe(*pt) for pt in detour)
    p.x,p.y,p.angle=20.5,13.5,math.pi/2
    for _ in range(65):
        p.move(m,[],speed=0.2)
        land.tick(g)
        p.update()
    assert p.y>26 and p.health==100
    for g.third_person in (True,False):
        g.renderer.render_game(g)
        assert g.raycaster.eye>0.5
    p.x,p.y=20.5,20.5
    land.tick(g)
    p.invincible=False
    p.x=23.5
    assert land.unsafe(p.x,p.y)
    for _ in range(60): land.tick(g)
    assert not land.unsafe(p.x,p.y) and p.health<100
g.enhanced=False
g.start_game()
assert g.game_map.terrain is None
"""
