"""Cold loading must never cost combat time or consume user input."""

import os
import subprocess
import sys


def test_preparing_a_sector_keeps_state_and_warms_the_required_poses() -> None:
    code = """
import random
import pygame as pg
from games.Force_Field.src import deploy, turntable, sector
from games.Force_Field.src.game import Game
from games.Force_Field.src.edition import Edition
from games.shared.sound_manager_base import NullSoundManager
pg.init()
random.seed(444)
g = Game(NullSoundManager())
g.edition = Edition.TERRAIN
g.cpu_foundry = True
g.selected_start_level = 10
g.squad_mode = True
g.start_game()
actions = []
pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_TAB))
clock = g.sector.clock
rng = random.getstate()
paint = deploy.card

def record(g, step, total, message):
    actions.append((step,total))
    paint(g,step,total,message)
    if step == total:
        g.level_start_time = -1000

deploy.card = record
before_deploy = pg.time.get_ticks()
deploy.prepare(g)
assert before_deploy <= g.level_start_time <= pg.time.get_ticks()
assert clock == g.sector.clock and rng == random.getstate()
assert pg.event.peek(pg.KEYDOWN) and not g.screen.get_locked()
assert actions[0][0] == 0 and actions[-1][0] == actions[-1][1]
assert all(a[0] <= b[0] and a[1]==b[1] for a,b in zip(actions,actions[1:]))
assert g.raycaster.world is None
before = turntable.frames.cache_info().misses
turntable.frames(sector.GUARDS[0])
for enemy in g.entity_manager.get_active_enemies():
    turntable.frames(enemy.enemy_type)
assert turntable.frames.cache_info().misses == before
pg.quit()
"""
    subprocess.run(
        [sys.executable, "-c", code],
        env=dict(
            os.environ,
            SDL_VIDEODRIVER="dummy",
            SDL_AUDIODRIVER="dummy",
            FF_SOFTWARE="1",
        ),
        check=True,
        timeout=55,
    )
