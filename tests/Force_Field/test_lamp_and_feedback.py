"""Rapid-fire feedback is bounded and consistent in each renderer."""

from types import SimpleNamespace

from games.Force_Field.src import constants as cfg
from games.Force_Field.src.player import Player
from games.Force_Field.src.wildfire import Blast


def test_light_sources_track_ammo_and_flash_without_latching() -> None:
    from games.Force_Field.src.illumination import sources
    from games.Force_Field.src.world import lights

    p = Player(4.5, 4.5, 0)
    p.switch_weapon("freezer")
    p.last_fired = p.current_weapon
    p.shoot_timer = cfg.WEAPONS[p.current_weapon]["cooldown"]
    g = SimpleNamespace(
        player=p,
        input_manager=SimpleNamespace(reduced_motion=False),
        particle_system=SimpleNamespace(blasts=[Blast(5, 5, "rocket")]),
        projectiles=[
            SimpleNamespace(x=6 + i * 3, y=4, z=0.5, color=(110, 225, 125), alive=True)
            for i in range(5)
        ],
    )
    land = SimpleNamespace(floor=lambda x, y: 1.0, eye=lambda p: 1.5)
    active = sources(g, land, 1.5)
    coords, tints = lights(g, land)
    assert len(active) == 4
    for i, lamp in enumerate(active):
        assert max(abs(coords[i] - lamp[:4])) < 1e-5
        assert max(abs(tints[i, :3] * 255 - lamp[-1])) < 0.01
    assert tints[0, 2] > tints[0, 0] and tints[1, 0] > tints[1, 2]
    assert coords[0, 3] > 0 and coords[1, 3] > 0
    g.input_manager.reduced_motion = True
    assert sources(g, land, 1.5)[1][3] < active[1][3]
    p.shoot_timer = 0
    assert not sources(g, land, 1.5)[0][3]


def test_readouts_batch_damage_and_bound_notices() -> None:
    from games.Force_Field.src.readouts import collect

    stack = [dict(text="10", timer=48), dict(text="25!", timer=51)]
    stack.extend(dict(text="Rifle", timer=i) for i in range(1, 60))
    stack.extend(dict(text="+" + str(i) + " HP", timer=36) for i in range(6))
    stack.append(dict(text="Combo", size="large", timer=20))
    before = [d.copy() for d in stack]
    view = collect(stack)
    assert stack == before and view.total == 35 and view.critical
    assert view.combo == "Combo"
    assert len(view.notices) == 3 and view.notices[0]["text"] == "+5 HP"
    assert len(collect(stack[:61]).notices) == 1
    assert not collect([]).total


def test_coincident_blasts_retain_the_wall_texture() -> None:
    from games.Force_Field.src.illumination import sources

    g = SimpleNamespace(
        player=Player(1.5, 1.5, 0),
        particle_system=SimpleNamespace(blasts=[Blast(1.5, 1.5, "c4")] * 3),
        projectiles=[],
    )
    power = sum(item[3] for item in sources(g, None, 0.5))
    assert 1.1 < power <= 1.9
