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
