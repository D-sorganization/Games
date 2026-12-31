"""Exercise William's personal kit, splash, spell clouds and ignition at 60 Hz."""

import os
import subprocess
import sys


def test_william_kit():
    subprocess.run(
        [sys.executable, "-c", SESSION],
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
        timeout=45,
        check=True,
    )


SESSION = """
import pygame as pg
from games.Force_Field.src import game_session, outfitter, rig, wizard
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.game import Game
from games.shared.sound_manager_base import NullSoundManager
from games.shared.constants import GameState
pg.init()
g = Game(NullSoundManager())
for g.enhanced in (True,False):
    g.hero,g.squad_mode = 'William',True
    assert game_session.kit(g)[:2] == ['snot','diaper']
    assert 'snot' not in game_session.kit(g,'Dayna')
    index=list(rig.WEAPONS).index("snot")
    outfitter.toggle(g,index)
    assert game_session.kit(g)[0]=='diaper'
    outfitter.toggle(g,index)
    assert outfitter.slot(index+1).bottom < 445
    assert wizard.row(len(g.input_manager.bindings)-1).right <= 1280
    g.start_game()
    g.state=GameState.PLAYING
    p,em,arena,combat=g.player,g.entity_manager,g.game_map,g.combat_system
    assert p.current_weapon=='snot' and 'diaper' in g.unlocked_weapons
    p.x,p.y,p.angle=3.5,3.5,0
    em.reset()
    for row in arena.grid[1:11]: row[1:11]=[0]*10
    arena.grid[4][6]=1
    a,b,c=[Bot(6.5,y,1,'beast') for y in (3.5,2.5,5.5)]
    for bot in (a,b,c):
        bot.health=200
        em.add_bot(bot)
    em._update_spatial_grid()
    def shoot():
        assert p.shoot()
        combat.fire_weapon()
        for _ in range(45):
            em.update_projectiles(arena,p,g)
            p.update()
        assert not em.projectiles
    shoot()
    assert a.gel and b.gel and not c.gel
    pg.event.post(pg.event.Event(pg.KEYDOWN,key=pg.K_p))
    g.game_input_handler.handle_game_events()
    assert p.current_weapon=='diaper' and combat.secondary_blocker()
    shoot()
    gas=combat.gas
    assert len(gas.clouds)==1 and gas.clouds[0].diaper
    for _ in range(44):
        gas.tick(g)
        a.update(arena,p,[])
    assert 0<a.health<200 and c.health==200 and a.gel and a.x==6.5
    assert not combat.secondary_blocker() and p.fire_secondary()
    combat.fire_weapon(True)
    assert p.shield_active and not gas.clouds and not a.alive and c.alive
    assert g.tally["William"]==2
    assert g.particle_system.blasts[-1].kind=="diaper"
    g.squad_mode,g.hero=True,'Dayna'
    g.start_game()
    team=g.sector.squad
    team.tick(g)
    team.switch(g,"William")
    assert g.player.current_weapon=="snot" and "diaper" in g.unlocked_weapons
    team.switch(g,"Dayna")
    assert "snot" not in g.unlocked_weapons
    em.reset()
    for row in g.game_map.grid[1:10]: row[1:10]=[0]*9
    wing=team.members["William"]
    wing.x=wing.body.x=3.5
    wing.y=wing.body.y=3.5
    enemy=Bot(6.5,3.5,1,'beast')
    em.add_bot(enemy)
    em._update_spatial_grid()
    g.player.x=g.player.y=3.5
    g.player.invincible=False
    for weapon in ("snot","diaper"):
        wing.assist(g)
        shot=em.projectiles[0]
        assert shot.weapon_type==weapon and shot.shooter=="William"
        for _ in range(40):
            em.update_projectiles(g.game_map,g.player,g)
            wing.body.update()
    combat.gas.tick(g)
    assert enemy.gel and enemy.health<enemy.max_health
    assert g.player.health==100 and combat.gas.clouds and not combat.gas.primed(g)
    team.switch(g,"William")
    g.player.switch_weapon("diaper")
    assert not combat.secondary_blocker()
    g.player.shield_timer=0
    combat.fire_weapon(True)
    assert combat.gas.clouds and not g.player.shield_active
    g.hero,g.squad_mode="William",False
    g.start_game()
    assert g.player.current_weapon=="snot" and "diaper" in g.unlocked_weapons
"""
