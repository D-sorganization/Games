"""Cover on one storey must also separate hazards, clouds and drone swarms."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from games.Force_Field.src import foundry, hive, solids
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.combat_system import CombatSystem
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player
from games.Force_Field.src.projectile import Projectile
from games.Force_Field.src.terrain import Terrain


@pytest.fixture
def crossing() -> SimpleNamespace:
    """Position a runner on an upper deck over a monster in the tunnel."""
    m = Map(40)
    for row in m.grid[1:-1]:
        row[1:-1] = [0] * 38
    m.terrain = Terrain(m, 3)
    foundry.build(m)
    p = Player(20.5, 20.5, 0)
    p.upper = True
    p.invincible = False
    game = SimpleNamespace(
        game_map=m,
        player=p,
        hero="Jens",
        entity_manager=EntityManager(),
        sound_manager=MagicMock(),
        particle_system=MagicMock(),
    )
    game.combat_system = CombatSystem(game)
    game.combat_system.hazard_hit = MagicMock()
    game.entity_manager.add_bot(Bot(p.x, p.y, 1, "zombie"))
    return game


def test_upper_charge_cannot_blast_through_roof(crossing: SimpleNamespace) -> None:
    charge = Projectile(20.5, 20.5, 0, 100, 0.15, True, weapon_type="c4")
    charge.z = 0.15 + foundry.TOP - crossing.game_map.terrain.floor(20.5, 20.5)
    crossing.entity_manager.add_projectile(charge)
    crossing.combat_system._detonate()
    crossing.combat_system.hazard_hit.assert_not_called()
    charge.alive = True
    charge.z = 0.4
    crossing.combat_system._detonate()
    crossing.combat_system.hazard_hit.assert_called_once()


def test_gas_respects_the_storey_of_each_actor(crossing: SimpleNamespace) -> None:
    gas = crossing.combat_system.gas
    gas.land(20.5, 20.5, "Jens", False)
    gas.tick(crossing)
    assert crossing.player.health == 100
    crossing.combat_system.hazard_hit.assert_called_once()
    gas.clouds.clear()
    gas.pulse = 0
    gas.release(crossing)
    gas.tick(crossing)
    assert crossing.player.health == 97
    crossing.combat_system.hazard_hit.assert_called_once()


@pytest.mark.parametrize("lob", [True, False])
def test_no_bee_stings_through_ceiling(crossing: SimpleNamespace, lob: bool) -> None:
    hive.launch(crossing, lob)
    arena, p = crossing.game_map, crossing.player
    land = arena.terrain
    for _ in range(9):
        assert crossing.entity_manager.projectiles
        for shot in crossing.entity_manager.projectiles:
            assert land.floor(shot.x, shot.y) + shot.z >= solids.TOP
        crossing.entity_manager.update_projectiles(arena, p, crossing)
    crossing.combat_system.hazard_hit.assert_not_called()


def test_shot_stops_at_a_vertical_step(crossing: SimpleNamespace) -> None:
    m = crossing.game_map
    m.terrain.z[3, 4] = 2
    for name in ("rocket", "plasma", "c4", "normal"):
        shot = Projectile(3.92, 3.5, 0, 60, 0.34, True, weapon_type=name)
        shot.update(m)
        assert shot.x < 4
        if name == "c4":
            assert shot.planted and shot.alive
        else:
            assert not shot.alive


def test_loft_retains_slope_during_minigun_substeps(crossing: SimpleNamespace) -> None:
    p = crossing.player
    p.pitch = -72
    p.x, p.y = 20.5, 20.94
    shot = Projectile(p.x, p.y, 0, 20, 2.0, True, weapon_type="minigun")
    crossing.combat_system._launch(shot)
    speed = shot.vz
    crossing.entity_manager.update_projectiles(crossing.game_map, p, crossing)
    assert shot.alive and shot.vz == speed
    assert crossing.game_map.terrain.floor(shot.x, shot.y) + shot.z == pytest.approx(
        solids.TOP + 0.3
    )


@pytest.mark.parametrize("weapon", ["flamethrower", "c4", "plasma", "minigun", "hive"])
def test_lower_round_cannot_enter_gallery_foundation(
    crossing: SimpleNamespace, weapon: str
) -> None:
    land = crossing.game_map.terrain
    shot = Projectile(16.39, 19.09, 1.9, 45, 0.33, True, weapon_type=weapon)
    shot.update(crossing.game_map)
    coord = shot.x, shot.y, land.floor(shot.x, shot.y) + shot.z
    assert not solids.obstructed(land, coord, coord)
    assert shot.alive == shot.planted == (weapon == "c4")


def test_stepping_off_the_gallery_over_a_pier(crossing: SimpleNamespace) -> None:
    import math

    p = crossing.player
    p.x, p.y = 17.1, 20.25
    p.angle = -math.pi / 2
    p.move(crossing.game_map, [], speed=0.38)
    for _ in range(45):
        p.check_clearance(crossing.game_map)
        p.update()
        land = crossing.game_map.terrain
        eye = (p.x, p.y, land.eye(p))
        assert not solids.obstructed(land, eye, eye)


def test_ground_runner_cannot_jump_into_a_foundation(crossing: SimpleNamespace) -> None:
    p = crossing.player
    p.upper = False
    p.x, p.y, p.angle = 15.8, 20.9, 0
    p.elevation = 0.6
    p.move(crossing.game_map, [], speed=0.9)
    assert p.x + solids.BODY_RADIUS < 16.19


def test_drone_crossing_the_last_stair_descends_smoothly(
    crossing: SimpleNamespace,
) -> None:
    import math

    land = crossing.game_map.terrain
    x = 20 - land.radius + 0.046
    shot = hive.drone(x, 21.62, math.pi)
    old = (shot.x, shot.y, land.floor(shot.x, shot.y) + shot.z)
    assert old[2] > solids.TOP
    hive.advance(crossing, shot)
    new = (shot.x, shot.y, land.floor(shot.x, shot.y) + shot.z)
    assert new[0] < int(x)
    assert abs(old[2] - new[2]) <= 0.08
    assert not solids.obstructed(land, old, new)


@pytest.mark.parametrize("direction", [-1, 1])
def test_final_stair_is_already_the_raised_deck(
    crossing: SimpleNamespace, direction: int
) -> None:
    import math

    m = crossing.game_map
    land = m.terrain
    x = 20.5 + direction * land.radius
    p = Player(x, 19.91, math.pi / 2)
    p.move(m, [], speed=0.20)
    assert p.upper and p.elevation == 0
    p.move(m, [], False, speed=0.2)
    assert not p.upper and p.elevation == 0
    for offset in (-0.43, 0.43):
        runner = Player(x + offset, 19.86, math.pi / 2)
        runner.move(m, [], speed=0.26)
        pos = runner.x, runner.y, land.eye(runner)
        assert not solids.obstructed(land, pos, pos)


def test_falling_runner_cannot_reenter_the_slab(crossing: SimpleNamespace) -> None:
    m = crossing.game_map
    land = m.terrain
    p = Player(19.79, 18.6, 0)
    p.elevation = 2.52 - land.floor(p.x, p.y)
    p.vertical_speed = -0.09
    p.move(m, [], speed=0.37)
    assert p.x < 20
    p.elevation = 3.31 - land.floor(p.x, p.y)
    p.move(m, [], speed=0.37)
    assert p.upper and p.x > 20
    assert p.elevation == pytest.approx(3.31 - solids.TOP)


def test_slide_down_to_staircase_never_adds_height(crossing: SimpleNamespace) -> None:
    m = crossing.game_map
    land = m.terrain
    p = Player(12.5, 19.82, 1.571)
    p.elevation = 3.28 - land.floor(p.x, p.y)
    p.vertical_speed = -0.04
    p.move(m, [], speed=0.28)
    assert p.upper and p.elevation == pytest.approx(3.28 - solids.TOP)
    assert p.vertical_speed == pytest.approx(-0.04)


def test_no_actor_starts_inside_tower_supports(crossing: SimpleNamespace) -> None:
    m = crossing.game_map
    for dx in (-0.43, 0.43):
        assert not solids.mobile(m, 12.5 + dx, 20.17)
        assert not solids.mobile(m, 12.5 + dx, 21.87)
    assert solids.mobile(m, 12.5, 20.5)


@pytest.mark.parametrize("side", [-1, 1])
def test_tower_post_stays_solid_beyond_the_deck(
    crossing: SimpleNamespace, side: int
) -> None:
    """Both posts extend 5cm beyond a deck edge on the way down."""
    import math

    land = crossing.game_map.terrain
    p = Player(20.5 + side * (land.radius + 0.82), 21.84, math.pi if side > 0 else 0)
    p.elevation = solids.TOP + 0.48 - land.floor(p.x, p.y)
    p.vertical_speed = -0.045
    p.move(crossing.game_map, [], speed=0.28)
    for _ in range(12):
        eye = p.x, p.y, land.eye(p)
        assert not solids.obstructed(land, eye, eye)
        p.check_clearance(crossing.game_map)
        p.update()


def test_tower_canopy_limits_a_jump_off_the_outer_edge(
    crossing: SimpleNamespace,
) -> None:
    land = crossing.game_map.terrain
    p = Player(29.08, 20.95, 0)
    p.elevation = solids.TOP + 0.54 - land.floor(p.x, p.y)
    p.vertical_speed = 0.06
    for _ in range(9):
        p.check_clearance(crossing.game_map)
        p.update()
        assert (
            land.floor(p.x, p.y) + p.elevation + 0.8
            <= solids.TOP + solids.TOWER_HEIGHT + 1e-6
        )


def test_fall_beneath_deck_never_snaps_back_up_to_stair_height(
    crossing: SimpleNamespace,
) -> None:
    """Use the remembered stair only as the rescue destination."""
    p = crossing.player
    land = crossing.game_map.terrain
    p.upper = False
    p.foothold = (12.5, 18.8)
    p.x, p.y = 14.3, 20.55
    p.elevation = 0.02
    p.vertical_speed = -0.08
    crossing.add_message = MagicMock()
    before = land.eye(p)
    assert land.unsafe(p.x, p.y)
    for _ in range(23):
        p.update()
        land.tick(crossing)
        point = p.x, p.y, land.eye(p)
        assert point[2] <= before
        assert not solids.obstructed(land, point, point)
        before = point[2]
    land.tick(crossing)
    assert (p.x, p.y) == p.foothold and not p.falling


def test_upper_player_cannot_revive_through_a_walkway(
    crossing: SimpleNamespace,
) -> None:
    from games.Force_Field.src.squad import Squad, Wing

    team = Squad()
    mate = Wing("Dayna", 20.5, 20.5)
    team.members[mate.name] = mate
    mate.body.alive = False
    crossing.add_message = MagicMock()
    assert not team.revive(crossing)
    crossing.player.upper = False
    assert team.revive(crossing)


def test_cliff_edge_is_not_a_step_for_the_squad_or_a_gunner(
    crossing: SimpleNamespace,
) -> None:
    """At a tower's back edge the next cell down is about two metres lower."""
    from games.Force_Field.src import navigation, squad
    from games.Force_Field.src.scouts import Scout

    arena = crossing.game_map
    x = 20.5 - arena.terrain.radius
    low = (x, 22.005)
    high = (x, 21.995)
    assert arena.terrain.floor(*high) - arena.terrain.floor(*low) > 1
    gunner = Bot(*low, 1, "minigunner")
    gunner.angle = -1.5707963
    gunner._update_default_movement(arena, crossing.player, [])
    assert gunner.y >= 22
    cat = Scout("Pixel", *high, angle=1.5707963)
    cat.step(arena, 0.08)
    assert cat.y < 22
    assert navigation.step(arena, low, high) != (x, 21.5)
    path = squad.route(arena, low, high)
    assert len(path) > 2
    z = [arena.terrain.floor(*q) for q in [low, *reversed(path)]]
    assert all(abs(a - b) < 0.34 for a, b in zip(z, z[1:], strict=False))


def test_teleporting_target_leaves_charge_on_the_safe_side(
    crossing: SimpleNamespace,
) -> None:
    """A guardian may blink to a new cell after it loses sight of the player."""
    arena = crossing.game_map
    charge = Projectile(4.5, 4.5, 0, 100, 0.15, True, weapon_type="c4")
    charge.planted = True
    charge.attached = Bot(7.5, 4.5, 1, "boss")
    arena.grid[4][6] = 1
    charge.update(arena)
    assert charge.attached is None and charge.planted and charge.alive
    assert charge.x == 4.5


def test_low_charge_does_not_slice_through_top_step(crossing: SimpleNamespace) -> None:
    """A host can clear the lip with its eyes while the charge hits it."""
    arena = crossing.game_map
    x = 20.5 + arena.terrain.radius
    charge = Projectile(x, 20.343, 0, 100, 0.15, True, z=0.2632, weapon_type="c4")
    charge.planted = True
    charge.attached = Bot(x, 19.998, 1, "minigunner")
    charge.update(arena)
    assert charge.planted and charge.attached is None and charge.y == 20.343
    charge.z = 0.5
    charge.attached = Bot(x, 19.998, 1, "minigunner")
    charge.update(arena)
    assert charge.attached is not None and charge.y == 19.998
