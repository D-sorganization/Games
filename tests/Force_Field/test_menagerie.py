"""Exercise both new species and their counters in the real simulation."""

import os
import subprocess
import sys


def test_menagerie(tmp_path):
    subprocess.run(
        [sys.executable, "-c", SESSION],
        cwd=tmp_path,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
        check=True,
        timeout=60,
    )


SESSION = """
import pygame as pg
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
g.hero="Dieter"
for g.enhanced in (True,False):
    g.start_game()
    em,p,m,c=g.entity_manager,g.player,g.game_map,g.combat_system
    assert {'magnet','prism'} <= g.unlocked_weapons
    assert {"manta","shardback"} <= {mob.enemy_type for mob in em.bots}
    em.reset()
    for y in range(1,11): m.grid[y][1:11]=[0]*10
    g.raycaster.np_grid[:]=m.grid
    p.x,p.y,p.angle=3.5,3.5,0
    crab=Bot(4.4,3.5,1,'shardback')
    ray=Bot(8,3.5,1,'manta')
    em.add_bot(crab)
    em.add_bot(ray)
    cats=g.sector.scouts
    cats.tick(g)
    assert crab.scent==360 and ray.scent==0
    crab.health=1000
    crab.take_damage(20)
    assert crab.health==970
    crab.gel=360
    for _ in range(360): crab.update(m,p,[])
    assert crab.scent==0
    crab.take_damage(30)
    assert crab.health==950
    for g.third_person in (True,False):
        g.renderer.render_game(g)
    crab.gel=crab.gust=0
    for b in (crab,ray):
        b.attack_timer=0
        b.pain_timer=0
        shot=b.update(m,p,[])
        assert shot and not shot.is_player
    p.switch_weapon('magnet')
    c.fire_weapon()
    assert crab.gust>0
    c.fire_weapon(True)
    assert ray.gust>0
    ray.freeze(50)
    hidden=Bot(5.5,6.5,1,"manta")
    hidden.freeze(50)
    m.grid[5][4]=1
    em.add_bot(hidden)
    p.switch_weapon('prism')
    c.fire_weapon()
    assert crab.frozen
    old=crab.health
    c.fire_weapon(True)
    assert not crab.frozen and crab.health<old
    assert hidden.frozen and not ray.frozen
    g.renderer.render_game(g)
"""
