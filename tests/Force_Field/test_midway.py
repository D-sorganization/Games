"""Trick weapons use the normal combat, ammo and kill-credit pipeline."""

import math
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.combat_system import CombatSystem
from games.Force_Field.src.constants import WEAPONS
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.input_manager import InputManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player

MIDWAY = ("duck", "pizza", "popcorn", "bubble", "disco", "plunger")


@pytest.fixture
def game() -> SimpleNamespace:
    """Spawn in a controlled flat arena with a small number of known targets."""
    arena = Map(24)
    for row in arena.grid[1:-1]:
        row[1:-1] = [0] * 22
    scene = SimpleNamespace(
        player=Player(5.5, 10.5, 0),
        game_map=arena,
        hero="Jasper",
        entity_manager=EntityManager(),
        sound_manager=MagicMock(),
        particle_system=MagicMock(),
        aim_assist=False,
        add_message=MagicMock(),
        kills=0,
        tally={"Jasper": 0},
        kill_combo_count=0,
        screen_shake=0,
    )
    scene.bots = scene.entity_manager.bots
    scene.combat_system = CombatSystem(scene)
    return scene


def fire(game: SimpleNamespace, name: str, alt: bool = False) -> list:
    assert name in WEAPONS
    game.player.switch_weapon(name)
    game.combat_system.fire_weapon(alt)
    return game.entity_manager.projectiles


def tick(game: SimpleNamespace, count: int) -> None:
    for _ in range(count):
        game.entity_manager.update_projectiles(game.game_map, game.player, game)


def enemy(game: SimpleNamespace, x: float, y: float = 10.5) -> Bot:
    monster = Bot(x, y, 1, "zombie")
    monster.health = 500
    game.entity_manager.add_bot(monster)
    return monster


@pytest.mark.parametrize("name", MIDWAY)
def test_shared_bindings_and_finite_lifetime(game: SimpleNamespace, name: str) -> None:
    assert name in InputManager.DEFAULT_BINDINGS
    assert ord(WEAPONS[name]["key"]) == InputManager.DEFAULT_BINDINGS[name]
    assert fire(game, name)
    tick(game, 260)
    assert not game.entity_manager.projectiles


def test_bank_a_duck_for_bonus_damage(game: SimpleNamespace) -> None:
    game.game_map.grid[10][8] = 1
    target = enemy(game, 3)
    duck = fire(game, "duck")[0]
    tick(game, 10)
    assert duck.alive and math.cos(duck.angle) < 0 and duck.x < 8
    tick(game, 25)
    assert target.health < 500 - WEAPONS["duck"]["damage"]


def test_alt_ducks_have_distinct_directions(game: SimpleNamespace) -> None:
    assert len({shot.angle for shot in fire(game, "duck", True)}) == 5


def test_pizza_cuts_on_each_pass_and_catches(game: SimpleNamespace) -> None:
    first, last = enemy(game, 7), enemy(game, 10)
    fire(game, "pizza")
    tick(game, 70)
    assert first.health == last.health == 500 - 2 * WEAPONS["pizza"]["damage"]
    assert not game.entity_manager.projectiles


def test_popcorn_splits_only_once(game: SimpleNamespace) -> None:
    game.game_map.grid[10][8] = 1
    fire(game, "popcorn")
    tick(game, 9)
    kernels = game.entity_manager.projectiles
    assert len(kernels) == 8 and all(k.weapon_type == "kernel" for k in kernels)
    tick(game, 2)
    assert len(game.entity_manager.projectiles) == 5  # Three strike the wall.
    tick(game, 20)
    assert not game.entity_manager.projectiles


def test_suds_pin_then_pop_with_cover(game: SimpleNamespace) -> None:
    target = enemy(game, 7)
    other = enemy(game, 7, 12.5)
    game.game_map.grid[11][7] = 1
    fire(game, "bubble")
    tick(game, 12)
    assert target.suds > 0
    before = target.health
    target.update(game.game_map, game.player, [])
    assert target.x == 7
    fire(game, "bubble", True)
    assert target.suds == 0 and target.health < before and other.health == 500


