# Force Field

A Jasper Production

![Choose an edition](../../../docs/force-field/overdrive.png)

Use **Up / Down**, the D-pad or **Tab** to choose an edition. Press **Enter** or
**A** to open the briefing, or click an edition.

- **Breach** uses real-time 3D environments, characters and equipment on
  OpenGL 3.3 hardware. The software fallback keeps the Foundry and its two floors.
- **Classic** keeps the original flat arenas. Use **M** on the title screen
  to switch between animated enemy sprites and the original retro artwork.
- **Terrain Classic** combines illustrated hands, weapons, companions and
  crew with terrain. Choose **Stepped / CPU** for bridges and fissures.
  Press **Left** to reach **Foundry / CPU** for stairs, the crystal grotto,
  overhead catwalks, flowing falls and breakable orange crates without OpenGL.
  Choose **Foundry / GPU** for mesh scenery with sprite actors. If no graphics
  device is available this option falls back to Stepped. Press **M** for
  illustrated monsters or eight-way animated enemies.

All three editions use the same combat, lighting cues, weather, visor and
local radar. Open **Pause** to see your weapon and current bindings. In Solo
the left panel maps explored ground. In Squad it shows the team standings.
Watch the directional arcs around your aim point. Red points towards
incoming damage and cyan marks hits your field absorbed. Check the mission
report after each sector for your split, total time and kill count. Loading,
pauses and time spent choosing from the open weapon wheel are excluded.

All three editions share the campaign. The checkpoint stores the sector,
so you can choose a different edition before loading.

Click a crew portrait in the briefing or press C (right bumper on a controller)
to choose Dayna, Jasper, Jens, Dieter, William, Claire, Opa, Oma, Ezri or Zac.
In Squad, F1 through F10 take control in that order. T cycles the leader. V shows their walk cycles.
Press **S / LB** to deploy as a squad. In the briefing or pause menu, **O / right stick click** cycles orders.
**Seek and destroy** splits the crew across enemies. **Defence** holds the position where you resume.
**Regroup** brings everyone back to cover you as you move.
While paused, click a name, press **F1–F10** or cycle with **C / RB**. Resume when ready.
Ranks follow kills across sectors, including delayed shots. The function keys stay with each character.
Each runner keeps their own weapons, ammo, HP and lives. Enemies hunt visible runners.
If you fall, a teammate takes over. Move within 2.5 m with a clear line of sight and
press **Reload (R, keypad minus or X)** to revive a fallen teammate at 50 HP.
After 15 seconds they spend a spare life to return at full health. On their last life
they remain available for rescue until the team falls.

William waddles and calls out on kills, including delayed hits.
He starts with the Snot Rocket and Diaper Cannon. Toggle either in his briefing to
change his defaults. As a squadmate he alternates both when he has the pair.
Snot keeps monsters pinned through poison damage. Wait for the purple diamonds
to appear, then use alternate fire on the cannon to set off the diapers.

## Play on desktop

From the Games repository root, use Python 3.11 or 3.12 with a virtual environment.

```sh
python -m pip install -e .
python src/games/Force_Field/force_field.py
```

On Windows you can also open **Play Games.bat** and select Force Field.
Watch the intro or press Space to skip. Select an edition with the mouse or
arrow keys, then press Enter. Adjust the mission settings and press Enter again.

Click weapon slots or use Tab, arrows and Space to pack or remove gear.
**P** in the briefing cycles through Midway, Assault, All weapons and your
custom loadout. The inspection panel shows both actions for the selected weapon.
The first selection starts equipped, with a pistol for backup. Clear the maze
and defeat the guardian to open the cyan portal. Watch for the countdown to
each jump or duck. If the guardian loses sight of you, a landing beacon
and radar marker warn you before it moves. Follow the cyan line on the
radar to reach the open exit around obstacles.
Pick up gear to expand your arsenal. Losing a life respawns
you with brief protection. With no lives left, Space starts a fresh run.

**Boozer (B)** releases a cloud that lingers for six seconds. Move away before
it makes you dizzy. Right-click while you have field energy to light a match
and ignite the cloud. To start with Boozer and the Midway set, press **P**
three times from the initial briefing for **All weapons**, deploy and press **B**.

**Hive Launcher (H)** fires seeking bee drones. Hold fire for a stream of stings.
Right-click to lob a hive that bursts into nine drones when it lands or hits
a wall or enemy. The launch raises the field and requires shield energy.

## Default controls

Open **Controls** with **F2** at the briefing or select it while paused.
Use **M**, the left stick button or the **Reduced motion** setting to steady the
camera and hands, soften flashes, skip the exit flight and remove double
vision in toxic gas. This preference is saved with your controls. Combat, jumping, warning arrows and
damage are unchanged. Some light effects and animations remain.

In Controls, click the first-person FOV slider, press [ or ], or cycle with LB.
Choose 45° for a tighter view or up to 105° for wider vision. The default is 60°.
The shoulder camera stays at 60°. Aim higher to arc Slimer gel, snot or diapers over cover.
Aim down for a short lob.

