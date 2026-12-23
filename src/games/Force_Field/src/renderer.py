from __future__ import annotations

import logging
import math
import random
from typing import TYPE_CHECKING, Any

import pygame

from . import breach_ui, camera, crew, salvage
from . import constants as C  # noqa: N812
from .weapon_renderer import WeaponRenderer

if TYPE_CHECKING:
    from .game import Game

logger = logging.getLogger(__name__)


class GameRenderer:
    """Handles 3D world rendering and game view composition"""

    def __init__(self, screen: pygame.Surface) -> None:
        """Initialize the game renderer with a screen surface."""
        self.screen = screen
        self.weapon_renderer = WeaponRenderer(screen)

        # Optimization: Shared surface for alpha effects
        size = (C.SCREEN_WIDTH, C.SCREEN_HEIGHT)
        self.effects_surface = pygame.Surface(size, pygame.SRCALPHA)

    def render_game(self, game: Game) -> None:
        """Render gameplay.

        Preconditions (DbC):
            - ``game.raycaster`` is not None.
            - ``game.player`` is not None.

        Thin orchestrator: computes camera offsets, renders the 3D world,
        overlay effects, portal, weapon, HUD, and flips the display. Order
        of operations is preserved to keep the frame output identical.
        """
        if not (game.raycaster is not None):
            raise ValueError("DbC Blocked: Precondition failed.")
        if not (game.player is not None):
            raise ValueError("DbC Blocked: Precondition failed.")

        bob_offset, shake_x, shake_y = self._compute_camera_offsets(game)
        scene = camera.perspective(game)
        if game.enhanced:
            game.raycaster.draw(scene, bob_offset + shake_y)
        else:
            self._render_world(scene, bob_offset, shake_y)
        salvage.drops(scene)
        game.sector.draw_rift(scene)
        game.sector.squad.draw(scene)
        game.sector.scouts.draw(scene)
        self._render_effects_layer(game, shake_x, shake_y)
        if game.portal:
            salvage.gate(scene, game.portal["x"], game.portal["y"])
        game.combat_system.gas.draw(scene)
        for burst in game.particle_system.blasts:
            burst.draw(scene)
        if scene is not game:
            camera.draw(game)
        elif game.enhanced or game.player.current_weapon == "boozer":
            breach_ui.viewmodel(game)
        else:
            self._render_weapon_layer(game)

        self._render_hud_layer(game)
        game.sector.overlay(game)
        crew.badge(game)
        game.sector.squad.hud(game)
        from .targeting import reticle

        reticle(game, scene)

        pygame.display.flip()

    def _compute_camera_offsets(self, game: Game) -> tuple[float, int, int]:
        """Compute head-bob and screen-shake offsets for the current frame."""
        # Use player's bob_phase for consistent movement
        bob_offset = math.sin(game.player.bob_phase) * 10.0

        bob_offset += game.player.eye_offset * C.SCREEN_HEIGHT * 0.28
        shake_x = 0
        shake_y = 0
        if game.screen_shake > 0:
            shake_x = int(random.uniform(-game.screen_shake, game.screen_shake))
            shake_y = int(random.uniform(-game.screen_shake, game.screen_shake))

        return bob_offset, shake_x, shake_y

    def _render_world(self, game: Game, bob_offset: float, shake_y: int) -> None:
        """Render the 3D world (floor/ceiling and raycast scene)."""
        # Raycaster handles its own blitting to screen. We simulate camera
        # shake on 2D elements only to avoid affecting aiming.
        game.raycaster.render_floor_ceiling(
            self.screen, game.player, game.level, view_offset_y=bob_offset + shake_y
        )
        game.raycaster.render_3d(
            self.screen,
            game.player,
            [b for b in game.bots if b.type_data.get("visual_style") != "item"],
            game.level,
            view_offset_y=bob_offset + shake_y,
            projectiles=game.projectiles,
        )

    def _render_effects_layer(self, game: Game, shake_x: int, shake_y: int) -> None:
        """Render particles and damage flash to the effects surface, then blit."""
        if not game.particle_system.particles and not game.player.damage_flash_timer:
            return
        self.effects_surface.fill((0, 0, 0, 0))
        self._render_particles(game.particle_system.particles, (shake_x, shake_y))

        # Damage Flash
        if game.player.damage_flash_timer > 0:
            alpha = int((game.player.damage_flash_timer / 15.0) * 128)
            flash_surf = pygame.Surface(
                (C.SCREEN_WIDTH, C.SCREEN_HEIGHT), pygame.SRCALPHA
            )
            flash_surf.fill((255, 0, 0, alpha))
            self.effects_surface.blit(flash_surf, (0, 0))

        self.screen.blit(self.effects_surface, (shake_x, shake_y))

    def _render_weapon_layer(self, game: Game) -> None:
        """Render the weapon model and muzzle flash if firing."""
        if game.player.current_weapon in ("hive", "slimer", "c4", "blower", "polesaw"):
            breach_ui.viewmodel(game)
            return
        # WeaponRenderer.render_weapon draws directly to screen and returns
        # the (cx, cy) position used to anchor the muzzle flash.
        weapon_pos = self.weapon_renderer.render_weapon(game.player)

        if game.player.shooting:
            self.weapon_renderer.render_muzzle_flash(
                game.player.current_weapon, weapon_pos
            )

    def _render_hud_layer(self, game: Game) -> None:
        """Render the minimap (if enabled) and HUD."""
        if game.show_minimap:
            game.raycaster.render_minimap(
                self.screen,
                game.player,
                game.bots,
                game.visited_cells,
                game.portal,
            )

        # HUD is intentionally static (no shake applied).
        if game.enhanced:
            breach_ui.visor(game)
        else:
            game.ui_renderer.render_hud(game)

    def _render_particles(
        self, particles: list[Any], offset: tuple[int, int] = (0, 0)
    ) -> None:
        """Dispatch each particle to its type-specific sub-renderer."""
        ox, oy = offset
        for p in particles:
            if p.ptype == "laser":
                self._render_laser_particle(p, ox, oy)
            elif p.ptype == "normal":
                self._render_normal_particle(p, ox, oy)

    def _render_laser_particle(self, p: Any, ox: int, oy: int) -> None:
        """Draw a laser beam with fanned spread lines."""
        alpha = int(255 * (p.timer / C.LASER_DURATION))
        start = (p.start_pos[0] + ox, p.start_pos[1] + oy)
        end = (p.end_pos[0] + ox, p.end_pos[1] + oy)
        pygame.draw.line(self.effects_surface, (*p.color, alpha), start, end, p.width)
        for i in range(5):
            target_end = (end[0] + (i - 2) * 20, end[1])
            pygame.draw.line(
                self.effects_surface,
                (*p.color, max(0, alpha - 50)),
                start,
                target_end,
                max(1, p.width // 2),
            )

    def _render_normal_particle(self, p: Any, ox: int, oy: int) -> None:
        """Draw a fading circular explosion particle."""
        alpha = max(0, min(255, int(255 * p.timer / p.max_timer)))
        color = p.color
        rgba = (*color, alpha) if len(color) == 3 else (*color[:3], alpha)
        pygame.draw.circle(
            self.effects_surface,
            rgba,
            (int(p.x + ox), int(p.y + oy)),
            int(p.size),
        )
