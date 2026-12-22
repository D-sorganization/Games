"""Keep desktop builds independent of the source checkout."""

import runpy
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

from games.Force_Field.src import breach
from games.Force_Field.src.ui_renderer import UIRenderer

SOURCE = Path(__file__).resolve().parents[2] / "src"
GAME = SOURCE / "games" / "Force_Field"


def test_build_includes_campaign_data_and_source_root() -> None:
    analysis = MagicMock()
    runpy.run_path(
        str(GAME / "Force Field.spec"),
        init_globals={
            "Analysis": analysis,
            "PYZ": MagicMock(),
            "EXE": MagicMock(),
            "SPECPATH": str(GAME),
        },
    )
    options = analysis.call_args.kwargs
    assert str(SOURCE) in options["pathex"]
    for folder in ("assets", "pics"):
        assert (folder, f"games/Force_Field/{folder}") in options["datas"]


def test_frozen_assets_follow_package_like_config_and_audio(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    renderer = UIRenderer.__new__(UIRenderer)
    assert renderer._get_base_dir() == GAME
    with patch.object(breach.pg.image, "load") as load:
        breach.art.__wrapped__("cover")
        load.assert_called_once_with(GAME / "assets" / "breach" / "cover.png")
