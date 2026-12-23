"""Device tabs and guided raw input capture with fixed escape routes."""

from __future__ import annotations

from typing import Any

import pygame as pg

from games.shared.constants import GameState

from . import devices
from .breach_ui import AMBER, DARK, ICE, WHITE, label

TABS = ("Keyboard", "Keypad", "Controller")
GUIDE = (
    "shoot",
    "shoot_alt",
    "jump",
    "crouch",
    "dash",
    "shield",
    "reload",
    "next_weapon",
    "swap",
    "warp",
    "pause",
)
MOVE = ("move_forward", "move_backward", "strafe_left", "strafe_right")
ROWS = 16
FOV = pg.Rect(78, 591, 645, 46)
TRACK = FOV.inflate(-392, -41)
PICKUP = pg.Rect(757, 591, 444, 46)
SETUP = pg.Rect(160, 600, 210, 70)
TOOLS = ("Space / X    Quick setup", "R    Reset", "Esc / B    Back")


def tab(i: int) -> pg.Rect:
    return pg.Rect(512 + 228 * i, 18, 213, 44)


def tool(i: int) -> pg.Rect:
    return pg.Rect(78 + i * 380, 648, 363, 54)


def row(i: int) -> pg.Rect:
    return pg.Rect(78 + i // ROWS * 380, 78 + i % ROWS * 31, 363, 29)


def launch(game: Any) -> None:
    game.controls_return = game.state
    game.state = GameState.KEY_CONFIG
    game.binding_action = None
    game.binding_index = 0
    game.device_tab = 0


def device(game: Any) -> int:
    n = getattr(game, "device_tab", 0)
    return n if isinstance(n, int) else 0


def profile(game: Any) -> Any:
    return getattr(
        game.input_manager,
        ("keyboard", "keypad", "pad")[device(game)],
        game.input_manager,
    )


def draw(game: Any, screen: pg.Surface) -> None:
    screen.fill(DARK)
    index = device(game)
    label(screen, "Controls", (76, 21), (47, WHITE))
    label(screen, "Tab / Y    Device", (314, 33), (24, ICE))
    mouse = pg.mouse.get_pos()
    for i, title in enumerate(TABS):
        box = tab(i)
        pg.draw.rect(screen, ICE if i == index else "#164156", box, border_radius=6)
        label(
            screen, title, (box.x + 38, box.y + 11), (28, DARK if i == index else WHITE)
        )
    for i, name in enumerate(sorted(game.input_manager.bindings)):
        box = row(i)
        focused = i == getattr(game, "binding_index", 0)
        hot = box.collidepoint(mouse)
        pg.draw.rect(
            screen, "#204a60" if hot or focused else "#102436", box, border_radius=4
        )
        if focused:
            pg.draw.rect(screen, ICE, box, 2, border_radius=4)
        code = profile(game).bindings.get(name)
        caption = "–"
        if index == 0:
            caption = game.input_manager.get_key_name(name)
        elif code is not None:
            if index == 1:
                caption = pg.key.name(code).upper()
            else:
                caption = (
                    devices.BUTTONS[code]
                    if code < len(devices.BUTTONS)
                    else f"Button {code}"
                )
        label(
            screen, name.replace("_", " ").title(), (box.x + 12, box.y + 9), (22, WHITE)
        )
        waiting = game.binding_action == name
        label(
            screen,
            "Press now" if waiting else str(caption),
            (box.x + 218, box.y + 9),
            (22, AMBER if waiting else ICE),
        )
    for i, title in enumerate(TOOLS):
        box = tool(i)
        pg.draw.rect(
            screen,
            "#225568" if box.collidepoint(mouse) else "#183750",
            box,
            border_radius=6,
        )
        label(screen, title, (box.x + 32, box.y + 16), (27, WHITE))
    hint = "Arrows / D-pad    Move      Enter / A    Rebind      Duplicate keys swap."
    if index == 2:
        hint = "Left stick moves. Right stick aims. D-pad cycles weapons. A rebinds."
        if not getattr(game, "joystick", None):
            hint = "Connect a controller to assign buttons. Sticks move and aim."
    if game.binding_action:
        action = game.binding_action.replace("_", " ").upper()
        hint = f"{TABS[index]}    Press {action}    Esc / D-pad down to stop"
        label(screen, hint, (82, 606), (22, AMBER))
    else:
        fov = game.input_manager.fov
        pg.draw.rect(screen, "#183750", FOV, border_radius=6)
        label(screen, f"First-person FOV   {fov}°", (91, 599), (22, WHITE))
        label(
            screen,
            "Session only" if getattr(game, "fov_unsaved", False) else "[  ]   /   LB",
            (91, 619),
            (17, AMBER),
        )
        line = TRACK
        pg.draw.rect(screen, "#456679", line)
        x = line.x + round((fov - 45) * line.width / 60)
        pg.draw.line(screen, ICE, (line.x, line.center[1]), (x, line.center[1]), 4)
        pg.draw.circle(screen, WHITE, (x, line.center[1]), 8)
        label(screen, "Wide   105°", (557, 606), (22, ICE))
        label(screen, hint, (86, 577), (16, AMBER))
    if not game.binding_action:
        manager = game.input_manager
        mode = manager.PICKUPS[manager.pickup_mode]
        pg.draw.rect(
            screen,
            "#204a60" if PICKUP.collidepoint(mouse) else "#183750",
            PICKUP,
            border_radius=6,
        )
        label(screen, f"P / RB    On pickup     <  {mode}  >", (772, 596), (23, ICE))
        note = "Better means higher base damage per hit"
        if getattr(game, "pickup_unsaved", False):
            note = "Session only. Could not save this setting."
        label(screen, note, (772, 619), (18, WHITE))
    pg.display.flip()


def capture(game: Any, event: pg.event.Event) -> None:
    index = device(game)
    if event.type == getattr(pg, "JOYHATMOTION", None) and event.value == (0, -1):
        game.binding_action = None
        return
    if (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE) or (
        event.type == pg.MOUSEBUTTONDOWN
        and (event.button == 3 or tool(2).collidepoint(event.pos))
    ):
        game.binding_action = None
        return
    if index == 2 and event.type == pg.JOYBUTTONDOWN:
        profile(game).bind(game.binding_action, event.button)
    elif index != 2 and event.type == pg.KEYDOWN and event.key > 0:
        if index == 1:
            if event.key not in devices.KEYPAD:
                return
            profile(game).bind(game.binding_action, event.key)
        elif event.key not in devices.KEYPAD:
            game.input_manager.bind_key(game.binding_action, event.key)
        else:
            return
    else:
        return
    choose(game, game.steps.pop(0) if game.steps else None)


def choose(game: Any, name: str | None) -> None:
    game.binding_action = name
    if name:
        game.binding_index = sorted(game.input_manager.bindings).index(name)


def handle(game: Any) -> None:
    actions = sorted(game.input_manager.bindings)
    for event in devices.events(game):
        if event.type == pg.QUIT:
            game.running = False
            return
        if game.binding_action:
            capture(game, event)
            continue
        manager = game.input_manager
        if event.type == pg.KEYDOWN and event.key in (ord("["), ord("]")):
            step = 5 if event.key == ord("]") else -5
            angle = max(45, min(105, manager.fov + step))
        elif event.type == pg.JOYBUTTONDOWN and event.button == 4:
            angle = manager.fov + 5 if manager.fov < 105 else 45
        elif (
            (event.type == pg.MOUSEBUTTONDOWN and getattr(event, "button", 1) == 1)
            or (event.type == pg.MOUSEMOTION and getattr(event, "buttons", (0,))[0])
        ) and FOV.collidepoint(event.pos):
            fraction = (event.pos[0] - TRACK.center[0]) / TRACK.width
            angle = max(45, min(105, 75 + 5 * round(fraction * 12)))
        else:
            angle = None
        if angle is not None:
            if manager.fov != angle:
                game.fov_unsaved = not manager.set_fov(angle)
            continue
        if (
            (event.type == pg.KEYDOWN and event.key == ord("p"))
            or (event.type == pg.JOYBUTTONDOWN and event.button == 5)
            or (
                event.type == pg.MOUSEBUTTONDOWN
                and getattr(event, "button", 1) == 1
                and PICKUP.collidepoint(event.pos)
            )
        ):
            manager = game.input_manager
            modes = list(manager.PICKUPS)
            mode = modes[(modes.index(manager.pickup_mode) + 1) % len(modes)]
            game.pickup_unsaved = not manager.set_pickup(mode)
            continue
        game.steps = []
        key = None
        if event.type == pg.MOUSEBUTTONDOWN:
            for i, name in enumerate(actions):
                if row(i).collidepoint(event.pos):
                    choose(game, name)
                    return
            for i in range(3):
                if tab(i).collidepoint(event.pos):
                    game.device_tab = i
                if tool(i).collidepoint(event.pos):
                    key = (pg.K_SPACE, pg.K_r, pg.K_ESCAPE)[i]
        elif event.type == pg.KEYDOWN:
            key = devices.MENU_KEYS.get(event.key, event.key)
        elif event.type == pg.JOYBUTTONDOWN:
            key = {0: pg.K_RETURN, 1: pg.K_ESCAPE, 2: pg.K_SPACE, 3: pg.K_TAB}.get(
                event.button
            )
        elif event.type == pg.JOYHATMOTION:
            key = dict(
                zip(
                    devices.HAT,
                    (pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT),
                    strict=True,
                )
            ).get(event.value)
        steps = {pg.K_DOWN: 1, pg.K_UP: -1, pg.K_LEFT: -ROWS, pg.K_RIGHT: ROWS}
        if key in steps:
            game.binding_index = (game.binding_index + steps[key]) % len(actions)
        elif key == pg.K_TAB:
            game.device_tab = (device(game) + 1) % 3
        elif key == pg.K_RETURN:
            choose(game, actions[game.binding_index])
        elif key == pg.K_SPACE:
            game.steps = list(GUIDE if device(game) == 2 else MOVE + GUIDE)
            choose(game, game.steps.pop(0))
        elif key == pg.K_r:
            if device(game) == 0:
                manager = game.input_manager
                manager.bindings = manager.DEFAULT_BINDINGS.copy()
                manager.save_config()
            else:
                profile(game).reset()
        elif key == pg.K_ESCAPE:
            game.state = (
                GameState.PLAYING
                if game.paused
                else getattr(game, "controls_return", GameState.MENU)
            )
            return
