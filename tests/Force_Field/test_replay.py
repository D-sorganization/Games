"""Run the real renderer outside the test suite's pygame stub."""

import hashlib
import json
import os
import random
import subprocess
import sys
from pathlib import Path

GOLD = Path(__file__).with_name("replay.sha256")


def test_fixed_replay():
    root = Path(__file__).resolve().parents[2]
    env = dict(
        os.environ,
        PYTHONPATH=str(root / "src"),
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
    )
    subprocess.run([sys.executable, __file__], check=True, env=env, timeout=120)


def replay(fps, enhanced):
    from games.Force_Field.src.bot import Bot
    from games.Force_Field.src.game_loop import Cadence
    from games.shared.constants import GameState

    random.seed(712)
    game.start_game()
    game.enhanced = enhanced
    game.third_person = True
    game.state = GameState.PLAYING
    game.entity_manager.reset()
    p = game.player
    p.x, p.y, p.angle = 4.5, 6.5, 0.0
    arena = game.game_map
    arena.grid = [
        [
            int(x in (0, 12, arena.size - 1) or y in (0, arena.size - 1))
            for x in range(arena.size)
        ]
        for y in range(arena.size)
    ]
    game.raycaster.set_render_scale(4)
    foe = Bot(14.5, 6.5, 1, "beast")
    foe.gel = 500
    hp = foe.health
    game.entity_manager.add_bot(foe)
    held = set()
    game.input_manager.is_action_pressed = held.__contains__
    game.joystick = None
    clock = Cadence()
    frame = now = 0
    ticks = []
    random.seed(52)
    while len(ticks) < 80:
        frame += 1
        elapsed = frame * 1000 // fps
        for _ in range(clock.advance(elapsed - now)):
            i = len(ticks)
            if i == 80:
                break
            if i == 0:
                held.add("move_forward")
                p.dash()
            if i == 10:
                held.clear()
                assert abs(p.x - 9.25) < 0.0001
                assert p.arm_field()
            if i == 12:
                arena.ceilings[9, 6] = 1.0
                assert p.jump(arena)
            if i == 30:
                held.add("crouch")
            if i == 37:
                held.clear()
                arena.ceilings[9, 6] = 0.55
                assert not p.jump(arena)
            if i == 48:
                arena.ceilings.clear()
            if i == 50:
                game.screen_shake = 4
                game.combat_system.fire_weapon()
            if i == 60:
                assert p.jump(arena)
            game.update_game()
            assert p.dash_timer == max(0, 9 - i)
            assert p.dash_cooldown == max(0, 59 - i)
            assert p.shield_active == (10 <= i < 46)
            assert foe.health == hp
            if 12 <= i < 30:
                assert p.elevation <= 0.200001
            if 37 <= i <= 48:
                assert p.crouched == (i < 48)
            state = [
                p.x,
                p.y,
                p.angle,
                p.pitch,
                p.health,
                p.stamina,
                p.dash_timer,
                p.dash_cooldown,
                p.elevation,
                p.vertical_speed,
                p.crouched,
                p.duck_depth,
                p.shield_active,
                p.shield_timer,
                p.field_lock,
                foe.x,
                foe.y,
                foe.health,
                game.sector.cooldown,
                game.kills,
                game.lives,
                game.lock_target is foe,
            ]
            ticks.append(hashlib.sha256(json.dumps(state).encode()).hexdigest())
        now = elapsed
        seed = random.getstate()
        game.renderer.render_game(game)
        assert seed == random.getstate(), "render consumed simulation randomness"
    assert game.sector.warp(game)
    for tick in range(1, 361):
        game.sector.tick(game)
        assert (game.sector.anchor is not None) == (tick < 360)
    return ticks


if __name__ == "__main__":
    import pygame as pg

    pg.init()
    from games.Force_Field.src.game import Game
    from games.shared.sound_manager_base import NullSoundManager

    game = Game(NullSoundManager())
    expected = None if "--record" in sys.argv else GOLD.read_text().splitlines()
    for mode in (True, False):
        for rate in (30, 60, 144):
            actual = replay(rate, mode)
            if expected is None:
                expected = actual
            assert actual == expected, (rate, mode)
    if "--record" in sys.argv:
        GOLD.write_text("\n".join(expected) + "\n")
