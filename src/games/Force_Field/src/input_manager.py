from __future__ import annotations

from pathlib import Path
from typing import ClassVar

import pygame

from games.shared.input_manager_base import InputManagerBase
from games.shared.input_profiles import FPS_INPUT_PROFILES

from .constants import WEAPONS
from .devices import KEYPAD, PAD, Profile
from .midway import MIDWAY

TOOL_KEYS = {
    name: ord(w["key"].lower())
    for name, w in WEAPONS.items()
    if w["key"].isalpha() or name in MIDWAY
}


class InputManager(InputManagerBase):
    """Manages input bindings and state for Force Field."""

    DEFAULT_BINDINGS: ClassVar[dict[str, int]] = {
        **{
            k: v
            for k, v in FPS_INPUT_PROFILES["force_field"].items()
            if k != "interact"
        },
        "jump": pygame.K_SPACE,
        "crouch": pygame.K_LCTRL,
        "shield": pygame.K_x,
        "shoot": pygame.K_RCTRL,
        "dash": pygame.K_e,
        "sprint": pygame.K_LSHIFT,
        "next_weapon": pygame.K_TAB,
        "shoot_alt": pygame.K_LALT,
        "melee": pygame.K_q,
        "warp": pygame.K_g,
        "camera": pygame.K_v,
        "swap": ord("t"),
        **TOOL_KEYS,
        "map": pygame.K_m,
        "bfg": pygame.K_8,
        "flamethrower": pygame.K_9,
        "pulse": pygame.K_0,
        "freezer": pygame.K_MINUS,
    }

    def is_action_pressed(self, action: str) -> bool:
        """SDL maps extended key codes such as arrows beyond len(keys)."""

        keys = pygame.key.get_pressed()
        for profile in (self.bindings, self.keypad.bindings):
            code = profile.get(action)
            if (
                code is None
                or self.bindings.get(action) != code
                and code in self.bindings.values()
            ):
                continue
            try:
                if keys[code]:
                    return True
            except (KeyError, IndexError, OverflowError):
                continue
        return False

    def is_action_just_pressed(self, event: pygame.event.Event, action: str) -> bool:
        if event.type == pygame.JOYBUTTONDOWN:
            return bool(self.pad.bindings.get(action) == event.button)
        if event.type == pygame.KEYDOWN and event.key not in self.bindings.values():
            return bool(self.keypad.bindings.get(action) == event.key)
        return super().is_action_just_pressed(event, action)

    def __init__(self, config_file: str = "force_field_keys.json") -> None:
        super().__init__(config_file)
        self.fov_file = Path(str(config_file) + ".fov")
        self.fov = 60
        try:
            angle = int(self.fov_file.read_text(encoding="ascii"))
            if angle in self.ANGLES:
                self.fov = angle
        except (OSError, ValueError):
            pass
        self.motion_file = Path(str(config_file) + ".motion")
        self.reduced_motion = False
        try:
            self.reduced_motion = (
                self.motion_file.read_text(encoding="ascii").strip() == "reduced"
            )
        except (OSError, UnicodeError):
            pass
        self.pickup_file = Path(str(config_file) + ".pickup")
        self.pickup_mode = "never"
        try:
            value = self.pickup_file.read_text(encoding="ascii").strip()
            if value in self.PICKUPS:
                self.pickup_mode = value
        except (OSError, UnicodeError):
            pass
        self.pad = Profile(str(config_file) + ".pad", PAD)
        self.keypad = Profile(str(config_file) + ".kp", KEYPAD)
        # Legacy saves predate several bindings. Prefer the saved movement keys.
        seen: set[int] = set()
        for action, key in self.bindings.items():
            if not isinstance(key, int) or key < 0 or key in seen:
                key = next(
                    code
                    for code in self.DEFAULT_BINDINGS.values()
                    if code not in self.bindings.values()
                )
                self.bindings[action] = key
            seen.add(key)

    ANGLES = range(45, 106, 5)

    def set_motion(self, reduced: bool) -> bool:
        """Keep the requested view for this run even if the directory is read-only."""
        self.reduced_motion = reduced
        try:
            self.motion_file.write_text(
                "reduced" if reduced else "full", encoding="ascii"
            )
        except OSError:
            return False
        return True

    def set_fov(self, angle: int) -> bool:
        if angle not in self.ANGLES:
            raise ValueError(angle)
        self.fov = angle
        try:
            self.fov_file.write_text(str(angle), encoding="ascii")
        except OSError:
            return False
        return True

    PICKUPS = {
        "never": "Don't switch",
        "new": "New weapons",
        "better": "New and better",
    }

    def set_pickup(self, mode: str) -> bool:
        if mode not in self.PICKUPS:
            raise ValueError(mode)
        self.pickup_mode = mode
        try:
            self.pickup_file.write_text(mode, encoding="ascii")
        except OSError:
            return False
        return True

    def bind_key(self, action: str, key_code: int) -> None:
        """Swap conflicting actions, leaving each bound to a usable key."""
        if action not in self.bindings:
            return
        for name, current in self.bindings.items():
            if current == key_code:
                self.bindings[name] = self.bindings[action]
                break
        super().bind_key(action, key_code)
        self.save_config()
