"""Protect the full player footprint and the camera boom at solid boundaries."""

import math
from types import SimpleNamespace

import pytest

from games.Force_Field.src import camera, foundry
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player
from games.Force_Field.src.terrain import Terrain


@pytest.fixture
def arena() -> Map:
    """Keep the perimeter, clearing the interior for precise corner tests."""
    level = Map(40)
    for row in level.grid[1:-1]:
        row[1:-1] = [0] * 38
    return level


def test_diagonal_dash_slides_without_cutting_the_inside_corner(arena: Map) -> None:
    arena.grid[6][6] = 1
    player = Player(5.7, 5.7, math.pi / 4)
    player.dash()
    player.move(arena, [], speed=0.15)
    assert not arena.is_wall(player.x + 0.16, player.y + 0.16)
    assert max(player.x, player.y) > 5.9
    player.angle = math.pi / 2
    player.move(arena, [], speed=2)
    assert player.y < 5.85


def test_boom_stays_in_front_of_a_ridge(arena: Map) -> None:
    land = arena.terrain = Terrain(arena, 3)
    land.z[:, 4] = 1.6
    game = SimpleNamespace(
        player=Player(5.5, 4.5, 0), third_person=True, game_map=arena
    )
    assert camera.perspective(game).player.x >= 5.14


def test_camera_cannot_pass_through_a_tower(arena: Map) -> None:
    arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    player = Player(13.7, 20.2, 0)
    player.upper = True
    game = SimpleNamespace(player=player, third_person=True, game_map=arena)
    assert camera.perspective(game).player.x >= 13.04


def test_grotto_roof_blocks_vertical_rays_and_jumps(arena: Map) -> None:
    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    for y in (18.2, 19.3, 20.1, 21.2, 22.9):
        assert foundry.over(land, 20.5, y)
        assert not foundry.clear(land, 20.5, y, 20.5, y, 1.6, 3.4)
        assert arena.headroom(20.5, y) <= foundry.SOFFIT - land.floor(20.5, y)
    assert foundry.clear(land, 20.5, 17, 20.5, 17, 1.6, 3.4)


def test_tower_posts_are_solid_but_leave_a_lane(arena: Map) -> None:
    arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    for y in (20.15, 20.85):
        player = Player(13.7, y, math.pi)
        player.upper = True
        player.move(arena, [], speed=1.6)
        if y < 20.2:
            assert player.x >= 13.1
        else:
            assert player.x < 12.3


def test_tower_caps_jump(arena: Map) -> None:
    arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    player = Player(12.5, 20.5, 0)
    player.upper = True
    assert player.jump(arena)
    for _ in range(20):
        player.update()
        assert player.elevation + 0.8 <= 1.39 + 1e-6


def test_bots_never_clip_a_diagonal_corner(arena: Map) -> None:
    from games.Force_Field.src.bot import Bot

    arena.grid[6][6] = 1
    target = Player(8, 8, 0)
    monster = Bot(5.82, 5.82, 1, "beast")
    monster.angle = math.pi / 4
    for _ in range(100):
        monster._update_default_movement(arena, target, [])
        assert not arena.is_wall(monster.x + 0.16, monster.y + 0.16)


def test_gust_stops_before_burying_a_target(arena: Map) -> None:
    from games.Force_Field.src.bot import Bot

    arena.grid[5][6] = 1
    monster = Bot(5.5, 5.5, 1, "zombie")
    monster.gust = 0.48
    monster.update(arena, Player(1, 1, 0), [])
    assert monster.x < 5.84


def test_beast_cannot_shove_another_actor_into_a_fissure(arena: Map) -> None:
    from games.Force_Field.src.bot import Bot

    land = arena.terrain = Terrain(arena, 3)
    beast = Bot(20.7, 20.5, 1, "beast")
    target = Bot(20.99, 20.5, 1, "zombie")
    beast._update_default_movement(arena, Player(30, 20.5, 0), [target])
    assert not land.unsafe(target.x, target.y)


@pytest.mark.parametrize("kind", ["ninja", "ball"])
def test_direct_contact_requires_the_same_floor(arena: Map, kind: str) -> None:
    from games.Force_Field.src.bot import Bot

    arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    target = Player(20.5, 20.5, 0)
    target.invincible = False
    target.upper = True
    monster = Bot(20.5, 20.5, 1, kind)
    monster.update(arena, target, [])
    assert target.health == 100