def test_disco_pulses_have_occlusion_and_expire(game: SimpleNamespace) -> None:
    game.game_map.grid[10][8] = 1
    nearby, hidden = enemy(game, 7, 11.5), enemy(game, 9)
    fire(game, "disco")
    tick(game, 36)
    old = nearby.health
    tick(game, 46)
    assert nearby.health < old < 500 and hidden.health == 500
    tick(game, 110)
    assert not game.entity_manager.projectiles


def test_plunger_reels_a_target_or_the_carrier(game: SimpleNamespace) -> None:
    target = enemy(game, 9)
    fire(game, "plunger")
    tick(game, 14)
    assert target.gust and math.cos(target.gust_angle) < 0
    target.alive = False
    game.game_map.grid[10][9] = 1
    fire(game, "plunger", True)
    tick(game, 32)
    assert 6 < game.player.x < 8.85


def test_ricochet_cannot_cut_a_closed_diagonal(game: SimpleNamespace) -> None:
    game.player.angle = math.pi / 4
    game.game_map.grid[11][5] = game.game_map.grid[10][6] = 1
    target = enemy(game, 6.5, 11.5)
    fire(game, "duck")
    tick(game, 40)
    assert target.health == 500


def test_all_six_fit_the_briefing_and_the_controls() -> None:
    from games.Force_Field.src import outfitter, wizard

    assert len(WEAPONS) == 29
    for index in range(len(WEAPONS)):
        box = outfitter.slot(index)
        assert box.right <= 1120 and box.bottom <= 445
    for index in range(len(InputManager.DEFAULT_BINDINGS)):
        box = wizard.row(index)
        assert box.right <= 1210 and box.bottom < 590


def test_bubble_requires_a_target_to_pop(game: SimpleNamespace) -> None:
    fire(game, "bubble", True)
    assert not game.player.shield_active and not game.entity_manager.projectiles


def test_ducks_break_crates_instead_of_bouncing_through(game: SimpleNamespace) -> None:
    import numpy as np

    from games.Force_Field.src.terrain import Terrain

    arena = game.game_map
    arena.terrain = Terrain(arena, 3)
    arena.terrain.z.fill(0)
    arena.terrain.crates[8, 10] = 1
    arena.grid[10][8] = 1
    game.raycaster = SimpleNamespace(np_grid=np.asarray(arena.grid))
    fire(game, "duck")
    tick(game, 10)
    assert not arena.is_wall(8, 10)


@pytest.mark.parametrize("name", MIDWAY)
def test_projectiles_have_finite_solid_geometry(
    game: SimpleNamespace, name: str
) -> None:
    from games.Force_Field.src import midway_models
    from games.Force_Field.src.models import Pose

    shot = fire(game, name)[0]
    root = Pose([], (0, 0, 0))
    midway_models.payload(root, shot)
    assert len(root.parts) >= 4
    assert all(math.isfinite(number) for part in root.parts for number in part)


def test_weapon_sounds_have_unique_samples() -> None:
    import wave
    from pathlib import Path

    from games.Force_Field.src.sound import SoundManager

    files = SoundManager.SOUND_FILES
    samples = set()
    for key in (*["shoot_" + name for name in MIDWAY], "bank", "beat", "pop"):
        path = (
            Path(__file__).parents[2]
            / "src/games/Force_Field/assets/sounds"
            / files[key]
        )
        with wave.open(str(path), "rb") as audio:
            assert 0.05 <= audio.getnframes() / audio.getframerate() <= 0.8
            samples.add(audio.readframes(audio.getnframes()))
    assert len(samples) == len(MIDWAY) + 3


def test_duck_does_not_bank_on_an_uncrossed_side(game: SimpleNamespace) -> None:
    game.player.x, game.player.y = 5.96, 10.8
    game.player.angle = math.pi / 4
    game.game_map.grid[11][5] = 1
    duck = fire(game, "duck")[0]
    tick(game, 1)
    assert duck.banks == 0 and duck.x > 6 and duck.y > 11


def test_disc_pulse_marks_only_exposed_dancers(game: SimpleNamespace) -> None:
    game.game_map.grid[10][8] = 1
    near, far = enemy(game, 6.5), enemy(game, 9.1)
    fire(game, "disco", True)
    tick(game, 18)
    assert near.dance == 18 and not far.dance
    before = near.health
    for _ in range(18):
        near.update(game.game_map, game.player, [])
    assert near.dance == 0 and near.health == before
