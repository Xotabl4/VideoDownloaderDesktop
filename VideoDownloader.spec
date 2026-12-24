# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:/Users/Xotabl4/Desktop/VideoDownloaderDesktop/run.py'],
    pathex=['C:/Users/Xotabl4/Desktop/VideoDownloaderDesktop'],
    binaries=[],
    datas=[('C:/Users/Xotabl4/Desktop/VideoDownloaderDesktop/icon.png', '.')],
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
    a.binaries,
    a.datas,
    [],
    name='VideoDownloader',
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
    icon=['C:/Users/Xotabl4/Desktop/VideoDownloaderDesktop/icon.ico'],
)
