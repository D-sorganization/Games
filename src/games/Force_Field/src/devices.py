"""Normalize SDL controllers, generic joysticks and numeric keypad controls."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pygame as pg

if TYPE_CHECKING:
    from .game import Game
    from .gameplay_runtime import JoystickLike

BUTTONS = ("A", "B", "X", "Y", "LB", "RB", "Back", "Start", "LS", "RS", "LT", "RT")
PAD = dict(
    enumerate(
        (
            "jump dash reload shield shoot_alt shoot "
            "warp pause crouch swap zoom next_weapon"
        ).split()
    )
)
KEYS = "DIVIDE MULTIPLY MINUS PLUS ENTER 1 2 3 4 5 6 7 8 9 0 PERIOD".split()
KP = {
    name: getattr(pg, "K_KP" + ("" if name.isdigit() else "_") + name, 1073741908 + i)
    for i, name in enumerate(KEYS)
}
KEYPAD = dict(
    zip(
        KP.values(),
        (
            "pause",
            "swap",
            "reload",
            "shoot_alt",
            "shoot",
            "crouch",
            "move_backward",
            "dash",
            "strafe_left",
            "shield",
            "strafe_right",
            "turn_left",
            "move_forward",
            "turn_right",
            "jump",
            "next_weapon",
        ),
        strict=True,
    )
)
MENU_KEYS = {
    KP[a]: getattr(pg, "K_" + b)
    for a, b in (
        ("8", "UP"),
        ("2", "DOWN"),
        ("4", "LEFT"),
        ("6", "RIGHT"),
        ("ENTER", "RETURN"),
        ("DIVIDE", "ESCAPE"),
        ("0", "SPACE"),
        ("PERIOD", "TAB"),
        ("7", "s"),
        ("9", "c"),
    )
}


class Profile:
    """One action per physical control. A reassignment swaps any conflict."""

    def __init__(self, path: str, defaults: dict[int, str]) -> None:
        self.path = Path(path)
        self.defaults = {v: k for k, v in defaults.items()}
        self.bindings = self.defaults.copy()
        if self.path.is_file():
            try:
                data = json.loads(self.path.read_text())
                if (
                    isinstance(data, dict)
                    and all(type(v) is int and v >= 0 for v in data.values())
                    and len(set(data.values())) == len(data)
                ):
                    self.bindings = data
            except (OSError, ValueError):
                logging.warning("Using default controls for %s", path)

    def action(self, code: int) -> str | None:
        return next((a for a, k in self.bindings.items() if k == code), None)

    def bind(self, action: str, code: int) -> None:
        if code < 0:
            raise ValueError("Invalid control")
        conflict = self.action(code)
        if conflict:
            del self.bindings[conflict]
            if action in self.bindings:
                self.bindings[conflict] = self.bindings[action]
        self.bindings[action] = code
        self.save()

    def reset(self) -> None:
        self.bindings = self.defaults.copy()
        self.save()

    def save(self) -> None:
        try:
            self.path.write_text(json.dumps(self.bindings))
        except OSError:
            logging.warning("Could not save controls to %s", self.path)

    def held(self, stick: JoystickLike, action: str) -> bool:
        code = self.bindings.get(action, -1)
        return 0 <= code < stick.get_numbuttons() and bool(stick.get_button(code))


# SDL controller indices to logical buttons, independent of the USB layout.
SDL = (0, 1, 2, 3, 9, 10, 4, 6, 7, 8)
HAT = ((0, 1), (0, -1), (-1, 0), (1, 0))


class Controller:
    def __init__(self, index: int) -> None:
        from pygame._sdl2 import controller

        self.device = controller.Controller(index)
        self.triggers: set[int] = set()

    def get_numaxes(self) -> int:
        return 4

    def get_axis(self, axis: int) -> float:
        return self.device.get_axis(axis) / 32768

    def get_numbuttons(self) -> int:
        return len(BUTTONS)

    def get_button(self, index: int) -> bool:
        if index >= 10:
            return self.device.get_axis(index - 6) > 16000
        return bool(self.device.get_button(SDL[index]))

    def translate(self, event: pg.event.Event) -> pg.event.Event | None:
        if event.type in (pg.JOYBUTTONDOWN, pg.JOYBUTTONUP, pg.JOYHATMOTION):
            return None
        if event.type == pg.CONTROLLERBUTTONUP and event.button in SDL:
            return pg.event.Event(pg.JOYBUTTONUP, button=SDL.index(event.button))
        if event.type == pg.CONTROLLERBUTTONDOWN:
            if 11 <= event.button <= 14:
                return pg.event.Event(pg.JOYHATMOTION, value=HAT[event.button - 11])
            if event.button in SDL:
                return pg.event.Event(pg.JOYBUTTONDOWN, button=SDL.index(event.button))
        if event.type == pg.CONTROLLERAXISMOTION and event.axis in (4, 5):
            if event.value < 12000 and event.axis in self.triggers:
                self.triggers.discard(event.axis)
                return pg.event.Event(pg.JOYBUTTONUP, button=event.axis + 6)
            elif event.value > 16000 and event.axis not in self.triggers:
                self.triggers.add(event.axis)
                return pg.event.Event(pg.JOYBUTTONDOWN, button=event.axis + 6)
        return event


def connect(game: Game) -> None:
    if not pg.joystick.get_count():
        game.joystick = None
        return
    from pygame._sdl2 import controller

    try:
        controller.init()
        game.joystick = (
            Controller(0) if controller.is_controller(0) else pg.joystick.Joystick(0)  # type: ignore[assignment]
        )
    except pg.error:
        game.joystick = None


def events(game: Game) -> Iterator[pg.event.Event]:
    for event in pg.event.get():
        if event.type in (
            getattr(pg, "JOYDEVICEADDED", -1),
            getattr(pg, "JOYDEVICEREMOVED", -1),
        ):
            if event.type == getattr(pg, "JOYDEVICEREMOVED", -1) and hasattr(
                game, "wheel"
            ):
                game.wheel.finish(game)
            connect(game)
            continue
        stick = getattr(game, "joystick", None)
        if isinstance(stick, Controller):
            mapped = stick.translate(event)
            if mapped is not None:
                yield mapped
        else:
            yield event
