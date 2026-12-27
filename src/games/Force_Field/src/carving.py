"""Anatomy and equipment attached to the enemy rigs in both detail bands."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Pose

BRASS = 0xCCA053
CARBON = 0x182032
IVORY = 0xFFDBAC
RUBY = 0xA52741


def mask(
    head: Pose, kind: str, colors: tuple[int, int, int], time: float, far: bool
) -> None:
    """Distinct faces, helmets, spines and eye contours still read at range."""
    hide, plate, light = colors
    trooper = kind in {
        "minigunner",
        "sniper",
        "raider",
        "ninja",
        "Briar Engine",
        "cyber_demon",
    }
    if trooper:
        head.part(0, -0.019, 0.099, 0.16, 0.147, 0.063, plate, 1, -0.37)
        head.part(0, 0.096, 0.077, 0.165, 0.056, 0.018, CARBON, 1)
        head.part(0, 0.123, -0.065, 0.084, 0.027, 0.056, CARBON, 1, -0.28)
        for side in (-1, 1):
            head.part(0.14 * side, -0.02, -0.003, 0.031, 0.069, 0.083, plate, 2)
            head.part(0.116 * side, 0.088, -0.05, 0.038, 0.034, 0.07, hide, 1)
            if not far:
                head.part(
                    0.135 * side, 0.121, -0.032, 0.016, 0.007, 0.008, light, glow=0.8
                )
                for j in range(3):
                    head.part(
                        (0.024 + j * 0.021) * side,
                        0.15,
                        -0.06,
                        0.005,
                        0.007,
                        0.028,
                        BRASS,
                        1,
                    )
        if kind == "sniper":
            head.link((-0.15, 0.12, 0.03), (-0.15, 0.188, 0.03), 0.048, CARBON)
            head.part(-0.15, 0.19, 0.03, 0.036, 0.013, 0.036, light, glow=1)
            head.link((0.11, -0.08, 0.129), (0.16, -0.09, 0.32), 0.008, plate)
        if kind == "ninja":
            for i in range(2):
                head.link(
                    (0, -0.12, 0.04),
                    (
                        0.25 * math.cos(time + i),
                        -0.44,
                        -0.05 + 0.07 * math.sin(time + i),
                    ),
                    0.044,
                    RUBY,
                    -0.84,
                )
        return
    if kind in ("ghost", "The Veil", "manta"):
        crest = head.joint(0, -0.06, 0.075, pitch=0.54)
        crest.part(0, 0, 0.044, 0.137, 0.088, 0.139, plate, 2, -0.71)
        head.part(0, 0.151, 0.02, 0.014, 0.013, 0.046, light, glow=0.97)
    if kind in ("baby_zombie", "mutant_baby"):
        for i in (-1, 0, 1):
            head.link(
                (i * 0.028, 0, 0.119), (i * 0.051, -0.07, 0.21), 0.022, plate, -0.84
            )
        head.part(0, 0.17, -0.065, 0.055, 0.022, 0.046, light)
        head.part(0, 0.19, -0.065, 0.023, 0.021, 0.025, RUBY)
    for side in (-1, 1):
        h = head.joint(0.074 * side, 0.112, 0.046, roll=side * 0.34)
        h.part(0.007 * side, 0.024, 0, 0.072, 0.029, 0.019, plate, 1, -0.23)
        if not far:
            head.part(
                0.082 * side, 0.151, 0.012, 0.008, 0.007, 0.008, 0xFFFFFF, glow=0.64
            )
            head.part(0.116 * side, 0.09, -0.051, 0.037, 0.031, 0.054, hide)
            head.part(0.064 * side, 0.14, -0.093, 0.024, 0.029, 0.03, plate)
        if kind in ("dinosaur", "beast", "shardback"):
            head.link(
                (side * 0.101, -0.038, 0.058),
                (side * 0.214, -0.153, 0.146),
                0.048,
                hide,
                -0.81,
            )
            head.part(0.052 * side, 0.126, -0.045, 0.072, 0.061, 0.037, hide)
            head.part(0.043 * side, 0.18, -0.031, 0.015, 0.007, 0.008, CARBON)


def shell(
    body: Pose, kind: str, colors: tuple[int, int, int], width: float, far: bool
) -> None:
    """Layer shoulder plates, trim and legible high-contrast chest insignia."""
    hide, plate, light = colors
    low = kind in {"beast", "shardback", "dinosaur"}
    trooper = kind in {
        "minigunner",
        "sniper",
        "raider",
        "ninja",
        "Briar Engine",
        "cyber_demon",
    }
    for side in (-1, 1):
        if low:
            shoulder = body.joint(side * width * 0.84, 0.077, 0.249, roll=0.41 * side)
            shoulder.part(0, 0, 0, 0.122, 0.14, 0.068, plate, 1, -0.31)
            for i in range(2 if far else 4):
                spine = shoulder.joint(0.038, -0.064 * i + 0.11, 0.045, pitch=0.1 * i)
                spine.part(
                    0,
                    0,
                    0.048,
                    0.034,
                    0.038,
                    0.086,
                    IVORY if kind == "beast" else light,
                    2,
                    -0.88,
                    0.21,
                )
            if not far:
                for i in range(3):
                    body.part(
                        side * 0.243, -0.13 + i * 0.094, 0.136, 0.03, 0.044, 0.073, hide
                    )
                shoulder.part(
                    0.016, 0.133, 0.015, 0.083, 0.018, 0.012, light, 1, glow=0.53
                )
        elif trooper:
            shoulder = body.joint(side * width, 0.012, 0.284, roll=0.23 * side)
            shoulder.part(0, 0, 0, 0.093, 0.129, 0.08, plate, 1, -0.18)
            shoulder.part(0, 0.11, 0.01, 0.08, 0.028, 0.031, hide, 1)
            chest = body.joint(0.063 * side, 0.136, 0.204, roll=side * 0.31)
            chest.part(0.03 * side, 0.01, 0, 0.078, 0.035, 0.045, plate, 1, -0.22)
            chest.part(
                0.03 * side, 0.045, 0.025, 0.061, 0.005, 0.009, light, 1, glow=0.82
            )
            if not far:
                for i in range(3):
                    shoulder.part(
                        0.046 * side,
                        0.143,
                        0.03 - 0.024 * i,
                        0.021,
                        0.006,
                        0.006,
                        BRASS,
                        1,
                    )
                    body.part(
                        0.042 * side,
                        0.121,
                        0.123 - i * 0.044,
                        0.074,
                        0.017,
                        0.016,
                        CARBON,
                        1,
                    )
                body.part(0.074 * side, 0.092, -0.021, 0.044, 0.051, 0.064, plate, 1)
                body.part(0.074 * side, 0.139, -0.021, 0.024, 0.012, 0.013, BRASS, 1)
        elif kind not in ("manta", "The Veil", "ghost"):
            for i in range(2 if far else 4):
                rib = body.joint(
                    side * width * 0.62, 0.104, 0.147 - 0.041 * i, roll=0.31 * side
                )
                rib.part(0, 0, 0, width * 0.46, 0.018, 0.019, plate, 1)
            if kind in ("demon", "Kilnclaw", "boss"):
                body.link(
                    (side * 0.244, 0.022, 0.208),
                    (side * 0.376, 0.018, 0.352),
                    0.048,
                    hide,
                    -0.61,
                )
            if not far:
                for i in range(3):
                    body.part(
                        side * 0.082,
                        0.133,
                        0.112 - 0.033 * i,
                        0.024,
                        0.019,
                        0.007,
                        light,
                        1,
                        glow=0.4,
                    )
    if not far:
        body.part(0, 0.151, 0.172, 0.061, 0.022, 0.068, CARBON, 1, -0.26)
        body.part(0, 0.176, 0.186, 0.034, 0.014, 0.031, light, glow=1)
        body.part(0, 0.179, 0.187, 0.013, 0.017, 0.014, 0xFFFFFF, glow=0.47)
