"""Drive both editions through real menu events and fixed squad ticks."""

import os
import subprocess
import sys


def test_orders_and_kill_ownership():
    subprocess.run(
        [sys.executable, "-c", SESSION],
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
        check=True,
        timeout=50,
    )


SESSION = """
import math, random
import pygame as pg
from games.Force_Field.src import hive, squad
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g = Game(NullSoundManager())
def press(key):
    pg.event.post(pg.event.Event(pg.KEYDOWN, key=key))
    run_frame(g)
def exercise(edition):
    random.seed(34)
    g.enhanced, g.squad_mode, g.hero = edition, True, 'Dayna'
    g.state = GameState.MAP_SELECT
    g.start_game()
    assert g.orders == 'Seek and destroy' and sum(g.tally.values()) == 0
    g.state = GameState.PLAYING
    team, p, arena = g.sector.squad, g.player, g.game_map
    p.x = p.y = 3.5
    # The comparison needs identical geometry in both hand-built arenas.
    arena.terrain = None
    g.entity_manager.reset()
    for y in range(1,24):
        for x in range(1,24):
            arena.grid[y][x] = int(x==10 and y<16)
    for y in (3.5, 19.5):
        bot = Bot(19.5, y, 1, 'beast')
        bot.health = 18
        g.entity_manager.add_bot(bot)
    for _ in range(240):
        team.tick(g)
        assert all(not arena.is_wall(m.x,m.y) for m in team.members.values())
    assert sum(g.tally.values()) == g.kills == 2 and not g.tally['Dayna']
    assert any(m.x > 10 for m in team.members.values())
    hive.launch(g,True)
    shell = g.entity_manager.projectiles[-1]
    press(pg.K_ESCAPE)
    ticks = team.ticks
    press(pg.K_F10)
    assert g.paused and g.hero == 'Zac' and team.ticks == ticks
    top = squad.ranking(g)[0]
    pos = squad.score_row(0,squad.EXPANDED).center
    pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=pos))
    run_frame(g)
    assert g.hero == top and g.tally[top] == max(g.tally.values())
    pg.event.post(pg.event.Event(pg.JOYBUTTONDOWN,button=5))
    run_frame(g)
    assert g.hero != top and g.paused and team.ticks == ticks
    press(pg.K_o)
    assert g.orders == 'Defence'
    press(pg.K_ESCAPE)
    p=g.player
    anchor = p.x, p.y
    p.x,p.y = (21.5,20.5) if p.x < 10 else (2.5,2.5)
    for _ in range(420): team.tick(g)
    assert all(math.dist((m.x,m.y),anchor)<7 for m in team.members.values())
    g.orders = 'Regroup'
    for _ in range(420): team.tick(g)
    assert all(math.hypot(m.x-p.x,m.y-p.y)<6 for m in team.members.values())
    assert len({(int(m.x),int(m.y)) for m in team.members.values()}) == 9
    hive.burst(g,shell)
    bee = g.entity_manager.projectiles[-1]
    target = Bot(bee.x,bee.y,1,'beast')
    target.health, bee.age = 1, 6
    g.entity_manager.add_bot(target)
    hive.advance(g,bee)
    assert g.tally['Dayna'] == 1 and sum(g.tally.values()) == g.kills
    g.start_level()
    assert g.tally['Dayna'] == 1
    g.orders = 'Seek and destroy'
    return g.tally
assert exercise(True) == exercise(False)
"""
