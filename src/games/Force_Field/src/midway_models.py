"""Machined toy receivers and matching projectiles in the live depth pass."""

from __future__ import annotations

import math
from typing import Any

from .midway import Trick
from .models import Pose

# Body enamel, lamp colour, muzzle reach, chamber radius (metres).
STOCK = {
    "duck": (0xF4A414, 0x37EAFA, 0.42, 0.054),
    "pizza": (0xD33132, 0xFFCB65, 0.39, 0.049),
    "popcorn": (0xF7D99C, 0xFF9E37, 0.37, 0.055),
    "bubble": (0x1CA6AA, 0xEB82EF, 0.44, 0.032),
    "disco": (0x572681, 0xF838EF, 0.375, 0.052),
    "plunger": (0x22787F, 0xFFE264, 0.51, 0.038),
}
BLACK, BRASS, RED, WHITE = 0x17192A, 0xDC9041, 0xEC3633, 0xFFF5BC
GLASS = (0x76ECFA, 0x8973EB, 0xB8F5FF, 0xF3A1FF, 0x5DB7FA)


def _duck(root: Pose, wing: float = 0) -> None:
    gold = 0xFFBE0D
    root.part(0, 0, 0, 0.82, 1, 0.65, gold)
    root.part(0, 0.4, 0.72, 0.65, 0.61, 0.64, gold)
    root.part(0, 1.02, 0.55, 0.41, 0.41, 0.13, 0xFA5612)
    root.part(0, 0.98, 0.42, 0.34, 0.31, 0.07, 0xFA7612)
    for side in (-1, 1):
        flipper = root.joint(side * 0.7, 0.24, 0.09, pitch=wing)
        flipper.part(0, -0.34, 0, 0.19, 0.64, 0.36, 0xFF9D14)
        root.part(side * 0.42, 0.82, 0.83, 0.135, 0.11, 0.15, BLACK)
        root.part(side * 0.45, 0.91, 0.89, 0.056, 0.04, 0.051, WHITE, glow=1)


def _pizza(root: Pose) -> None:
    root.part(0, 0, 0, 1, 1, 0.13, 0xC36625, 2)
    root.part(0, 0, 0.095, 0.91, 0.91, 0.065, 0xFBB02A, 2)
    for i in range(8):
        angle = i * 2.4
        radius = math.sqrt(i) * 0.27
        x, y = math.cos(angle) * radius, math.sin(angle) * radius
        root.part(x, y, 0.16, 0.16, 0.16, 0.036, 0xBE291B, 2)
        root.part(x + 0.12, y, 0.164, 0.04, 0.06, 0.03, 0xFFED78)


def _kernel(root: Pose) -> None:
    root.part(0, 0, 0, 0.68, 0.68, 0.68, 0xE39825)
    for i in range(4):
        angle = i * math.pi / 2
        root.part(
            0.51 * math.sin(angle),
            0.51 * math.cos(angle),
            0.19 * (-1) ** i,
            0.59,
            0.59,
            0.62,
            WHITE,
        )


def _tub(root: Pose, beat: float) -> None:
    root.part(0, 0, 0, 0.066, 0.066, 0.055, RED, 2, taper=0.18)
    for i in range(9):
        bar = root.joint(0, 0, 0, yaw=math.tau * i / 9)
        bar.link((0, 0.054, -0.05), (0, 0.075, 0.05), 0.011, WHITE, shape=1)
    root.part(0, 0, 0.05, 0.081, 0.081, 0.006, WHITE, 2)
    for i in range(23):
        radius = math.sqrt(i) * 0.014
        x, y = radius * math.cos(i * 2.4), radius * math.sin(i * 2.4)
        root.part(
            x,
            y,
            0.09 - radius * 0.44 + 0.006 * math.sin(i + beat),
            0.018,
            0.019,
            0.018,
            WHITE if i % 3 else 0xFFCF75,
        )


def _bubble(root: Pose) -> None:
    root.part(0, 0, 0, 1, 1, 1, 0x48BEE9, glow=0.22)
    for i, color in enumerate(GLASS):
        height = (i - 2) * 0.29
        radius = math.sqrt(1 - height * height)
        root.part(0, 0, height, radius, radius, 0.034, color, 2, glow=0.33)
        angle = i * 2.4
        root.part(
            0.9 * math.sin(angle),
            0.9 * math.cos(angle),
            height,
            0.095,
            0.095,
            0.095,
            WHITE,
            glow=0.71,
        )