def test_corner_stops_melee_and_blast_damage(arena: Map) -> None:
    from unittest.mock import MagicMock

    from games.Force_Field.src.bot import Bot
    from games.Force_Field.src.combat_actions import execute_melee_attack
    from games.Force_Field.src.combat_system import CombatSystem
    from games.Force_Field.src.projectile import Projectile

    arena.grid[6][6] = 1
    game = MagicMock(player=Player(5.8, 6.25, 0), game_map=arena)
    foe = Bot(7.25, 6.25, 1, "zombie")
    game.bots = [foe]
    old = foe.health
    execute_melee_attack(game)
    assert foe.health == old
    CombatSystem(game).explode_rocket(Projectile(5.96, 6.25, 0, 125, 0.2))
    assert foe.health == old


def test_diagonal_projectiles_respect_adjacent_walls(arena: Map) -> None:
    from games.Force_Field.src.projectile import Projectile

    arena.grid[6][5] = arena.grid[5][6] = 1
    shot = Projectile(5.9, 5.9, math.pi / 4, 10, 0.35)
    shot.update(arena)
    assert not shot.alive


def test_swept_segment_rejects_only_the_crossed_side(arena: Map) -> None:
    from games.Force_Field.src.projectile import Projectile

    arena.grid[6][5] = 1
    shot = Projectile(5.95, 5.8, math.pi / 4, 10, 0.35)
    shot.update(arena)
    assert shot.alive and shot.x > 6 and shot.y > 6
    fast = Projectile(4.5, 6.5, 0, 10, 3)
    fast.update(arena)
    assert not fast.alive


def test_sight_lines_stop_at_a_sealed_diagonal(arena: Map) -> None:
    from games.Force_Field.src.terrain import has_line_of_sight

    arena.grid[5][6] = arena.grid[6][5] = 1
    assert not has_line_of_sight(5.5, 5.5, 6.5, 6.5, arena)


def test_crouching_eye_stays_above_the_landing(arena: Map) -> None:
    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    player = Player(12.5, 16.001, 0)
    player.duck_depth = 0.36
    assert land.eye(player) >= land.floor(player.x, player.y) + 0.06


@pytest.mark.parametrize("name", ["snot", "slimer", "diaper"])
def test_lob_hits_corner_and_records_cover(arena: Map, name: str) -> None:
    from games.Force_Field.src.projectile import Projectile

    arena.grid[6][5] = arena.grid[5][6] = 1
    shot = Projectile(5.9, 5.9, math.pi / 4, 10, 0.35, weapon_type=name)
    shot.lob(Player(5.9, 5.9, 0))
    shot.update(arena)
    assert not shot.alive
    assert shot.collision in {(6, 5), (5, 6)}


def test_attack_on_top_of_walkway(arena: Map) -> None:
    from unittest.mock import MagicMock

    from games.Force_Field.src.entity_manager import EntityManager
    from games.Force_Field.src.projectile import Projectile

    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    runner = Player(20.5, 20.5, 0)
    runner.invincible = False
    runner.upper = True
    shot = Projectile(
        20.25, 20.5, 0, 41, 0.2, z=foundry.TOP + 0.5 - land.floor(20.25, 20.5)
    )
    game = MagicMock(game_map=arena, player=runner)
    EntityManager()._handle_enemy_projectile(shot, runner, game)
    assert not shot.alive and runner.health < 100


def test_rng_independent_flash(arena: Map) -> None:
    import random

    import pygame as pg

    from games.Force_Field.src import constants as cfg
    from games.Force_Field.src.bot import Bot
    from games.shared.bot_renderer import BotRenderer

    sprite = pg.Surface((200, 200), pg.SRCALPHA)
    for name in ("minigunner", "raider"):
        bot = Bot(20.5, 20.5, 1, name)
        bot.shoot_animation = 1
        state = random.getstate()
        BotRenderer.render_sprite(sprite, bot, 0, 0, 180, cfg)
        assert state == random.getstate()


