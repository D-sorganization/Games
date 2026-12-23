"""Formation and control transfer share the real game input path."""

import os
import subprocess
import sys


def test_squad_deploy_and_transfer():
    subprocess.run(
        [sys.executable, "-c", PLAY],
        check=True,
        timeout=50,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
    )


PLAY = """
import pygame as pg
import random
from games.Force_Field.src.game import Game
from games.Force_Field.src.game_loop import run_frame
from games.shared.constants import GameState
from games.shared.sound_manager_base import NullSoundManager
pg.init()
random.seed(42)
g = Game(NullSoundManager())
def press(key):
    pg.event.post(pg.event.Event(pg.KEYDOWN,key=key))
    run_frame(g)
g.state=GameState.MAP_SELECT
assert not g.squad_mode
press(pg.K_s)
assert g.squad_mode
g.start_game()
g.state=GameState.PLAYING
run_frame(g)
team=g.sector.squad
assert len(team.members)==4 and len(g.sector.scouts.cats)==3
g.entity_manager.reset()
p=g.player
p.health=64
for _ in range(20):
    team.tick(g)
j=team.members["Jasper"]
spot=(j.x,j.y)
g.sector.guard=None
press(pg.K_t)
assert g.hero=="Jasper" and "Claire" in team.members
assert p.health==64 and (p.x,p.y)==spot
press(pg.K_F5)
assert g.hero=="William"
press(pg.K_ESCAPE)
press(pg.K_t)
assert g.hero=="William"
g.paused=False
g.start_level()
assert not g.sector.squad.members
g.squad_mode=False
press(pg.K_t)
assert g.hero=="William" and not g.sector.squad.members
"""


def test_cover_stops_assists():
    from unittest.mock import MagicMock

    from games.Force_Field.src.squad import Wing

    game = MagicMock()
    wing = Wing("Claire", 2.5, 2.5)
    enemy = MagicMock(x=6.5, y=2.5)
    game.entity_manager.get_active_enemies.return_value = [enemy]
    game.game_map.width = game.game_map.height = 8
    game.game_map.grid = [[0] * 8 for _ in range(8)]
    game.game_map.grid[2][4] = 1
    wing.assist(game)
    game.combat_system.hazard_hit.assert_not_called()
    game.game_map.grid[2][4] = 0
    wing.assist(game)
    game.combat_system.hazard_hit.assert_called_once_with(enemy, 9)