def _mirror(root: Pose) -> None:
    root.part(0, 0, 0, 0.97, 0.97, 0.97, BLACK)
    for row in range(-2, 3):
        for col in range(10):
            tile = root.joint(0, 0, 0, yaw=col * math.tau / 10, pitch=row * 0.49)
            tint = GLASS[(row * 3 + col) % len(GLASS)]
            tile.part(
                0,
                0.955,
                0,
                0.288 * math.cos(row * 0.49),
                0.043,
                0.226,
                tint,
                1,
                glow=0.28,
            )


def _cup(root: Pose) -> None:
    root.link((0, -1, 0), (0, 0, 0), 0.19, BRASS)
    root.link((0, -0.4, 0), (0, 0.4, 0), 0.56, RED, taper=0.71)
    root.link((0, 0.4, 0), (0, 0.55, 0), 1, RED)
    root.link((0, 0.54, 0), (0, 0.56, 0), 0.83, 0x8B201C)


def _winch(root: Pose, beat: float) -> None:
    spool = root.joint(0, 0.09, 0.093, roll=math.pi / 2, yaw=0, pitch=beat)
    for side in (-1, 1):
        spool.part(0, 0, side * 0.067, 0.056, 0.056, 0.009, BRASS, 2)
        spool.part(0, 0.039, side * 0.078, 0.009, 0.009, 0.015, RED, 2)
    for i in range(-5, 6):
        spool.part(0, 0, i * 0.011, 0.043, 0.043, 0.005, 0xEDBE75, 2)
    _cup(root.joint(0, 0.46, 0, scale=0.094))


def furniture(root: Pose, name: str, tick: int, kick: float) -> None:
    """Animate the moving mascot or feed above the trigger hand."""
    beat = tick * 0.08 + kick
    root.part(0, 0.117, 0.055, 0.059, 0.07, 0.015, BRASS, 1)
    for i in range(4):
        y = 0.20 + 0.046 * i
        bore = STOCK[name][3]
        root.link(
            (0, y, 0),
            (0, y + 0.019, 0),
            bore * 1.16,
            BRASS if i % 2 else STOCK[name][0],
        )
    if name == "plunger":
        _winch(root, beat)
    elif name == "duck":
        _duck(
            root.joint(
                0,
                0.116,
                0.105,
                yaw=2.53 + 0.28 * math.sin(beat),
                pitch=kick * 0.28,
                scale=0.063,
            )
        )
    elif name == "pizza":
        root.part(0, 0.095, 0.062, 0.118, 0.118, 0.018, BLACK, 2)
        _pizza(root.joint(0, 0.095, 0.092, yaw=beat, pitch=0.18, scale=0.106))
    elif name == "popcorn":
        _tub(root.joint(0, 0.115, 0.084), beat)
    elif name == "bubble":
        _bubble(root.joint(0, 0.088, 0.094, yaw=beat, scale=0.071))
        root.part(0, 0.085, 0.159, 0.04, 0.04, 0.009, RED, 2)
        for i in range(12):
            ring = root.joint(0, 0.44, 0, roll=math.tau * i / 12)
            ring.part(0.075, 0, 0, 0.009, 0.012, 0.021, RED, 1)
    else:
        _mirror(root.joint(0, 0.115, 0.112, yaw=beat, scale=0.071))
        for side in (-1, 1):
            x = side * 0.072
            root.part(x, 0.04, 0.04, 0.034, 0.028, 0.038, BLACK, 1)
            root.link((x, 0.01, 0.04), (x, 0.006, 0.04), 0.026, 0xE247EE, glow=0.52)
            root.part(x, 0.005, 0.04, 0.018, 0.011, 0.018, BLACK)


SHAPES = {
    "duck": _duck,
    "pizza": _pizza,
    "kernel": _kernel,
    "popcorn": _kernel,
    "bubble": _bubble,
    "plunger": _cup,
    "disco": _mirror,
}


