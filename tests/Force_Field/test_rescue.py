"""Exercise handoffs, incoming fire and field rescues in a real session."""

import os
import subprocess
import sys


def test_individual_crew():
    subprocess.run(
        [sys.executable, "-c", SESSION],
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
        check=True,
        timeout=55,
    )


SESSION = """
import random, pygame as pg
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.game import Game
from games.Force_Field.src.gameplay_runtime import check_game_over
from games.Force_Field.src.projectile import Projectile
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
for g.enhanced in (True,False):
    random.seed(51)
    g.hero, g.squad_mode, g.selected_lives = 'Dayna', True, 2
    g.loadout = ['rifle','shotgun']
    g.start_game()
    g.state=GameState.PLAYING
    arena,team,em=g.game_map,g.sector.squad,g.entity_manager
    em.reset()
    for row in arena.grid[1:11]: row[1:11]=[0]*10
    dayna=g.player
    dayna.x=dayna.y=3.5
    team.tick(g)
    dayna.health=37
    dayna.weapon_state['rifle']['clip']=4
    g.unlocked_weapons.add('laser')
    team.switch(g,'Oma')
    assert g.player is not dayna and g.player.health==100
    assert 'laser' not in g.unlocked_weapons
    assert g.player.weapon_state['rifle']['clip']==15
    g.lives=1
    g.player.switch_weapon('shotgun')
    team.switch(g,'Dayna')
    assert g.player is dayna and g.lives==2 and dayna.health==37
    assert 'laser' in g.unlocked_weapons and dayna.weapon_state['rifle']['clip']==4
    oma=team.members['Oma']
    assert oma.lives==1 and oma.body.current_weapon=='shotgun'
    oma.x=oma.body.x=5.5
    oma.y=oma.body.y=3.5
    oma.body.invincible=False
    bot=Bot(6.5,3.5,1,'beast')
    assert team.target(g,bot) is oma.body
    shot=Projectile(5.5,3.5,0,120,.1,z=.5)
    em._advance(shot,arena,dayna,g)
    assert not shot.alive and not oma.body.alive and dayna.health==37
    team.switch(g,'Oma')
    assert g.hero=='Dayna' and team.target(g,bot) is not oma.body
    arena.grid[3][4]=1
    assert not team.revive(g)
    arena.grid[3][4]=0
    pg.event.post(pg.event.Event(pg.KEYDOWN,key=pg.K_r))
    g.game_input_handler.handle_game_events()
    assert oma.body.alive and oma.body.health==50 and oma.lives==1
    dayna.invincible=False
    dayna.take_damage(100)
    assert check_game_over(g) and g.player.alive and g.hero!='Dayna'
    for _ in range(900): team.tick(g)
    assert dayna.alive and team.members['Dayna'].lives==1
    g.start_level()
    g.sector.squad.tick(g)
    assert g.sector.squad.members['Oma'].body.health==50
    assert 'laser' in g.sector.squad.members['Dayna'].gear
    for m in g.sector.squad.members.values():
        m.lives=1
        m.body.alive=False
    g.lives=1
    g.player.alive=False
    assert check_game_over(g) and g.state==GameState.GAME_OVER
"""