| Action | Input |
| --- | --- |
| Move and aim | WASD and mouse, or arrows to look |
| Sprint and dash | Hold Shift to sprint. E or middle click dashes through crowds |
| Primary and secondary fire | Left and right mouse buttons |
| Cycle weapons | Mouse wheel, D-pad or tap Tab |
| Weapon wheel | Hold Tab or the mapped next-weapon control. Aim with the mouse or left stick, page with the wheel or D-pad, then release. Esc cancels. |
| Reload and zoom | R and Z |
| Shield | Hold X to shield at 55% walking speed. Release to recharge |
| Jump and crouch | Space and left Ctrl. On a pad use A and left stick click, with Y to shield |
| Melee and bomb | Q and F |
| Escape portal | G or mouse thumb button to warp. Press again within six seconds to return |
| View | V or click the view setting in setup or pause. Zoom returns to first person |
| Map and render quality | M and F11 |
| Pause and rebind | Esc, then Controls |

Try F11 if the frame rate dips. Movement, reloads and combat run on a fixed
60 Hz simulation with bounded catch-up. Save Level remembers the sector number.
Press L in setup to select it again from the same working directory. A new run
generates a fresh map.

When Dieter deploys, Pixel, Jarvis and Friday scout ahead. Look for amber
markers above nearby enemies. The cats can knock back smaller attackers
and regroup after a warp. They never block a shot or take damage.
At close range they spray monsters. Watch for **+50%** and focus fire for six seconds.
A mark also bypasses Shardback armour. Beware strafing mantas overhead.

## Midway weapons

Choose **Midway** in the briefing for all six. Each sector also features a
rotating Midway pickup in a reachable lane. These are the default keys.

| Key | Weapon | Primary | Secondary |
| --- | --- | --- | --- |
| `[` | Quackshot | Bank a rubber duck up to three times for 24 extra damage per bank | Launch a fan of five |
| `]` | Pizza Wheel | Cut through a line of enemies and hit them again on the way back | Throw three discs |
| `;` | Kettle Pop | Split a cob into eight kernels on impact | Burst early in the air |
| `'` | Bubble Bath | Trap a target for four seconds | Pop every active bubble for overlapping splash damage |
| `,` | Disco Fever | Plant a mirror ball that delivers six pulses behind clear sight lines | Drop one at your feet |
| `.` | Plunge Line | Pull an enemy toward you | Fire into cover and reel yourself in |

## Field tools

| Key | Weapon | Primary | Secondary |
| --- | --- | --- | --- |
| J | Slimer | Immobilize for five seconds | Ignite with flame or shoot the gel with a gun |
| K | C4 | Stick charges on walls or moving targets | Detonate planted charges |
| U | Backpack blower | Blast a crowd back | Propel yourself backward |
| I | Pole saw | Cut at extended reach | Sweep at close range |
| B | Boozer | Release a lingering toxic cloud | Strike a match to ignite the gas |
| N | Snot Rocket | Soak a group and pin it for six seconds | Fire three rockets in a fan |
| P | Diaper Cannon | Lob a diaper that releases a toxic spell on impact | Ignite your diaper clouds inside the field |
| L | Lightning Bottle | Zap one target | Call a shielded lightning storm within six metres of impact |
| Y | Band Crank | Snap a rubber band | Fan out nine bands at once |
| O | Flux Driver | Knock a target back | Pull a group towards you |
| C | Ice Prism | Freeze one enemy | Shatter nearby frozen enemies |

Gas hurts you too. Escape it or ignite it. The match and C4 detonator raise
your field automatically. If it needs to recharge, the charge or gas stays put.

## Build a standalone copy

Use a clean virtual environment with the game dependencies above. Build on
the OS where you want to play. From the repository root, run

```sh
python -m pip install pyinstaller
python -m PyInstaller "src/games/Force_Field/Force Field.spec"
```

Open **Force Field** in `dist` (**Force Field.exe** on Windows). The game
includes its own interpreter, artwork, sounds, intro, and campaign data.
Keep it in a writable folder so you can save your progress.

### 3D graphics

Breach uses ModernGL with OpenGL 3.3. The scene has a separate depth buffer
for characters and effects. Ultra renders the full 1280 × 720 scene on both CPU terrain and GPU paths. Both
can drop to half resolution after sustained slow frames. **F11** cycles
Ultra, High, Medium and Low. Cycling back to Ultra resets the automatic
adjustment. The HUD stays at native resolution. On Windows, use an OpenGL 3.3 driver with WGL support.
On Linux the renderer uses EGL. Set `FF_SOFTWARE=1` before launch to disable
the OpenGL context. The NumPy renderer is always available. For the optional
compiled scan converter, run these commands in the repository root with a
matching C compiler installed before packaging.

```sh
python -m pip install "Cython>=3,<4" setuptools
cythonize -i src/games/Force_Field/src/_spans.pyx
```

Set `FF_NUMPY=1` to exercise the reference implementation even when the
extension is present. The game ships pre-rendered enemy sheets. Maintainers
can regenerate them from the same articulated rigs with
`PYTHONPATH=src python -m games.Force_Field.bake_cast` on a GL 3.3 build host.
The bundled Barlow Semi Condensed and Rajdhani faces carry their SIL Open Font
Licenses in `assets/fonts`.

### The Foundry crossing

In Breach and either Foundry setting, follow the centre stripe through the cave or climb the blue stairs on either bank to cross above it. Step off the roof to drop back down. The escape rift remembers your floor. Orange cargo crates are cover until destroyed by shots, projectiles or a nearby C4 blast. Try sector 2 for lava and sector 3 for the glacial falls.

### Crew and equipment

Breach renders the ten crew members, cats, monsters, guardians and 29 weapons as articulated meshes on the GPU. Distant models use fewer triangles. Press V to see your character brace the weapon and move through the level. First-person hands and squadmates share the same weapon geometry. The CPU fallback uses sprites.
