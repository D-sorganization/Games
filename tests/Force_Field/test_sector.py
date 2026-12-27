from unittest.mock import MagicMock

from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.gameplay_runtime import check_portal_completion
from games.Force_Field.src.player import Player


def arena(level=1):
    g = MagicMock(
        player=Player(2.5, 3.5, 0),
        level=level,
        selected_difficulty="NORMAL",
        portal=None,
    )
    g.entity_manager = EntityManager()
    g.game_map.size = 20
    g.game_map.grid = [[int(x == 15) for x in range(20)] for _ in range(20)]
    g.game_map.width = g.game_map.height = 20
    g.game_map.is_wall.side_effect = lambda x, y: int(x) == 15
    from games.Force_Field.src.sector import Sector

    g.sector = Sector()
    return g


def test_final_enemy_precedes_portal():
    g = arena()
    assert not check_portal_completion(g)
    g.spawn_portal.assert_not_called()
    (boss,) = g.entity_manager.get_active_enemies()
    assert boss.x < 15
    assert not check_portal_completion(g)
    boss.take_damage(100000)
    check_portal_completion(g)
    g.spawn_portal.assert_called_once()
    assert not g.entity_manager.get_active_enemies()


def test_guardian_patterns():
    counts = []
    for level in (1, 2, 3):
        g = arena(level)
        check_portal_completion(g)
        for _ in range(91):
            g.sector.tick(g)
        counts.append(len(g.entity_manager.projectiles))
    assert min(counts) > 0 and len(set(counts)) == 3


def test_rift_round_trip_and_cooldown():
    g = arena()
    p = g.player
    start = p.x, p.y
    assert g.sector.warp(g)
    assert (p.x, p.y) != start and p.x < 15
    assert g.sector.warp(g)
    assert (p.x, p.y) == start
    assert not g.sector.warp(g)
    for _ in range(901):
        g.sector.tick(g)
    assert g.sector.warp(g)


def test_guardian_announces_the_real_destination_before_arrival() -> None:
    g = arena()
    assert g.sector.challenge(g)
    boss = g.sector.guard
    old = (boss.x, boss.y)
    from games.Force_Field.src.projectile import Projectile

    charge = Projectile(*old, 0, 100, 0.15, True, weapon_type="c4")
    charge.attached = boss
    charge.planted = True
    g.entity_manager.add_projectile(charge)
    boss.has_line_of_sight = MagicMock(return_value=False)
    for _ in range(104):
        g.sector.tick(g)
    assert g.sector.landing is None
    g.sector.tick(g)
    dest = g.sector.landing
    assert dest and dest != old
    assert not g.game_map.is_wall(*dest)
    for _ in range(44):
        g.sector.tick(g)
    assert (boss.x, boss.y) == old
    g.sector.tick(g)
    assert (boss.x, boss.y) == dest and g.sector.landing is None
    assert g.sector.arrived_at == g.sector.clock and g.sector.timer == 60
    assert charge.attached is None and (charge.x, charge.y) == old


def test_guardian_cancels_a_blocked_or_unnecessary_arrival() -> None:
    g = arena()
    assert g.sector.challenge(g)
    boss = g.sector.guard
    old = (boss.x, boss.y)
    boss.has_line_of_sight = MagicMock(return_value=False)
    for _ in range(105):
        g.sector.tick(g)
    assert g.sector.landing
    boss.has_line_of_sight.return_value = True
    g.sector.tick(g)
    assert g.sector.landing is None
    boss.has_line_of_sight.return_value = False
    for _ in range(105):
        g.sector.tick(g)
    g.player.x, g.player.y = g.sector.landing
    for _ in range(45):
        g.sector.tick(g)
    assert (boss.x, boss.y) == old and g.sector.landing is None
