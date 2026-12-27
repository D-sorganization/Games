"""Device tabs and guided raw input capture with fixed escape routes."""

from __future__ import annotations

from typing import Any

import pygame as pg

from games.shared.constants import GameState

from . import devices
from .design import AMBER, FAINT, ICE, INK, MILK, glass, shape, text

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
ROWS = 18
FOV = pg.Rect(78, 577, 363, 59)
TRACK = pg.Rect(128, 618, 263, 4)
MOTION = pg.Rect(458, 577, 363, 59)
PICKUP = pg.Rect(838, 577, 363, 59)
SETUP = pg.Rect(20, 600, 360, 70)
TOOLS = ("Space / X    Quick setup", "R    Reset", "Esc / B    Back")


def tab(i: int) -> pg.Rect:
    return pg.Rect(512 + 228 * i, 18, 213, 44)


def tool(i: int) -> pg.Rect:
    return pg.Rect(78 + i * 380, 648, 363, 54)


def row(i: int) -> pg.Rect:
    return pg.Rect(78 + i // ROWS * 380, 78 + i % ROWS * 26, 363, 25)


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


def _action(name: str) -> str:
    """Translate binding IDs into the labels on the weapon wheel."""
    from .constants import WEAPONS

    if name.startswith("weapon_"):
        slot = name[7:]
        name = (
            ("pistol", "rifle", "shotgun", "laser", "plasma", "rocket")[int(slot) - 1]
            if slot in "123456" and slot
            else slot
        )
    if name in WEAPONS:
        return str(WEAPONS[name]["name"])
    return {
        "swap": "Switch runner",
        "shoot_alt": "Alternate fire",
        "warp": "Escape portal",
    }.get(name, name.replace("_", " ").capitalize())


def _ordered(game: Any) -> list[str]:
    """Use the visible labels for mouse, keyboard and guided setup alike."""
    return sorted(
        game.input_manager.bindings, key=lambda name: _action(name).casefold()
    )


def _settings(game: Any, screen: pg.Surface, mouse: tuple[int, int]) -> None:
    """Keep view and equipment preferences available on every device tab."""
    manager = game.input_manager
    for box, shortcut, title, unsaved in (
        (FOV, "[  ]   /   LB", f"First-person FOV   {manager.fov}°", "fov_unsaved"),
        (
            MOTION,
            "M   /   LS",
            "Reduced motion    " + ("On" if manager.reduced_motion else "Off"),
            "motion_unsaved",
        ),
        (
            PICKUP,
            "P   /   RB",
            "Pickup    " + manager.PICKUPS[manager.pickup_mode],
            "pickup_unsaved",
        ),
    ):
        pg.draw.polygon(
            screen, "#173949" if box.collidepoint(mouse) else "#102537", shape(box, 6)
        )
        text(screen, title, box.x + 14, box.y + 18, 20, ICE, width=220)
        saved = not getattr(game, unsaved, False)
        text(
            screen,
            shortcut if saved else "Session only",
            box.right - 14,
            box.y + 18,
            16,
            FAINT if saved else AMBER,
            align="right",
            bold=True,
        )
    text(
        screen,
        "Steady camera and softer flashes",
        MOTION.left + 14,
        MOTION.y + 43,
        16,
        FAINT,
    )
    text(
        screen,
        "Better compares base damage per hit",
        PICKUP.left + 14,
        PICKUP.y + 43,
        16,
        FAINT,
    )
    text(screen, "45°", FOV.x + 14, TRACK.center[1], 15, FAINT, bold=True)
    text(
        screen,
        "105°",
        FOV.right - 14,
        TRACK.center[1],
        15,
        FAINT,
        bold=True,
        align="right",
    )
    x = TRACK.x + round((manager.fov - 45) * TRACK.width / 60)
    pg.draw.rect(screen, "#456679", TRACK)
    pg.draw.line(screen, ICE, (TRACK.left, TRACK.center[1]), (x, TRACK.center[1]), 4)
    pg.draw.circle(screen, MILK, (x, TRACK.center[1]), 7)


def draw(game: Any, screen: pg.Surface) -> None:
    """Display all bindings, showing long key names inside the selected row."""
    screen.fill(INK)
    index = device(game)
    text(screen, "Controls", 76, 40, 43, bold=True)
    text(screen, "Tab / Y    Device", 476, 41, 18, ICE, align="right")
    mouse = pg.mouse.get_pos()
    for i, title in enumerate(TABS):
        box = tab(i)
        pg.draw.polygon(screen, ICE if i == index else "#164156", shape(box, 6))
        text(
            screen,
            title,
            *box.center,
            23,
            INK if i == index else MILK,
            align="center",
            bold=True,
        )
    for i, name in enumerate(_ordered(game)):
        box = row(i)
        focused = i == getattr(game, "binding_index", 0)
        hot = box.collidepoint(mouse)
        waiting = game.binding_action == name
        ink = AMBER if waiting else ICE
        pg.draw.rect(
            screen,
            "#204a60" if hot or focused else ("#102436" if i % 2 == 0 else "#0c1c2b"),
            box,
            border_radius=3,
        )
        if focused:
            pg.draw.rect(screen, ink, box, 1, 3)
            pg.draw.rect(screen, ink, (box.x, box.y, 3, box.h))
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
        text(
            screen,
            _action(name),
            box.left + 12,
            box.center[1],
            18,
            MILK if code is not None else FAINT,
            width=205,
        )
        text(
            screen,
            "Press now" if waiting else str(caption),
            box.right - 13,
            box.center[1],
            18,
            ink,
            width=122,
            bold=True,
            align="right",
        )
    for i, title in enumerate(TOOLS):
        box = tool(i)
        pg.draw.polygon(
            screen, "#225568" if box.collidepoint(mouse) else "#173045", shape(box, 6)
        )
        text(screen, title, *box.center, 23, MILK, align="center", bold=True)
    hint = "Arrows / D-pad    Move      Enter / A    Rebind      Duplicate keys swap."
    if index == 2:
        hint = "Left stick moves. Right stick aims. D-pad cycles weapons. A rebinds."
        if not getattr(game, "joystick", None):
            hint = "Connect a controller to assign buttons. Sticks move and aim."
    if game.binding_action:
        action = _action(game.binding_action)
        hint = (
            f"{TABS[index]}    Press a control for {action}    Esc / D-pad down to stop"
        )
        glass(screen, pg.Rect(78, 577, 1123, 59), AMBER)
        text(screen, hint, 640, 606, 23, AMBER, align="center")
    else:
        text(screen, hint, 80, 559, 16, FAINT)
        _settings(game, screen, mouse)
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
        game.binding_index = _ordered(game).index(name)


def handle(game: Any) -> None:
    actions = _ordered(game)
    for event in devices.events(game):
        if event.type == pg.QUIT:
            game.running = False
            return
        if game.binding_action:
            capture(game, event)
            continue
        manager = game.input_manager
        if (
            (event.type == pg.KEYDOWN and event.key == ord("m"))
            or (event.type == pg.JOYBUTTONDOWN and event.button == 8)
            or (
                event.type == pg.MOUSEBUTTONDOWN
                and getattr(event, "button", 1) == 1
                and MOTION.collidepoint(event.pos)
            )
        ):
            game.motion_unsaved = not manager.set_motion(not manager.reduced_motion)
            continue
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
