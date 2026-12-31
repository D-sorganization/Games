"""Exercise feedback against tick-indexed combat and squad inputs."""

import math
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from games.Force_Field.src import crew, motion, targeting
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.combat_system import CombatSystem
from games.Force_Field.src.constants import WEAPONS
from games.Force_Field.src.entity_manager import EntityManager
from games.Force_Field.src.map import Map
from games.Force_Field.src.player import Player
from games.Force_Field.src.sector import Sector
from games.Force_Field.src.sound import SoundManager
from games.Force_Field.src.squad import Wing


def arena():
    m = Map.__new__(Map)
    m.size = 22
    m.grid = [[int(x in (0, 21) or y in (0, 21)) for x in range(22)] for y in range(22)]
    g = SimpleNamespace(
        game_map=m,
        player=Player(6.5, 6.5, 0),
        entity_manager=EntityManager(),
        sector=Sector(),
        hero="Dieter",
        aim_assist=True,
        kills=0,
        voice_ticks=0,
        announced=0,
        sound_manager=Mock(),
        add_message=Mock(),
    )
    g.bots = g.entity_manager.bots
    return g


@pytest.mark.parametrize("weapon", WEAPONS)
def test_alt_cooldown(weapon):
    p = arena().player
    p.current_weapon = weapon
    assert p.fire_secondary()
    assert 0 < p.secondary_cooldown <= 45
    for _ in range(p.secondary_cooldown):
        assert not p.fire_secondary()
        p.update()
    assert p.fire_secondary()


def test_failed_detonation_has_no_recoil():
    g = arena()
    g.player.current_weapon = "boozer"
    g.player.fire_secondary()
    CombatSystem(g).fire_weapon(True)
    assert g.player.pitch == 0 and motion.kick(g.player) == 0
    assert g.player.fire_secondary()


def test_wall_blocks_lock_off_axis_damage_and_gust():
    g = arena()
    b = Bot(10, 6.5, 1, "beast")
    g.bots.append(b)
    assert targeting.acquire(g) is b
    g.game_map.grid[6][8] = 1
    assert targeting.acquire(g) is None
    assert CombatSystem(g)._find_closest_bot(0, 20)[0] is None
    b.gust_angle = 3.14159
    b.gust = 1.25
    for _ in range(30):
        b.update(g.game_map, g.player, [])
        assert b.x >= 9


def replay():
    g = arena()
    scouts = g.sector.scouts
    wing = Wing("William", 10, 6.5)
    g.game_map.grid[6][8] = 1
    result = []
    for i in range(200):
        if i == 80:
            g.player.x = 16
        scouts.tick(g)
        before = wing.x, wing.y
        wing.advance(g.game_map, (g.player.x, 6.5))
        assert math.dist(before, (wing.x, wing.y)) <= 0.180001
        assert not g.game_map.is_wall(wing.x, wing.y)
        assert [c.name for c in scouts.cats] == ["Pixel", "Jarvis", "Friday"]
        assert all(not g.game_map.is_wall(c.x, c.y) for c in scouts.cats)
        if i == 35:
            assert math.dist((wing.x, wing.y), (6.5, 6.5)) < 0.18
        if i == 80:
            assert wing.x < 7 and all(abs(c.x - 16) < 0.2 for c in scouts.cats)
        if i == 199:
            assert math.dist((wing.x, wing.y), (16, 6.5)) < 0.18
        result.append((wing.x, wing.y, [(c.x, c.y) for c in scouts.cats]))
    return result


def test_companion_replay_and_volley_coalescing():
    assert replay() == replay()
    g = arena()
    g.hero = "William"
    g.kills = 9
    for _ in range(250):
        crew.celebrate(g)
    assert g.sound_manager.play_sound.call_count == 1


def test_telegraph_preempts_voice():
    s = SoundManager.__new__(SoundManager)
    s.sound_enabled = True
    s.sounds = {"enemy_shoot": Mock(), "bay_bee": Mock()}
    with patch("games.Force_Field.src.sound.pg.mixer") as mixer:
        attack, voice = Mock(), Mock()
        mixer.Channel.side_effect = [attack, voice].__getitem__
        attack.get_busy.return_value = voice.get_busy.return_value = False
        s.play_sound("bay_bee")
        s.play_sound("enemy_shoot")
        attack.get_busy.return_value = True
        s.play_sound("bay_bee")
        voice.play.assert_called_once()
        voice.stop.assert_called_once()
        attack.play.assert_called_once()


def test_charge_then_recovery_and_impact_hold():
    g = arena()
    b = Bot(11, 6.5, 1, "beast")
    g.bots.append(b)
    b.attack_timer = b.cue_length + 1
    for _ in range(b.cue_length + 1):
        g.entity_manager.update_bots(g.game_map, g.player, g)
        assert b.winding_up(b.attack_timer) or b.attack_timer == 0
        assert not g.entity_manager.projectiles
    g.sound_manager.play_sound.assert_called_once_with("windup")
    g.entity_manager.update_bots(g.game_map, g.player, g)
    assert b.attack_timer == 120 and not b.winding_up(b.attack_timer)
    p = g.player
    p.impact_ticks = 9
    for _ in range(3):
        assert motion.kick(p) == motion.IMPULSE[p.current_weapon]
        p.update()
    assert motion.kick(p) == 0


def test_alt_blocker_matches_arming_cost():
    g = arena()
    combat = CombatSystem(g)
    for name, reason in [
        ("boozer", "Release a cloud first"),
        ("c4", "Plant a charge first"),
    ]:
        g.player.current_weapon = name
        assert combat.secondary_blocker() == reason
    g.player.current_weapon = "rifle"
    g.player.shield_timer = 35
    assert combat.secondary_blocker() == "Field recharging"
    g.player.shield_timer = 36
    assert not combat.secondary_blocker()
    assert not g.player.shield_active
