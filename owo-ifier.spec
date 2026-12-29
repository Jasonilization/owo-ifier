# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['owo_tray.py'],
    pathex=[],
    binaries=[],
    datas=[('showcase/github-mark.png', 'showcase'), ('showcase/icon.png', 'showcase')],
    hiddenimports=[],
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
    [],
    exclude_binaries=True,
    name='owo-ifier',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['owo.icns'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='owo-ifier',
)
app = BUNDLE(
    coll,
    name='owo-ifier.app',
    icon='owo.icns',
    bundle_identifier='com.jasonilization.owo-ifier',
)
