import math
from types import SimpleNamespace
from unittest.mock import MagicMock

from games.Force_Field.src.bot import Bot
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.player import Player
from games.Force_Field.src.projectile import Projectile


def test_projectiles_obey_depth_and_elevation():
    from games.Force_Field.src.firelight import project

    p = Player(1, 1, 0)
    cast = SimpleNamespace(half=0.55, horizon=360, zoom=1, z_buffer=[5] * 50)
    assert project(cast, p, 0, 1, 0.5) is None
    assert project(cast, p, 9, 1, 0.5) is None
    assert project(cast, p, 3, 1, 0.3)[1] > 360
    assert project(cast, p, 3, 1, 0.7)[1] < 360
    p.angle = math.tau - 0.001
    assert project(cast, p, 3, 1, 0.5)


def test_fast_rounds_do_not_skip_a_target():
    p = Player(1, 1, 0)
    game = MagicMock()
    game.game_map.is_wall.return_value = False
    enemies = EntityManager()
    b = Bot(2, 1, 1, "zombie")
    enemies.add_bot(b)
    enemies._update_spatial_grid()
    shot = Projectile(1, 1, 0, 10, 2, True, weapon_type="minigun")
    enemies.add_projectile(shot)
    hp = b.health
    enemies.update_projectiles(game.game_map, p, game)
    assert b.health < hp and not shot.alive
