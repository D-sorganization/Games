"""Title choices and the renderer capabilities actually available in a mission."""

from enum import Enum
from typing import Any


class Edition(Enum):
    BREACH = ("BREACH", "3D MODELS")
    CLASSIC = ("CLASSIC", "ORIGINAL")
    TERRAIN = ("TERRAIN CLASSIC", "SPRITES")

    def __init__(self, title: str, badge: str) -> None:
        self.title = title
        self.badge = badge

    def step(self, direction: int) -> "Edition":
        choices = tuple(Edition)
        return choices[(choices.index(self) + direction) % len(choices)]


def uses_models(raycaster: Any) -> bool:
    """GPU scenery alone does not imply a mesh pass for actors or equipment."""
    world = getattr(raycaster, "world", None)
    return bool(world and world.actors is not None and raycaster.land)
