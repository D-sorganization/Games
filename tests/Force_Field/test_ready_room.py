"""The front end uses the same equipment, geometry and keys as gameplay."""

import os
import subprocess
import sys
from types import SimpleNamespace

import pygame as pg

from games.Force_Field.src import outfitter
from games.Force_Field.src.constants import WEAPONS
from games.Force_Field.src.game_session import kit
from games.Force_Field.src.midway import MIDWAY


def test_quick_kits_preserve_custom_and_personal_weapons() -> None:
    g = SimpleNamespace(
        loadout=["prism", "hive"],
        hero="William",
        william_kit=["diaper"],
        arsenal_index=None,
    )
    assert outfitter.keyboard(g, ord("p"))
    assert kit(g) == ["diaper", *MIDWAY, "pistol"]
    assert outfitter.pointer(g, outfitter.PRESET.center)
    assert kit(g)[1] == "rifle"
    outfitter.keyboard(g, ord("p"))
    assert len(kit(g)) == len(WEAPONS) - 1
    outfitter.keyboard(g, ord("p"))
    assert kit(g) == ["diaper", "prism", "hive", "pistol"]
    assert g.william_kit == ["diaper"]


def test_ragged_column_navigation() -> None:
    g = SimpleNamespace(arsenal_index=2)
    assert outfitter.keyboard(g, pg.K_UP)
    assert g.arsenal_index == 26
    outfitter.keyboard(g, pg.K_DOWN)
    assert g.arsenal_index == 2


def test_real_ready_room() -> None:
    env = dict(
        os.environ, FF_SOFTWARE="1", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"
    )
    subprocess.run([sys.executable, "-c", SCENE], check=True, env=env, timeout=50)


SCENE = """
import pygame as pg
from games.Force_Field.src import breach_ui,crew,ready_room,outfitter,design
from games.Force_Field.src import constants as cfg
from games.Force_Field.src.game import Game
from games.Force_Field.src.edition import Edition
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g=Game(NullSoundManager())
for g.edition in Edition:
    breach_ui.title(g)
    for i in range(3):
        assert g.screen.get_rect().contains(breach_ui.button(i))
        assert not breach_ui.button(i).colliderect(breach_ui.scenery_button())
regions=[outfitter.slot(i) for i in range(len(cfg.WEAPONS))]
regions.extend([crew.card(i) for i in range(len(crew.NAMES))])
regions.extend([outfitter.setting(i) for i in range(4)])
regions.extend([outfitter.ASSIST,outfitter.COMMAND,outfitter.PRESET])
regions.extend([ready_room.PREVIEW,outfitter.MODE])
for i,region in enumerate(regions):
    assert g.screen.get_rect().contains(region)
    assert region.collidelist(regions[:i])==-1
for i,weapon in enumerate(cfg.WEAPONS):
    g.hero=crew.NAMES[i%len(crew.NAMES)]
    g.squad_mode=bool(i%2)
    g.arsenal_index=i
    outfitter.draw(g)
    assert not g.screen.get_locked() and g.screen.get_clip()==g.screen.get_rect()
    title=cfg.WEAPONS[weapon]["name"]
    assert design.font(16).size(title)[0]<outfitter.slot(i).width-40
g.start_game()
assert (int(g.player.x),int(g.player.y)) in g.visited_cells
pg.quit()
"""
