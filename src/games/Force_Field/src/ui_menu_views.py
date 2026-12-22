from __future__ import annotations

import random
from typing import TYPE_CHECKING, Any

import pygame

from . import constants as C  # noqa: N812
from .screen_flow import MAP_SELECT_ROW_HEIGHT, MAP_SELECT_TOP

if TYPE_CHECKING:
    from .game import Game
    from .ui_renderer import UIRenderer


def render_menu(renderer: UIRenderer) -> None:
    """Render the main menu screen."""
    renderer.screen.fill(C.BLACK)

    title = renderer.title_font.render("FORCE FIELD", True, C.RED)
    title_rect = title.get_rect(center=(C.SCREEN_WIDTH // 2, 100))

    subtitle = renderer.subtitle_font.render("THE ARENA AWAITS", True, C.WHITE)
    subtitle_rect = subtitle.get_rect(center=(C.SCREEN_WIDTH // 2, 160))

    renderer.screen.blit(title, title_rect)
    renderer.screen.blit(subtitle, subtitle_rect)

    update_blood_drips(renderer, title_rect)
    draw_blood_drips(renderer, renderer.title_drips)

    if (pygame.time.get_ticks() // 500) % 2 == 0:
        prompt = renderer.font.render("CLICK TO BEGIN", True, C.GRAY)
        prompt_rect = prompt.get_rect(
            center=(C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 150)
        )
        renderer.screen.blit(prompt, prompt_rect)

    credit = renderer.tiny_font.render("A Jasper Production", True, C.DARK_GRAY)
    credit_rect = credit.get_rect(center=(C.SCREEN_WIDTH // 2, C.SCREEN_HEIGHT - 50))
    renderer.screen.blit(credit, credit_rect)
    pygame.display.flip()


def update_blood_drips(renderer: UIRenderer, rect: pygame.Rect) -> None:
    """Spawn and update blood drips interacting with the title rect."""
    if random.random() < 0.3:
        x = random.randint(rect.left, rect.right)
        renderer.title_drips.append(
            {
                "x": x,
                "y": rect.top,
                "start_y": rect.top,
                "speed": random.uniform(0.5, 2.0),
                "size": random.randint(2, 4),
                "color": (random.randint(180, 255), 0, 0),
            }
        )

    for drip in renderer.title_drips:
        drip["y"] += drip["speed"]
        drip["speed"] *= 1.02
    renderer.title_drips = [
        drip for drip in renderer.title_drips if drip["y"] <= C.SCREEN_HEIGHT
    ]


def draw_blood_drips(renderer: UIRenderer, drips: list[dict[str, Any]]) -> None:
    """Draw decorative title blood drips."""
    for drip in drips:
        pygame.draw.line(
            renderer.screen,
            drip["color"],
            (drip["x"], drip["start_y"]),
            (drip["x"], drip["y"]),
            drip["size"],
        )
        pygame.draw.circle(
            renderer.screen,
            drip["color"],
            (drip["x"], int(drip["y"])),
            drip["size"] + 1,
        )


def _draw_mission_setup_title(renderer: UIRenderer) -> None:
    """Render the 'MISSION SETUP' title with shadow outline."""
    title = renderer.subtitle_font.render("MISSION SETUP", True, C.RED)
    for off_x, off_y in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
        shadow = renderer.subtitle_font.render("MISSION SETUP", True, (50, 0, 0))
        shadow_rect = shadow.get_rect(center=(C.SCREEN_WIDTH // 2 + off_x, 100 + off_y))
        renderer.screen.blit(shadow, shadow_rect)
    title_rect = title.get_rect(center=(C.SCREEN_WIDTH // 2, 100))
    renderer.screen.blit(title, title_rect)


def _draw_settings_rows(
    renderer: UIRenderer,
    settings: list[tuple[str, str]],
    start_y: int,
    line_height: int,
) -> None:
    """Render label/value rows for the settings list."""
    mouse_pos = pygame.mouse.get_pos()
    for index, (label, value) in enumerate(settings):
        y_pos = start_y + index * line_height
        color = C.YELLOW if abs(mouse_pos[1] - y_pos) < 20 else C.WHITE
        label_surface = renderer.retro_subtitle_font.render(f"{label}:", True, C.GRAY)
        label_rect = label_surface.get_rect(
            right=C.SCREEN_WIDTH // 2 - 20,
            centery=y_pos,
        )
        value_surface = renderer.retro_subtitle_font.render(value, True, color)
        value_rect = value_surface.get_rect(
            left=C.SCREEN_WIDTH // 2 + 20,
            centery=y_pos,
        )
        renderer.screen.blit(label_surface, label_rect)
        renderer.screen.blit(value_surface, value_rect)


def render_map_select(renderer: UIRenderer, game: Game) -> None:
    """Render the pre-run map selection screen."""
    renderer.screen.fill(C.BLACK)

    _draw_mission_setup_title(renderer)

    settings = [
        ("Map Size", str(game.selected_map_size)),
        ("Difficulty", game.selected_difficulty),
        ("Start Level", str(game.selected_start_level)),
        ("Lives", str(game.selected_lives)),
    ]
    _draw_settings_rows(
        renderer,
        settings,
        start_y=MAP_SELECT_TOP + MAP_SELECT_ROW_HEIGHT // 2,
        line_height=MAP_SELECT_ROW_HEIGHT,
    )

    renderer.start_button.draw(renderer.screen, renderer.retro_font)

    instructions = [
        "WASD Move   Tab Sprint   Shift Dash   Mouse Look   Wheel Weapons",
        "L/R Fire   R Reload   Z Zoom   F Bomb   Q Melee   Space Shield",
        "L   Load saved level",
    ]
    y_pos = 380
    for line in instructions:
        text = renderer.tiny_font.render(line, True, C.RED)
        text_rect = text.get_rect(center=(C.SCREEN_WIDTH // 2, y_pos))
        renderer.screen.blit(text, text_rect)
        y_pos += 25

    pygame.display.flip()
