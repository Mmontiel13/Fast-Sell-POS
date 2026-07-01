# -*- mode: python ; coding: utf-8 -*-
# Build: pyinstaller build.spec
# Genera dist/FastSalePOS/FastSalePOS.exe (modo onedir: arranque más rápido
# que onefile y más fácil de empaquetar con Inno Setup).

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets', 'assets'),  # logos, íconos, fondos, style.qss
        ('version.py', '.'),
    ],
    hiddenimports=[
        'PyQt5.QtSvg',
        'PyQt5.QtChart',
        'reportlab.graphics.barcode',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='FastSalePOS',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # sin consola; usar True solo para depurar
    icon='assets/app_icon.ico',  # debe existir antes de compilar (ver README de build)
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='FastSalePOS',
)
