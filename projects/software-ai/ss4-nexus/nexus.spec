# -*- mode: python ; coding: utf-8 -*-
import sys
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

block_cipher = None

hidden_imports = [
    'PySide6',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'psutil',
    'cryptography',
    'PIL',
    'qrcode',
    'pypdf',
    'requests',
    'src.core.constants',
    'src.core.database',
    'src.core.settings_manager',
    'src.core.logger',
    'src.ui.theme',
    'src.ui.splash',
    'src.ui.main_window',
    'src.ui.components.sidebar',
    'src.ui.components.topbar',
    'src.departments.nexus_core',
    'src.departments.pulse',
    'src.departments.sentinel',
    'src.departments.devforge',
    'src.departments.file_command',
    'src.departments.spacevision',
    'src.departments.archive',
    'src.departments.automata',
    'src.departments.flow',
    'src.departments.netwatch',
    'src.departments.clipboard_x',
    'src.departments.screenlab',
    'src.departments.media_hub',
    'src.departments.pdf_studio',
    'src.departments.text_lab',
    'src.departments.system_care',
    'src.departments.password_vault',
    'src.departments.data_lab',
    'src.departments.game_center',
    'src.departments.nexus_settings',
]

try:
    hidden_imports += collect_submodules('src')
except Exception:
    pass

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('assets', 'assets'),
    ],
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'unittest'],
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
    name='SS4_NEXUS',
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
    icon='assets/icon.ico'
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SS4_NEXUS',
)
