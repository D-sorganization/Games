import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch

from games.Force_Field.src.game import Game
from games.Force_Field.src.player import Player


def test_checkpoint_survives_interrupted_replace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    g = Game.__new__(Game)
    g.add_message = Mock()
    slot = Path("force_field_level.txt")
    g.level = 7
    g.save_game()
    assert json.loads(slot.read_text()) == {"version": 1, "level": 7}
    with patch("os.replace", side_effect=OSError):
        g.level = 8
        g.save_game()
    assert g.load_checkpoint() and g.selected_start_level == 7
    assert list(tmp_path.iterdir()) == [slot.resolve()]
    for data in ("", "{", "null", "true", "0", "1000", '{"version":2,"level":1}', "[]"):
        slot.write_text(data)
        assert not g.load_checkpoint() and g.selected_start_level == 7
    slot.write_text("4")
    assert g.load_checkpoint() and g.selected_start_level == 4


def test_damage_feedback():
    p = Player(3, 3, 0)
    p.invincible = False
    p.impact_sound = Mock()
    p.arm_field()
    p.take_damage(9)
    assert p.absorb_ticks and not p.damage_flash_timer and p.health == 100
    p.impact_sound.assert_called_once_with("field_hit")
    p.shield_active = False
    p.take_damage(9)
    assert p.damage_flash_timer and not p.absorb_ticks and p.health == 91
    p.impact_sound.assert_called_with("oww")


def test_silent_boot_and_mission_flow(tmp_path):
    root = Path(__file__).resolve().parents[2]
    env = dict(
        os.environ,
        PYTHONPATH=str(root / "src"),
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="no-such-device",
    )
    app = os.environ.get("FF_PACKAGE")
    command = (
        [str(Path(app).resolve())]
        if app
        else [sys.executable, "-m", "games.Force_Field.force_field"]
    )
    result = subprocess.run(
        [*command, "--smoke-test"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert b"Breach, Classic and Terrain Classic passed" in result.stdout
    assert result.stdout.count(b"Midway preset and weapon wheel passed") == 3


def test_pause_has_only_one_focused_action():
    from unittest.mock import MagicMock

    from games.Force_Field.src import ui_overlay_views as view

    rect = MagicMock()
    rect.collidepoint.return_value = True
    with (
        patch.object(view, "pause_rect", return_value=rect),
        patch.object(view, "font"),
        patch.object(view.pygame, "draw") as draw,
    ):
        view._draw_pause_menu_items(Mock(), 1)
    assert sum(call.args[1] == view.ICE for call in draw.rect.call_args_list) == 1