def payload(root: Pose, shot: Trick) -> None:
    """Render each projectile around its actual simulated center."""
    spin = shot.age * 0.28
    if shot.weapon_type == "duck":
        # The bird looks back over a wing. Only the pose wobbles, leaving
        # collision, travel direction and bank damage on the simulated path.
        beat = shot.age * (0.46 + 0.06 * shot.banks) + shot.angle * 4
        turn = -2.21 + 0.18 * math.sin(beat * 0.55)
        bird = root.joint(
            0, 0, 0, yaw=turn, pitch=0.11 * math.sin(beat), roll=0.14 * math.cos(beat)
        )
        _duck(bird, 0.52 * math.sin(beat))
        return
    if shot.weapon_type in ("pizza", "disco"):
        root = root.joint(
            0, 0, 0, yaw=spin, pitch=0.32 if shot.weapon_type == "pizza" else 0
        )
    SHAPES[shot.weapon_type](root)


def rounds(cast: Any, game: Any) -> None:
    """Submit only live rounds to the instanced actor batches."""
    land = game.game_map.terrain
    for shot in game.projectiles:
        if not isinstance(shot, Trick) or not shot.alive:
            continue
        base = land.floor(shot.x, shot.y) + shot.z
        radius = shot.size * (0.54 if shot.planted else 0.32)
        pose = cast.actor(game.player, shot.x, shot.y, base, shot.angle, radius)
        if pose:
            payload(pose, shot)


def dog(g: Pose, beat: float) -> None:
    """Boozer rests across the carrier's arms, looking back at the player."""
    fur, caramel, mask = 0xC9864E, 0xA35C35, 0x36272A
    breath = 0.002 * math.sin(beat * 0.33)
    # His barrel is nearly as wide as it is long. The legs tuck beneath it.
    g.part(0, 0.143, -0.008, 0.138, 0.15, 0.113 + breath, fur)
    g.part(0, 0.08, 0.014, 0.142, 0.101, 0.109 + breath, caramel)
    g.part(0, 0.054, 0.013, 0.143, 0.091, 0.107 + breath, fur)
    g.part(0.009 * math.sin(beat), 0.281, 0.043, 0.025, 0.021, 0.023, caramel)
    for s in (-1, 1):
        for y in (0.047, 0.22):
            g.part(s * 0.094, y, -0.062, 0.047, 0.051, 0.062, fur)
            g.part(s * 0.094, y - 0.014, -0.108, 0.038, 0.044, 0.028, 0xE0A163)
            g.part(s * 0.094, y - 0.042, -0.114, 0.022, 0.017, 0.014, mask)
    head = g.joint(0, 0.003, 0.044 + breath, roll=0.081 * math.sin(beat * 0.65))
    head.part(0, 0, 0, 0.132, 0.091, 0.096, fur)
    head.part(0, -0.071, -0.022, 0.087, 0.041, 0.061, mask)
    blink = 1.0 - 0.92 * max(0.0, math.sin(beat * 0.28)) ** 360
    for s in (-1, 1):
        ear = head.joint(s * 0.093, 0, 0.073, roll=s * (0.37 + 0.065 * math.sin(beat)))
        ear.part(0, 0, 0, 0.046, 0.024, 0.063, mask)
        ear.part(0, -0.016, 0, 0.032, 0.014, 0.046, 0x965854)
        head.part(s * 0.064, -0.05, 0.014, 0.05, 0.042, 0.05, 0x694030)
        head.part(s * 0.06, -0.087, 0.012, 0.024, 0.014, 0.025 * blink, 0x211715)
        head.part(s * 0.06, -0.098, 0.012, 0.018, 0.008, 0.019 * blink, 0x120F16)
        if blink > 0.5:
            head.part(
                s * 0.06 - 0.006, -0.105, 0.021, 0.006, 0.004, 0.006, 0xC5CFE2, glow=1
            )
        head.part(s * 0.036, -0.096, -0.026, 0.047, 0.033, 0.031, 0x483333)
        brow = head.joint(s * 0.051, -0.068, 0.054, roll=0.33 * s)
        brow.part(0, 0, 0, 0.048, 0.013, 0.011, caramel)
    head.part(0, -0.124, -0.008, 0.035, 0.021, 0.021, 0x1A1317)
    head.part(0, -0.11, -0.063, 0.023, 0.015, 0.022 + 0.006 * math.sin(beat), 0xFF8494)
