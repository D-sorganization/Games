# Force Field

A Jasper Production

![Choose an edition](../../../docs/force-field/newed-1280.png)

Use **Up / Down**, the D-pad or **Tab** to choose an edition. Press **Enter** or
**A** to open the briefing, or click an edition.

- **Breach** uses 3D scenery and animated models on supported hardware.
- **Classic** keeps the original flat arenas, retro weapons and status bars.
- **Terrain Classic** restores the illustrated crew, monsters, cats and weapons.
  It starts with **Stepped / CPU** terrain, including bridges and drops into
  water, lava or space. No OpenGL context is needed. With Terrain Classic
  highlighted, press **Left / Right** or click **Scenery** to switch to
  **3D / GPU** for caves, galleries, waterfalls and breakable cover with
  the same illustrations. If OpenGL is unavailable, stepped terrain takes over.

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
The first selection starts equipped, with a pistol for backup. Clear the maze
and defeat the guardian to open the cyan portal. Watch for jump and duck cues.
Pick up gear to expand your arsenal. Losing a life respawns
you with brief protection. With no lives left, Space starts a fresh run.

**Hive Launcher (H)** fires seeking bee drones. Hold fire for a stream of stings.
Right-click to lob a hive that bursts into nine drones when it lands or hits
a wall or enemy. The launch raises the field and requires shield energy.

## Default controls

In Controls, click the first-person FOV slider, press [ or ], or cycle with LB.
Choose 45° for a tighter view or up to 105° for wider vision. The default is 60°.
The shoulder camera stays at 60°. Aim higher to arc Slimer gel, snot or diapers over cover.
Aim down for a short lob.

| Action | Input |
| --- | --- |
| Move and aim | WASD and mouse, or arrows to look |
| Sprint and dash | Hold Shift to sprint. E or middle click dashes through crowds |
| Primary and secondary fire | Left and right mouse buttons |
| Switch weapons | Mouse wheel, D-pad, Tab or weapon shortcuts |
| Reload and zoom | R and Z |
| Shield | Hold X. Release to recharge |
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
for characters and effects. The world drops to half resolution after sustained
slow frames. F9 cycles quality. The HUD stays at native resolution. On Windows, use an OpenGL 3.3 driver with WGL support.
On Linux the renderer uses EGL. Set `FF_SOFTWARE=1` before launch to use
the earlier CPU terrain renderer. Classic always uses its original renderer.

### The Foundry crossing

On the GPU path, follow the centre stripe through the cave or climb the blue stairs on either bank to cross above it. Step off the roof to drop back down. The escape rift remembers your floor. Orange cargo crates are cover until destroyed by shots, projectiles or a nearby C4 blast. Try sector 2 for lava and sector 3 for the glacial falls.

### Crew and equipment

Breach renders the ten crew members, cats, monsters, guardians and 23 weapons as articulated meshes on the GPU. Distant models use fewer triangles. Press V to see your character brace the weapon and move through the level. First-person hands and squadmates share the same weapon geometry. The CPU fallback uses sprites.
