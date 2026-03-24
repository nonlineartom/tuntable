# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for macOS .app bundle
# Build with: pyinstaller build/relathed_mac.spec

import os
import sys
from PyInstaller.utils.hooks import collect_dynamic_libs

block_cipher = None
project_root = os.path.abspath(os.path.join(SPECPATH, '..'))

# Collect onnxruntime native libs that PyInstaller misses
ort_binaries = collect_dynamic_libs('onnxruntime')

a = Analysis(
    [os.path.join(project_root, 'main.py')],
    pathex=[project_root],
    binaries=ort_binaries,
    datas=[
        (os.path.join(project_root, 'templates'), 'templates'),
    ],
    hiddenimports=[
        'PIL', 'PIL._tkinter_finder', 'static_ffmpeg',
        'rembg', 'onnxruntime', 'cv2', 'numpy',
        'onnxruntime.capi._pybind_state',
        'onnxruntime.capi.onnxruntime_pybind11_state',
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
    name='Relathed',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=True,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Relathed',
)

app = BUNDLE(
    coll,
    name='Relathed.app',
    bundle_identifier='com.relathed.viewer',
    info_plist={
        'CFBundleShortVersionString': '1.0.0',
        'NSHighResolutionCapable': True,
    },
)
