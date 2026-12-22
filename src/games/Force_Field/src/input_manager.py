from __future__ import annotations

from typing import ClassVar

from games.shared.input_manager_base import InputManagerBase
from games.shared.input_profiles import FPS_INPUT_PROFILES


class InputManager(InputManagerBase):
    """Manages input bindings and state for Force Field."""

    DEFAULT_BINDINGS: ClassVar[dict[str, int]] = {
        **FPS_INPUT_PROFILES["force_field"],
    }

    def is_action_pressed(self, action: str) -> bool:
        """SDL maps extended key codes such as arrows beyond len(keys)."""
        import pygame

        code = self.bindings.get(action)
        if not isinstance(code, int) or code < 0:
            return False
        try:
            return bool(pygame.key.get_pressed()[code])
        except (IndexError, OverflowError):
            return False

    def __init__(self, config_file: str = "force_field_keys.json") -> None:
        super().__init__(config_file)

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
