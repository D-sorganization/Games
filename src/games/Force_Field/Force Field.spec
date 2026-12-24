# -*- mode: python ; coding: utf-8 -*-


import sys
from pathlib import Path

# Keep config, audio, intro and art beside the packaged game modules.
a = Analysis(
    ['force_field.py'],
    pathex=[str(Path(SPECPATH).resolve().parents[1])],
    binaries=[],
    datas=[(folder, f"games/Force_Field/{folder}") for folder in ("assets", "pics")] + [("force_field_icon.png", "games/Force_Field")],
    hiddenimports=['glcontext.egl', 'glcontext.x11'] if sys.platform.startswith('linux') else (['glcontext.wgl'] if sys.platform == 'win32' else ['glcontext.darwin']),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Force Field',
    icon='force_field_icon.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
