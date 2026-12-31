"""Both editions exercise the live camera, controls and weapon dispatch."""

import os
import subprocess
import sys


def test_storm_and_lobs(tmp_path):
    subprocess.run(
        [sys.executable, "-c", SESSION],
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
        cwd=tmp_path,
        timeout=55,
        check=True,
    )


SESSION = """
import pygame as pg, math
from games.Force_Field.src import wizard, visibility
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.game import Game
from games.Force_Field.src.input_manager import InputManager
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
g.input_manager=InputManager("custom")
wizard.launch(g)
pg.event.post(pg.event.Event(pg.KEYDOWN,key=pg.K_RIGHTBRACKET))
wizard.handle(g)
assert InputManager("custom").fov==65
pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=wizard.FOV.center))
wizard.handle(g)
assert g.input_manager.fov==75
pg.event.post(pg.event.Event(pg.MOUSEMOTION,buttons=(1,0,0),pos=wizard.TRACK.midright))
wizard.handle(g)
assert InputManager("custom").fov==105
pg.event.post(pg.event.Event(pg.JOYBUTTONDOWN,button=4))
wizard.handle(g)
assert InputManager("custom").fov==45
g.input_manager.set_fov(75)
assert wizard.row(len(g.input_manager.bindings)-1).right<=1280
for g.enhanced in (True,False):
    g.start_game()
    g.aim_assist=False
    p,arena,em,c=g.player,g.game_map,g.entity_manager,g.combat_system
    em.reset()
    p.x,p.y,p.angle=3.5,3.5,0
    for row in arena.grid[1:15]: row[1:20]=[0]*19
    cast=g.raycaster
    cast.np_grid[:]=arena.grid
    for g.third_person,p.zoomed,fov in ((False,False,75),(False,True,37.5),
                                        (True,False,60),(False,False,75)):
        g.renderer.render_game(g)
        assert math.isclose(math.degrees(cast.half)*2,fov)
        rays=cast.deltas_zoomed if p.zoomed else cast.deltas
        assert math.isclose(rays[-1],cast.half)
        assert math.isclose(visibility.project(p,6.5,3.5,cast.half).unit,720*60/fov/3)
    for name in ("slimer","snot","diaper"):
        p.switch_weapon(name)
        for pitch in (0,130):
            p.pitch=pitch
            c.fire_weapon()
            shot=em.projectiles.pop()
            assert shot.vz>0 and shot.gravity>0
            heights=[]
            arena.grid[3][7]=1
            for _ in range(100):
                shot.update(arena)
                heights.append(shot.z)
                if not shot.alive: break
            assert max(heights)>heights[0] and not shot.alive
            assert (shot.x>8)==bool(pitch)
    arena.grid[3][7]=0
    a,b,hid=[Bot(8.5,y,1,"beast") for y in (3.5,2.5,6.5)]
    for bot in (a,b,hid):
        bot.health=1000
        em.add_bot(bot)
    arena.grid[5][8]=1
    p.pitch=0
    p.switch_weapon("lightning")
    c.fire_weapon()
    assert a.health<1000 and b.health==hid.health==1000
    c.fire_weapon(True)
    assert p.shield_active and b.health<1000 and hid.health==1000
    g.renderer.render_game(g)
    p.switch_weapon("bands")
    c.fire_weapon()
    c.fire_weapon(True)
    assert len(em.projectiles)==10 and len({s.angle for s in em.projectiles})==9
    assert all(s.shooter==g.hero for s in em.projectiles)
"""
