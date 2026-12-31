from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pygame

from games.shared.constants import PLAYER_ROT_SPEED, GameState

from . import constants as C  # noqa: N812
from . import crew, devices, squad
from .camera import PAUSE_VIEW
from .input_manager import TOOL_KEYS
from .projectile import Projectile
from .screen_flow import menu_events
from .ui_overlay_views import PAUSE_ITEMS, SLIDER_Y, pause_rect

if TYPE_CHECKING:
    from .game import Game
    from .player import Player

logger = logging.getLogger(__name__)


class GameInputHandler:
    """Handles all input events for the game."""

    def __init__(self, game: Game):
        self._game = game

    @property
    def game(self) -> Game:
        """Return the owned game object."""
        return self._game

    @property
    def player(self) -> Player:
        """Return the active player, raising when the game is not ready."""
        if self._game.player is None:
            raise ValueError("DbC Blocked: Precondition failed.")
        return self._game.player

    @property
    def input_manager(self):
        return self._game.input_manager

    @property
    def combat_system(self):
        return self._game.combat_system

    @property
    def entity_manager(self):
        return self._game.entity_manager

    @property
    def sound_manager(self):
        return self._game.sound_manager

    @property
    def ui_renderer(self):
        return self._game.ui_renderer

    def _set_mouse_grab(self, grabbed: bool) -> None:
        pygame.mouse.set_visible(not grabbed)
        pygame.event.set_grab(grabbed)

    def _pause_game(self) -> None:
        game = self._game
        game.paused = True
        game.pause_row = 0
        self.sound_manager.pause_all()
        if hasattr(game, "wheel"):
            game.wheel.finish(game)
        game.pause_start_time = pygame.time.get_ticks()
        self._set_mouse_grab(False)

    def _resume_game(self) -> None:
        game = self._game
        game.paused = False
        game.dragging_speed_slider = False
        self.sound_manager.unpause_all()
        if game.pause_start_time > 0:
            now = pygame.time.get_ticks()
            pause_duration = now - game.pause_start_time
            game.total_paused_time += pause_duration
            game.pause_start_time = 0
        self._set_mouse_grab(True)

    def _open_cheat_input(self) -> None:
        game = self._game
        game.cheat_mode_active = True
        game.current_cheat_input = ""

    def _close_cheat_input(self, message: str | None = None) -> None:
        game = self._game
        game.cheat_mode_active = False
        if message is not None:
            game.add_message(message, C.GRAY)

    def _trigger_all_weapons_cheat(self) -> None:
        game = self._game
        game.unlocked_weapons = set(C.WEAPONS.keys())
        if game.player:
            for weapon_name in game.player.ammo:
                game.player.ammo[weapon_name] = 999
        game.add_message("ALL WEAPONS UNLOCKED", C.YELLOW)
        game.current_cheat_input = ""
        game.cheat_mode_active = False

    def _trigger_god_mode_cheat(self) -> None:
        game = self._game
        game.god_mode = not game.god_mode
        game.add_message(
            "GOD MODE ON" if game.god_mode else "GOD MODE OFF",
            C.YELLOW,
        )
        if game.player:
            game.player.health = 100
            game.player.god_mode = game.god_mode
        game.current_cheat_input = ""
        game.cheat_mode_active = False

    def _shoot_primary(self) -> None:
        if self.player.shoot():
            self.combat_system.fire_weapon()

    def _shoot_secondary(self) -> None:
        if self.player.fire_secondary():
            self.combat_system.fire_weapon(is_secondary=True)

    def _spawn_bomb(self) -> None:
        player = self.player
        if player.activate_bomb():
            bomb = Projectile(
                player.x,
                player.y,
                player.angle,
                damage=1000,
                speed=0.4,
                is_player=True,
                color=(50, 50, 50),
                size=0.4,
                weapon_type="bomb",
                z=0.5,
                vz=0.15,
                gravity=0.015,
            )
            bomb.shooter = self.game.hero
            self.entity_manager.add_projectile(bomb)

    def _toggle_pause(self) -> None:
        if self._game.paused:
            self._resume_game()
        else:
            self._pause_game()

    def handle_game_events(self) -> None:
        """Handle events during gameplay."""
        events = (
            menu_events(self.game) if self.game.paused else devices.events(self.game)
        )
        from .wheel import Selector

        selector = getattr(self.game, "wheel", None)
        if isinstance(selector, Selector):
            selector.update(self.game)
        for event in events:
            if isinstance(selector, Selector) and selector.handle(self.game, event):
                continue
            if event.type == pygame.QUIT:
                self._game.running = False
            elif event.type == getattr(pygame, "WINDOWFOCUSLOST", None):
                if not self.game.paused:
                    self._pause_game()
            elif event.type == getattr(pygame, "MOUSEWHEEL", None):
                if not self.game.paused and not self.game.cheat_mode_active:
                    self._cycle_weapon(event.y)
            elif event.type == getattr(pygame, "JOYHATMOTION", None):
                if not self.game.paused and not self.game.cheat_mode_active:
                    x, y = event.value
                    self._cycle_weapon(-x or y)
            elif event.type == pygame.JOYBUTTONDOWN:
                if not self.game.cheat_mode_active and not self.game.paused:
                    event.key = -1
                    self._handle_gameplay_input(event)
            elif event.type == pygame.KEYDOWN:
                if self._game.cheat_mode_active:
                    self._handle_cheat_input(event)
                else:
                    self._handle_gameplay_input(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.game.paused:
                    if event.button == 1 and not self.game.cheat_mode_active:
                        self._handle_pause_menu_click(event)
                elif not self._game.cheat_mode_active:
                    if event.button == 1:
                        self._shoot_primary()
                    elif event.button == 3:
                        self._shoot_secondary()
                    elif event.button == 6:
                        self.game.sector.warp(self.game)
                    elif event.button == 2:
                        self.player.dash()
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    self._game.dragging_speed_slider = False
            elif event.type == pygame.MOUSEMOTION:
                if self._game.paused and self._game.dragging_speed_slider:
                    self._handle_speed_slider(event)
                elif not self.game.paused and not self.game.cheat_mode_active:
                    self._aim(event.rel)

    def _aim(self, delta: tuple[int, int]) -> None:
        speed = self.input_manager.mouse_sensitivity * PLAYER_ROT_SPEED
        if self.player.zoomed:
            speed *= C.ZOOM_FOV_MULT
        self.player.rotate(delta[0] * speed)
        self.player.pitch_view(-delta[1] * speed * C.SCREEN_HEIGHT)

    def _pause_key(self, key: int) -> None:
        game = self.game
        if game.squad_mode and key == pygame.K_o:
            squad.cycle(game)
        elif game.squad_mode and key == pygame.K_c:
            game.sector.squad.switch(game)
        elif game.squad_mode and pygame.K_F1 <= key <= pygame.K_F10:
            game.sector.squad.switch(game, crew.NAMES[key - pygame.K_F1])
        elif key in (pygame.K_UP, pygame.K_DOWN):
            step = 1 if key == pygame.K_DOWN else -1
            game.pause_row = (game.pause_row + step) % len(PAUSE_ITEMS)
        elif key == pygame.K_RETURN:
            self._choose_pause_item(game.pause_row)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            adjustment = 0.1 if key == pygame.K_RIGHT else -0.1
            current = self.input_manager.mouse_sensitivity
            self.input_manager.mouse_sensitivity = max(
                0.2, min(3, current + adjustment)
            )

    def _cycle_weapon(self, direction: int) -> None:
        """Wrap through equipped slots in catalog order, skipping locked gear."""
        slots = [name for name in C.WEAPONS if name in self.game.unlocked_weapons]
        if direction and self.player.current_weapon in slots:
            index = slots.index(self.player.current_weapon)
            target = (index - (1 if direction > 0 else -1)) % len(slots)
            self.game.switch_weapon_with_message(slots[target])

    def _handle_cheat_input(self, event: pygame.event.Event) -> None:
        """Handle input when cheat mode is active."""
        if event.key == pygame.K_RETURN or event.key == pygame.K_ESCAPE:
            self._close_cheat_input("CHEAT INPUT CLOSED")
        elif event.key == pygame.K_BACKSPACE:
            self._game.current_cheat_input = self._game.current_cheat_input[:-1]
        else:
            self._game.current_cheat_input += event.unicode
            code = self._game.current_cheat_input.upper()
            if code.endswith("IDFA"):
                self._trigger_all_weapons_cheat()
            elif code.endswith("IDDQD"):
                self._trigger_god_mode_cheat()

    def _handle_gameplay_input(self, event: pygame.event.Event) -> None:
        """Handle standard gameplay keyboard events."""
        if (
            self.input_manager.is_action_just_pressed(event, "pause")
            or event.key == pygame.K_ESCAPE
        ):
            self._toggle_pause()
        elif self.input_manager.is_action_just_pressed(event, "camera"):
            self.game.third_person = not self.game.third_person
        elif self.game.paused:
            self._pause_key(event.key)
        elif event.key == pygame.K_c and (pygame.key.get_mods() & pygame.KMOD_CTRL):
            self._open_cheat_input()
            self._game.add_message("CHEAT MODE: TYPE CODE", C.PURPLE)
        elif not self._game.paused:
            self._handle_weapon_switch_keys(event)

    def _handle_weapon_switch_keys(self, event: pygame.event.Event) -> None:
        """Dispatch weapon-select, action, and utility key events during gameplay."""

        def pressed(name: str) -> bool:
            return self.input_manager.is_action_just_pressed(event, name)

        for slot, name in enumerate(
            ("pistol", "rifle", "shotgun", "laser", "plasma", "rocket"), 1
        ):
            if pressed(f"weapon_{slot}"):
                self.game.switch_weapon_with_message(name)
                return
        for name in ("minigun", "bfg", "flamethrower", "pulse", "freezer", *TOOL_KEYS):
            if pressed("weapon_minigun" if name == "minigun" else name):
                self.game.switch_weapon_with_message(name)
                return
        if pressed("swap"):
            self.game.sector.squad.switch(self.game)
        elif (
            self.game.squad_mode
            and event.key not in self.input_manager.bindings.values()
            and getattr(pygame, "K_F1", 999999999)
            <= event.key
            <= getattr(pygame, "K_F10", -1)
        ):
            self.game.sector.squad.switch(
                self.game, crew.NAMES[event.key - pygame.K_F1]
            )
        elif pressed("jump"):
            self.player.jump(self.game.game_map)
        elif pressed("next_weapon"):
            self.game.wheel.start(self.game, event)
        elif pressed("reload"):
            if not self.game.squad_mode or not self.game.sector.squad.revive(self.game):
                self.player.reload()
        elif pressed("zoom"):
            self.player.zoomed = not self.player.zoomed
        elif pressed("melee"):
            if self.player.melee_attack():
                self.game.execute_melee_attack()
        elif pressed("bomb"):
            self._spawn_bomb()
        elif pressed("shoot"):
            self._shoot_primary()
        elif pressed("shoot_alt"):
            self._shoot_secondary()
        elif pressed("warp"):
            self.game.sector.warp(self.game)
        elif pressed("map"):
            self.game.show_minimap = not self.game.show_minimap
        elif pressed("dash"):
            self.player.dash()
        elif event.key in (pygame.K_F9, getattr(pygame, "K_F11", -1)):
            self.game.cycle_render_scale()

    def _handle_pause_menu_click(self, event: pygame.event.Event) -> None:
        """Handle clicks in pause menu."""
        mx, my = event.pos
        if self.game.squad_mode is True and squad.click(self.game, event.pos):
            return
        if PAUSE_VIEW.collidepoint(event.pos):
            self.game.third_person = not self.game.third_person
            return
        for i in range(len(PAUSE_ITEMS)):
            rect = pause_rect(i)
            if rect.collidepoint((mx, my)):
                self._choose_pause_item(i)
                return
        slider_y = SLIDER_Y
        slider_width = 200
        slider_height = 10
        slider_x = C.SCREEN_WIDTH // 2 - slider_width // 2
        slider_rect = pygame.Rect(slider_x, slider_y, slider_width, slider_height + 10)

        if slider_rect.collidepoint((mx, my)):
            self._handle_speed_slider(event)
            self._game.dragging_speed_slider = True

    def _choose_pause_item(self, index: int) -> None:
        game = self.game
        if index == 0:
            self._resume_game()
        elif index == 1:
            game.save_game()
        elif index == 2:
            self._open_cheat_input()
        elif index == 3:
            game.state = GameState.KEY_CONFIG
            game.binding_action = None
        elif index == 4:
            game.state = GameState.MENU
            self.sound_manager.unpause_all()
            game.paused = False
            self.sound_manager.start_music("music_loop")

    def _handle_speed_slider(self, event: pygame.event.Event) -> None:
        """Handle dragging the speed slider."""
        mx, _ = event.pos
        slider_width = 200
        slider_x = C.SCREEN_WIDTH // 2 - slider_width // 2

        relative_x = mx - slider_x
        speed_ratio = max(0.0, min(1.0, relative_x / slider_width))
        self._game.movement_speed_multiplier = 0.5 + speed_ratio * 1.5
