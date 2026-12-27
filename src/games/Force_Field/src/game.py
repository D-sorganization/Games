from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import pygame

from games.shared.config import RaycasterConfig
from games.shared.fps_game_base import FPSGameBase

# Shared components
from games.shared.sound_manager_base import NullSoundManager, SoundManagerBase

from . import (
    combat_actions,
    devices,
    game_loop,
    game_session,
    gameplay_runtime,
    screen_flow,
    squad,
)
from . import constants as C  # noqa: N812
from .combat_system import CombatSystem
from .edition import Edition
from .entity_manager import EntityManager
from .game_input import GameInputHandler
from .input_manager import InputManager
from .particle_system import ParticleSystem
from .projectile import Projectile
from .renderer import GameRenderer
from .sector import Sector
from .sound import SoundManager
from .spawn_manager import FFSpawnManager
from .ui_renderer import UIRenderer

logger = logging.getLogger(__name__)


def sound_or_silence() -> SoundManagerBase:
    try:
        return SoundManager()
    except (pygame.error, OSError):
        logger.warning("Audio unavailable. Continuing silently.")
        return NullSoundManager()


class Game(FPSGameBase):
    """Main game class"""

    @property
    def enhanced(self) -> bool:
        return self.edition is not Edition.CLASSIC

    @enhanced.setter
    def enhanced(self, enabled: bool) -> None:
        """Retain the original two-edition API used by replays."""
        self.edition = Edition.BREACH if enabled else Edition.CLASSIC

    @property
    def gpu_scenery(self) -> bool:
        return self.edition is Edition.BREACH or (
            self.edition is Edition.TERRAIN and self.rich_terrain
        )

    def __init__(
        self,
        sound_manager: SoundManagerBase | None = None,
    ) -> None:
        """Initialize game.

        Args:
            sound_manager: Optional sound manager instance.  If not
                provided, a default SoundManager is created.  Pass a
                NullSoundManager for testing or headless environments.
        """
        # SDL must not bind a GLX context over the offscreen EGL renderer.
        os.environ.setdefault("SDL_FRAMEBUFFER_ACCELERATION", "0")
        os.environ.setdefault("SDL_RENDER_DRIVER", "software")
        super().init_fps_game(
            C,
            caption="Force Field - Arena Combat",
            sound_manager=sound_manager,
            sound_manager_factory=sound_or_silence,
            input_manager=InputManager(),
            entity_manager=EntityManager(),
            particle_system=ParticleSystem(),
            unlocked_weapons={"pistol", "rifle"},
            render_cls=GameRenderer,
            ui_render_cls=UIRenderer,
        )

        # Movement speed multiplier (1.0 = default, 0.5 = half, 2.0 = double speed)
        self.movement_speed_multiplier = 1.0
        devices.connect(self)
        self.edition = Edition.BREACH
        self.rich_terrain = False
        self.cpu_foundry = False
        self.animated_sprites = True
        self.third_person = False
        self.aim_assist = True
        self.lock_target: object | None = None
        self.hero = "Dayna"
        self.squad_mode = False
        self.orders = squad.ORDERS[0]
        self.tally: dict[str, int] = {}
        self.announced = 0
        self.voice_ticks = 0
        self._set_icon()
        self.pending_ticks = 1
        self.exit_started: int | None = None

        # Slider interaction state
        self.dragging_speed_slider = False
        self.setup_row = 0
        self.arsenal_index: int | None = None
        from .wheel import Selector

        self.wheel = Selector()
        self.preset = 0
        self.custom_kit: list[str] = []
        self.william_kit = list(game_session.SIGNATURE)
        self.loadout: list[str] = [
            name
            for name in (
                "rifle",
                "slimer",
                "c4",
                "blower",
                "polesaw",
                "boozer",
                "hive",
                "lightning",
                "bands",
                "magnet",
                "prism",
                "duck",
                "pizza",
                "popcorn",
                "bubble",
                "disco",
                "plunger",
            )
            if name in C.WEAPONS
        ]
        self.pause_row = 0
        self.binding_index = 0
        self.checkpoint_status = ""

        self.screen_shake = 0.0
        self.sector = Sector()
        self.spawn_manager = FFSpawnManager(self.entity_manager)
        self.combat_system = CombatSystem(self)

        # Game Input Handler
        self.game_input_handler = GameInputHandler(self)

        # Raycaster Config
        self.raycaster_config = self._make_raycaster_config()

    def _get_best_spawn_point(self) -> tuple[float, float, float]:
        """Spawn in the middle of an open cell, clear of adjoining walls."""
        x, y, angle = super()._get_best_spawn_point()
        return int(x) + 0.5, int(y) + 0.5, angle

    @staticmethod
    def _set_icon() -> None:
        import pygame

        icon = Path(__file__).resolve().parents[1] / "force_field_icon.png"
        if hasattr(pygame.display, "set_icon") and icon.is_file():
            pygame.display.set_icon(pygame.image.load(icon))

    def _make_raycaster_config(self) -> RaycasterConfig:
        """Build and return the RaycasterConfig from game constants."""
        return RaycasterConfig(
            SCREEN_WIDTH=C.SCREEN_WIDTH,
            SCREEN_HEIGHT=C.SCREEN_HEIGHT,
            FOV=C.FOV,  # type: ignore
            HALF_FOV=C.HALF_FOV,  # type: ignore
            ZOOM_FOV_MULT=C.ZOOM_FOV_MULT,
            DEFAULT_RENDER_SCALE=C.DEFAULT_RENDER_SCALE,  # type: ignore
            MAX_DEPTH=C.MAX_DEPTH,  # type: ignore
            FOG_START=C.FOG_START,
            FOG_COLOR=C.FOG_COLOR,
            LEVEL_THEMES=C.LEVEL_THEMES,
            WALL_COLORS=C.WALL_COLORS,
            ENEMY_TYPES=C.ENEMY_TYPES,
            DARK_GRAY=C.DARK_GRAY,
            BLACK=C.BLACK,
            CYAN=C.CYAN,
            RED=C.RED,
            GREEN=C.GREEN,
            GRAY=C.GRAY,
            WHITE=C.WHITE,
            YELLOW=C.YELLOW,
        )

    def _wire_event_bus(self) -> None:
        """Subscribe subsystems to game events via the event bus."""
        self.event_bus.subscribe(
            "bot_killed",
            lambda **kw: self.sound_manager.play_sound("scream"),
        )

    def start_game(self) -> None:
        """Start a new run using the configured campaign options."""
        game_session.start_game(self)

    def start_level(self) -> None:
        """Start the current level with a fresh spawn and preserved loadout."""
        game_session.start_level(self)

    def save_game(self, filename: str = "force_field_level.txt") -> None:
        """Save a level checkpoint, leaving other games' saves alone."""
        try:
            target = Path(filename)
            with NamedTemporaryFile("w", dir=target.parent, delete=False) as tmp:
                try:
                    json.dump({"version": 1, "level": self.level}, tmp)
                    tmp.flush()
                    os.fsync(tmp.fileno())
                    tmp.close()
                    os.replace(tmp.name, target)
                finally:
                    Path(tmp.name).unlink(missing_ok=True)
        except OSError:
            self.add_message("SAVE FAILED", C.RED)
        else:
            self.add_message("LEVEL SAVED", C.GREEN)

    def load_checkpoint(self) -> bool:
        """Select the saved starting sector if the checkpoint is valid."""
        try:
            with open("force_field_level.txt", encoding="ascii") as slot:
                raw = slot.read(1025)
            if len(raw) > 1024:
                return False
            level = json.loads(raw)
            if isinstance(level, dict):
                if type(level.get("version")) is not int or level["version"] != 1:
                    return False
                level = level.get("level")
        except (OSError, ValueError, RecursionError):
            return False
        if type(level) is not int or not 1 <= level <= 999:
            return False
        self.selected_start_level = level
        return True

    def explode_bomb(self, projectile: Projectile) -> None:
        """Handle bomb explosion logic"""
        self.combat_system.explode_bomb(projectile)

    def explode_laser(self, impact_x: float, impact_y: float) -> None:
        """Trigger Massive Laser Explosion at Impact Point"""
        self.combat_system.explode_laser(impact_x, impact_y)

    def explode_plasma(self, projectile: Projectile) -> None:
        """Trigger plasma AOE explosion"""
        self.combat_system.explode_plasma(projectile)

    def explode_pulse(self, projectile: Projectile) -> None:
        """Trigger pulse AOE explosion (smaller than plasma)"""
        self.combat_system.explode_pulse(projectile)

    def explode_rocket(self, projectile: Projectile) -> None:
        """Trigger rocket AOE explosion"""
        self.combat_system.explode_rocket(projectile)

    def explode_freezer(self, projectile: Projectile) -> None:
        """Trigger freezer AOE explosion"""
        self.combat_system.explode_freezer(projectile)

    def execute_melee_attack(self) -> None:
        """Execute the melee attack owned by the combat-actions subsystem."""
        combat_actions.execute_melee_attack(self)

    def create_melee_sweep_effect(self) -> None:
        """Create the melee slash particles via the combat-actions module."""
        combat_actions.create_melee_sweep_effect(self)

    def _check_game_over(self) -> bool:
        """Delegate death handling to the gameplay runtime subsystem."""
        return gameplay_runtime.check_game_over(self)

    def _update_screen_shake(self) -> None:
        """Delegate screen-shake decay to the gameplay runtime subsystem."""
        gameplay_runtime.update_screen_shake(self)

    def _check_portal_completion(self) -> bool:
        """Delegate portal logic to the gameplay runtime subsystem."""
        return gameplay_runtime.check_portal_completion(self)

    def _handle_combat_input(self) -> None:
        """Delegate held-fire handling to the gameplay runtime subsystem."""
        gameplay_runtime.handle_combat_input(self)

    def _handle_joystick_input(self, shield_active: bool) -> bool:
        """Delegate controller input handling to the gameplay runtime."""
        return gameplay_runtime.handle_joystick_input(self, shield_active)

    def _update_damage_texts(self) -> None:
        """Delegate damage-text animation to the gameplay runtime."""
        gameplay_runtime.update_damage_texts(self)

    def _handle_keyboard_movement(self, keys) -> None:
        """Delegate keyboard movement to the gameplay runtime subsystem."""
        gameplay_runtime.handle_keyboard_movement(self, keys)

    def _update_fog_of_war(self) -> None:
        """Delegate near-field fog reveal to the gameplay runtime."""
        gameplay_runtime.update_fog_of_war(self)

    def _check_item_pickups(self) -> None:
        """Delegate pickup handling to the gameplay runtime subsystem."""
        gameplay_runtime.check_item_pickups(self)

    def _update_large_fog_reveal(self) -> None:
        """Delegate wide minimap reveal to the gameplay runtime."""
        gameplay_runtime.update_large_fog_reveal(self)

    def _update_atmosphere(self) -> None:
        """Delegate ambient audio updates to the gameplay runtime."""
        gameplay_runtime.update_atmosphere(self)

    def _check_kill_combo(self) -> None:
        """Delegate combo expiry logic to the gameplay runtime."""
        gameplay_runtime.check_kill_combo(self)

    def update_game(self) -> None:
        """Update one active gameplay frame through the runtime subsystem."""
        gameplay_runtime.update_game(self)

    def handle_intro_events(self) -> None:
        """Delegate intro events to the screen-flow subsystem."""
        screen_flow.handle_intro_events(self)

    def cycle_scenery(self, direction: int) -> None:
        """Cycle from stepped scenery to GPU and CPU Foundry without opening GL."""
        index = (int(self.rich_terrain) + 2 * int(self.cpu_foundry) + direction) % 3
        self.rich_terrain, self.cpu_foundry = index == 1, index == 2

    def handle_menu_events(self) -> None:
        """Delegate main-menu events to the screen-flow subsystem."""
        screen_flow.handle_menu_events(self)

    def handle_map_select_events(self) -> None:
        """Delegate setup-screen events to the screen-flow subsystem."""
        screen_flow.handle_map_select_events(self)

    def handle_level_complete_events(self) -> None:
        """Delegate level-complete events to the screen-flow subsystem."""
        screen_flow.handle_level_complete_events(self)

    def handle_game_over_events(self) -> None:
        """Delegate game-over events to the screen-flow subsystem."""
        screen_flow.handle_game_over_events(self)

    def handle_key_config_events(self) -> None:
        """Delegate key-config events to the screen-flow subsystem."""
        screen_flow.handle_key_config_events(self)

    def _update_intro_logic(self, elapsed: int) -> None:
        """Delegate intro timing to the screen-flow subsystem."""
        screen_flow.update_intro_logic(self, elapsed)

    def run(self) -> None:
        """Delegate top-level frame dispatch to the loop subsystem."""
        game_loop.run(self)
