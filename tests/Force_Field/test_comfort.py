"""Check camera comfort, warning cues and settings in real SDL."""

import os
import subprocess
import sys
from pathlib import Path


def test_comfort_preferences_and_feedback(tmp_path: Path) -> None:
    subprocess.run(
        [sys.executable, "-c", SCENARIO],
        cwd=tmp_path,
        timeout=45,
        check=True,
        env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
    )


SCENARIO = """
from pathlib import Path
import pygame as pg
from games.Force_Field.src import wizard, breach_ui
from games.Force_Field.src.game import Game
from games.Force_Field.src.input_manager import InputManager
from games.shared.sound_manager_base import NullSoundManager
pg.init()
g = Game(NullSoundManager())
g.input_manager = prefs = InputManager("custom")
assert not prefs.reduced_motion
wizard.launch(g)
targets = [wizard.tool(i) for i in range(3)]
targets += [wizard.FOV, wizard.MOTION, wizard.PICKUP]
targets += [wizard.row(i) for i in range(len(prefs.bindings))]
for i,box in enumerate(targets):
    assert g.screen.get_rect().contains(box)
    assert not box.collidelistall(targets[:i])
for event in (pg.event.Event(pg.KEYDOWN,key=pg.K_m),
              pg.event.Event(pg.JOYBUTTONDOWN, button=8),
              pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=wizard.MOTION.center)):
    old=prefs.reduced_motion
    pg.event.post(event)
    wizard.handle(g)
    wizard.draw(g,g.screen)
    assert prefs.reduced_motion!=old
    assert InputManager("custom").reduced_motion==prefs.reduced_motion
wizard.choose(g,"melee")
pg.event.post(pg.event.Event(pg.KEYDOWN,key=pg.K_m))
wizard.handle(g)
assert prefs.bindings["melee"]==pg.K_m and prefs.reduced_motion
g.start_game()
p=g.player
p.bob_phase=1.6
g.screen_shake=14
offsets=g.renderer._compute_camera_offsets
assert offsets(g)==(0,0,0)
p.switch_weapon("boozer")
g.screen.fill("black")
breach_ui.viewmodel(g)
image=pg.image.tobytes(g.screen,"RGB")
g.screen.fill("black")
p.bob_phase=-1.6
p.sway_amount=0.5
breach_ui.viewmodel(g)
assert image==pg.image.tobytes(g.screen,"RGB")
gas=g.combat_system.gas
gas.flash=28
gas.dizzy=45
gas.pulse=4
g.screen.fill("black")
pg.draw.circle(g.screen,"white",(470,420),2)
gas.draw(g)
assert g.screen.get_at((476,425))[0] < 25
assert g.screen.get_at((0,0))[0] < 25
assert pg.surfarray.array3d(g.screen)[400:870,108:145,1].max()>140
from games.Force_Field.src import gameplay_runtime
g.portal={"x":p.x,"y":p.y}
assert gameplay_runtime.check_portal_completion(g)
assert g.exit_started is None
prefs.motion_file=Path("missing/path")
assert not prefs.set_motion(False)
assert not prefs.reduced_motion
assert abs(offsets(g)[0])>8
Path("custom.motion").write_bytes(bytes([255,254]))
assert not InputManager("custom").reduced_motion
pg.quit()
"""
