# PyInstaller build specification for Voltmaze.
# Build with:  make package   (or: pyinstaller voltmaze.spec)
# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ["pac-man.py"],
    pathex=["."],
    hiddenimports=["amazeing_placeholder"],
    datas=[],
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="voltmaze",
    console=True,
)
coll = COLLECT(exe, a.binaries, a.datas, name="voltmaze")
