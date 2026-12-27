"""Rebuild the portable cutouts from the in-game rigs using a headless GL context.

Run from the repository root with PYTHONPATH=src and SDL_VIDEODRIVER=dummy.
The checked-in sheets ship with the game. Players never run this script.
"""

from __future__ import annotations

import logging
import math
import os
from typing import Any

import numpy as np
import pygame as pg

from games.Force_Field.src import bestiary, turntable, world
from games.Force_Field.src.bot import Bot
from games.Force_Field.src.models import Cast, Pose
from games.Force_Field.src.sector import GUARDS

SUPERSAMPLE = 2
DISTANCE = 15.0
LOGGER = logging.getLogger(__name__)


def photograph(
    actor: Bot, angle: int, frame: int, studio: Cast, canvas: Any
) -> pg.Surface:
    """Use the live instance stream and shaders to capture one animation pose."""
    width, height = turntable.CELL
    actor.walk_animation = math.tau * frame / turntable.STRIDE
    actor.shoot_animation = 1.0 if frame == turntable.STRIDE + 1 else 0.0
    angle_rad = math.tau * angle / turntable.STEPS - math.pi / 2
    cos, sin = math.cos(angle_rad), math.sin(angle_rad)
    root = Pose([], (0, DISTANCE, 0), (-sin, cos, 0), (cos, sin, 0))
    tick = round(12 * actor.walk_animation)
    bestiary.build(root, actor, tick, 1 if frame == turntable.STRIDE else 0, False)
    canvas.clear()
    studio.submit(studio.meshes[0], root.parts)
    pixels = canvas.read(components=4)
    color = pg.image.frombuffer(pixels, canvas.size, "BGRA")
    surface = pg.transform.smoothscale(color, (width, height))
    area = surface.get_bounding_rect()
    if (
        not area
        or area.x < 1
        or area.y < 1
        or area.right >= width
        or area.bottom >= height
    ):
        raise ValueError(
            f"Actor outside the photographic frame: {actor.enemy_type}, {area}"
        )
    return surface


def generate(ctx: Any) -> None:
    """Rotate all characters through eight angles with six strides and two cues."""
    w, h = turntable.CELL
    count = turntable.STEPS
    canvas = ctx.simple_framebuffer((w * SUPERSAMPLE, h * SUPERSAMPLE), components=4)
    canvas.use()
    ctx.enable(ctx.DEPTH_TEST)
    studio = Cast(ctx, turntable.ROOT.parent)
    studio.shader["eye"].value = (
        0.0,
        0.0,
        (turntable.GROUND - h / 2) / turntable.UNITS,
    )
    zoom = 2 * DISTANCE * turntable.UNITS
    studio.shader["view"].value = (0.0, 1.0, zoom / w, zoom / h)
    studio.shader["shift"].value = 0.0
    studio.shader["lamps"].write(np.zeros((4, 4), dtype="f4"))
    turntable.ROOT.mkdir(exist_ok=True)
    sheet = pg.Surface((w * count, h * count), pg.SRCALPHA)
    for name in bestiary.SKINS:
        actor = Bot(0, 0, 1, "boss" if name in GUARDS else name)
        if name in GUARDS:
            actor.variant = GUARDS.index(name)
        sheet.fill((0, 0, 0, 0))
        for col in range(count):
            for row in range(count):
                cell = photograph(actor, col, row, studio, canvas)
                sheet.blit(cell, (w * col, h * row))
        pg.image.save(sheet, turntable.filename(name))
        LOGGER.info("Rendered %s", name)


def main() -> None:
    """Require a real offscreen renderer to regenerate the bundled sheets."""
    logging.basicConfig(level=logging.INFO)
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pg.display.init()
    pg.display.set_mode((1, 1))
    try:
        context = world.device()
        if not context:
            raise RuntimeError("Baking needs a desktop GL 3.3 offscreen context")
        generate(context)
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