def test_lob_can_fly_over_but_never_sink_into_a_block(arena: Map) -> None:
    from games.Force_Field.src.projectile import Projectile

    arena.grid[6][6] = 1
    shot = Projectile(
        5.95, 6.5, 0, 30, 0.2, weapon_type="snot", z=1.11, vz=-0.07, gravity=0.005
    )
    shot.update(arena)
    assert shot.alive and shot.x > 6
    shot.update(arena)
    assert not shot.alive and shot.collision == (6, 6)


def test_rift_lands_without_inheriting_jump(arena: Map) -> None:
    from unittest.mock import MagicMock

    from games.Force_Field.src.sector import Sector

    arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    p = Player(12.4, 20.6, 0)
    p.elevation, p.vertical_speed = 0.55, 0.16
    game = MagicMock(player=p, game_map=arena)
    game.sector = Sector()
    game.sector.anchor = (12.5, 20.5)
    game.sector.high_anchor = True
    assert game.sector.warp(game)
    assert p.upper and p.elevation == p.vertical_speed == 0
    assert p.headroom < 1.4


def test_marker_on_gallery_uses_deck_elevation() -> None:
    from games.Force_Field.src.visibility import place

    cast = SimpleNamespace(
        half=math.pi / 6,
        above=lambda x, y: foundry.TOP + 0.5,
        eye=foundry.TOP + 0.5,
        horizon=360,
    )
    game = SimpleNamespace(player=Player(10, 10, 0), raycaster=cast)
    mark = place(game, 12, 10, upper=True)
    assert mark and mark.feet == 540


def test_slide_off_rail_after_landing_on_it(arena: Map) -> None:
    """Jumping on the gallery rail must leave both feet outside its ironwork."""
    from games.Force_Field.src.solids import tower_collision

    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    player = Player(17.973, 20.197, math.pi / 2)
    player.upper = True
    player.elevation = 0.4
    player.vertical_speed = -0.06
    for _ in range(12):
        player.check_clearance(arena)
        player.update()
        assert not tower_collision(land, player)
    assert player.elevation == pytest.approx(0.37)
    assert player.jump(arena)
    player.move(arena, [], speed=0.35)
    for _ in range(50):
        player.check_clearance(arena)
        player.update()
        assert not tower_collision(land, player)
    assert player.elevation == 0 and player.y > 20.4


def test_jump_under_canopy_respects_surface_contact(arena: Map) -> None:
    from games.Force_Field.src.solids import tower_collision

    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    player = Player(12.5, 21.0, 0)
    player.upper = True
    assert player.jump(arena)
    for _ in range(40):
        player.check_clearance(arena)
        player.update()
        assert not tower_collision(land, player)


def test_rift_can_return_to_rail(arena: Map) -> None:
    from unittest.mock import MagicMock

    from games.Force_Field.src.sector import Sector
    from games.Force_Field.src.solids import tower_collision

    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    player = Player(17.97, 20.2, 0)
    player.upper = True
    player.elevation = 0.53
    game = MagicMock(player=player, game_map=arena)
    game.sector = Sector()
    assert game.sector.warp(game)
    assert not player.upper and player.elevation == 0
    assert game.sector.warp(game)
    assert player.upper and not tower_collision(land, player)
    assert player.elevation == pytest.approx(0.37)


def test_scouts_rejoin_on_dry_ground_after_a_high_warp(arena: Map) -> None:
    from games.Force_Field.src.entity_manager import EntityManager
    from games.Force_Field.src.sector import Sector

    land = arena.terrain = Terrain(arena, 3)
    foundry.build(arena)
    p = Player(5.5, 12.4, 0)
    game = SimpleNamespace(
        player=p,
        hero="Dieter",
        game_map=arena,
        entity_manager=EntityManager(),
        sector=Sector(),
    )
    scouts = game.sector.scouts
    scouts.tick(game)
    p.x, p.y, p.upper = 17.34, 21.09, True
    assert land.unsafe(p.x, p.y)
    for _ in range(64):
        scouts.tick(game)
        for cat in scouts.cats:
            assert not land.unsafe(cat.x, cat.y)
            assert not arena.is_wall(cat.x, cat.y)
            assert math.dist((p.x, p.y), (cat.x, cat.y)) < 10
