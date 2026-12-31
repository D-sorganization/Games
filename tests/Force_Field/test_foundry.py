"""Visit both storeys of the same crossing and breach a real wall."""

import os
import subprocess
import sys


def test_foundry():
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    subprocess.run([sys.executable, "-c", ROUTE], check=True, env=env, timeout=55)


ROUTE = """
import pygame as pg,math,random
from games.Force_Field.src.game import Game
from games.Force_Field.src import foundry,world
from games.shared.sound_manager_base import NullSoundManager
pg.init()
random.seed(173)
g=Game(NullSoundManager())
g.enhanced=True
g.selected_start_level=3
g.start_game()
g.entity_manager.reset()
p,m=g.player,g.game_map
land=m.terrain
if not land.site:
    foundry.build(m)
    g.raycaster.np_grid[:]=m.grid
p.x,p.y,p.angle=12.5,13.5,math.pi/2
def walk(n):
    for _ in range(n):
        p.move(m,[],speed=.1)
        p.update()
        land.tick(g)
walk(70)
p.angle=0
walk(80)
assert p.upper and abs(p.x-20.5)<.01
high=land.eye(p)
from games.Force_Field.src.terrain import has_line_of_sight
assert not has_line_of_sight(20.5,20.5,p.x,p.y,m,True)
assert g.sector.warp(g) and not p.upper and g.sector.warp(g) and p.upper
assert high>3 and not p.falling
if world.device():g.renderer.render_game(g)
p.angle=math.pi/2
walk(28)
assert p.y>23.2 and p.elevation>1.5
walk(2)
assert not p.upper and p.elevation>0
walk(70)
assert not p.falling and p.health==100
p.x,p.y,p.angle=20.5,14.5,math.pi/2
walk(60)
assert not p.upper and high-land.eye(p)>1.4 and p.headroom<2
assert not foundry.clear(land,20.5,20.5,20.5,20.5,1.7,high)
if world.device():g.renderer.render_game(g)
x,y=next(iter(land.crates))
p.x,p.y,p.angle=x+.5,y-1.5,math.pi/2
assert m.is_wall(x,y)
p.switch_weapon("rifle")
for _ in range(5):g.combat_system.fire_weapon()
assert not m.is_wall(x,y) and not g.raycaster.np_grid[y,x]
assert g.particle_system.blasts
from games.Force_Field.src.projectile import Projectile
x,y=next(iter(land.crates))
charge=Projectile(x+.5,y-.1,0,100,.1,True,weapon_type="c4")
g.entity_manager.add_projectile(charge)
g.combat_system._detonate()
assert not charge.alive and not m.is_wall(x,y)
if world.device():g.renderer.render_game(g)
"""


def test_windowed_crossing():
    """Exercise the SDL presenter and the offscreen GL context together."""
    import shutil

    if shutil.which("xvfb-run") and shutil.which("xauth"):
        env = dict(os.environ, SDL_VIDEODRIVER="x11", SDL_AUDIODRIVER="dummy")
        subprocess.run(
            ["xvfb-run", "-a", sys.executable, "-c", ROUTE],
            check=True,
            env=env,
            timeout=65,
        )
