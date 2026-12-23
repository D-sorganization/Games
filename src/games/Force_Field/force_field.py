#!/usr/bin/env python3
"""
First-Person Shooter Game
Refactored into modules.
"""

import sys
from pathlib import Path

# The launcher runs this script from its own directory on a clean checkout.
if not __package__ and not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from games.shared.game_launcher import run_game


def main() -> None:
    """Entry point of the FPS Shooter application."""
    from games.Force_Field.src.game import Game

    if "--smoke-test" in sys.argv:
        from games.Force_Field.src.smoke import smoke

        smoke()
        return
    run_game(Game, __file__, center_window=True, use_frozen_path=True)


if __name__ == "__main__":
    main()
