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
assert g.hero=='Dayna' and len(team.members)==9 and len(g.sector.scouts.cats)==3
g.entity_manager.reset()
p=g.player
p.health=64
for _ in range(20):
    team.tick(g)
j=team.members["Jasper"]
spot=(j.x,j.y)
g.sector.guard=None
press(pg.K_t)
assert g.hero=="Jasper" and "Dayna" in team.members
assert p.health==64 and g.player.health==100 and (g.player.x,g.player.y)==spot
initial_scale=g.render_scale
for key,name in [(pg.K_F6,"Claire"),(pg.K_F7,"Opa"),(pg.K_F8,"Oma"),(pg.K_F9,"Ezri"),
    (pg.K_F10,"Zac")]:
    press(key)
    assert g.hero==name and name not in team.members and len(team.members)==9
    assert p.health==64
assert g.render_scale==initial_scale
press(pg.K_F11)
assert g.render_scale!=initial_scale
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
    game.combat_system.hazard_hit.assert_called_once_with(enemy, 9, "Claire")


def test_regrouping_does_not_stack_bodies_on_the_leader():
    from types import SimpleNamespace
    from unittest.mock import patch

    from games.Force_Field.src.squad import Squad, Wing

    team = Squad()
    game = SimpleNamespace(
        player=SimpleNamespace(x=4.0, y=6.0, alive=True, angle=0.0),
        squad_mode=True,
        lives=2,
        unlocked_weapons={"rifle", "pistol"},
        loadout=["rifle"],
        game_map=SimpleNamespace(is_wall=lambda *args: True),
        orders="Regroup",
        hero="Dayna",
    )
    with patch.object(Wing, "advance"):
        team.tick(game)
    with patch("games.Force_Field.src.squad.place", return_value=None) as project:
        team.draw(game)
        project.assert_not_called()
        team.members["Oma"].x += 2
        team.draw(game)
        project.assert_called_once()
