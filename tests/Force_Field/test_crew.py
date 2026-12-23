from types import SimpleNamespace
from unittest.mock import MagicMock

import pygame as pg
import pytest

from games.Force_Field.src import crew, outfitter
from games.Force_Field.src.gameplay_runtime import check_kill_combo


def test_cycle_and_pick_by_mouse():
    expected_names = (
        "Dayna",
        "Jasper",
        "Jens",
        "Dieter",
        "William",
        "Claire",
        "Opa",
        "Oma",
        "Ezri",
        "Zac",
    )
    assert crew.NAMES == expected_names
    g = SimpleNamespace(hero="Dayna", arsenal_index=None)
    for expected in (*expected_names[1:], "Dayna"):
        assert outfitter.keyboard(g, pg.K_c)
        assert g.hero == expected
    for i, expected in enumerate(crew.NAMES):
        tile = crew.card(i)
        assert (
            tile.left >= 0
            and tile.right <= 1280
            and 505 <= tile.top < tile.bottom <= 600
        )
        assert not any(crew.card(j).colliderect(tile) for j in range(i))
        assert outfitter.pointer(g, crew.card(i).center)
        assert g.hero == expected
    with pytest.raises(ValueError):
        crew.card(-1)


def test_william_kills_include_delayed_damage_and_do_not_repeat():
    g = MagicMock(
        hero="William", kills=1, announced=0, voice_ticks=0, kill_combo_timer=0
    )
    check_kill_combo(g)
    check_kill_combo(g)
    assert g.sound_manager.play_sound.call_count == 1
    g.sound_manager.play_sound.assert_called_with("bay_bee")
    g.kills = 2
    check_kill_combo(g)
    assert g.sound_manager.play_sound.call_count == 1
    for _ in range(105):
        check_kill_combo(g)
    g.sound_manager.play_sound.assert_called_with("wee_oh")
    g.hero = "Jasper"
    g.kills = 3
    check_kill_combo(g)
    assert g.sound_manager.play_sound.call_count == 2


def test_toddler_has_shorter_steps_and_swings_side_to_side():
    assert crew.stride("William", 0.5)[0] != crew.stride("Jens", 0.5)[0]
    assert crew.stride("William", 0.5)[1] > 0
    assert crew.stride("William", 1.5)[1] < 0


def test_family_gaits_and_heights():
    assert crew.rig.HEIGHTS["Dayna"] == 434
    for name in ("Claire", "Ezri"):
        assert 245 < crew.rig.HEIGHTS[name] < 345
        assert crew.stride(name, 0.5) != crew.stride("Dayna", 0.5)
    for name in ("Oma", "Opa"):
        assert crew.stride(name, 1.0) != crew.stride("Dayna", 1.0)
