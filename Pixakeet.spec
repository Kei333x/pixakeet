# -*- mode: python ; coding: utf-8 -*-
import re
from pathlib import Path

import pillow_heif
from PyInstaller.utils.hooks import collect_all, collect_data_files

# La libheif di pillow-heif porta con sé x265, che è GPL: nell'exe va quella compilata da tools\libheif.
HEIF = Path('vendor/libheif/libheif.dll')
HEIF_VERSION = re.search(r'libheif-([\d.]+)\.tar', Path('tools/libheif/sources.txt').read_text()).group(1)
if not HEIF.exists():
    raise SystemExit(r'Manca vendor\libheif\libheif.dll: esegui prima  pwsh tools\libheif\build.ps1  (serve Docker)')
if pillow_heif.libheif_version() != HEIF_VERSION:
    raise SystemExit(f'pillow-heif usa libheif {pillow_heif.libheif_version()}: aggiorna tools/libheif/sources.txt, ora {HEIF_VERSION}')

datas = [(f'assets/{p}', 'assets') for p in ('*.png', '*.ico')]
datas += [(name, '.') for name in ('LICENSE', 'BRAND.md', 'THIRD-PARTY-NOTICES.txt')]
binaries = []
hiddenimports = []
datas += collect_data_files('customtkinter')
tmp_ret = collect_all('pillow_heif')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('tkinterdnd2')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['Pixakeet.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PyInstaller', 'setuptools', 'pkg_resources', '_distutils_hack', 'altgraph', 'pefile', 'ordlookup', 'win32ctypes'],
    noarchive=False,
    optimize=0,
)


def wanted(entry):
    name = entry[0].replace('/', '\\')
    if re.match(r'lib(x265|de265|gcc_s|stdc\+\+|winpthread)[-_].*\.dll$', name) or name.endswith('.DS_Store'):
        return False
    if re.match(r'(setuptools|pillow_heif-.*dist-info)\\', name):
        return False
    return not re.match(r'tkinterdnd2\\tkdnd\\(?!win-x64\\)', name)


a.binaries = [(name, str(HEIF.resolve()) if re.match(r'libheif-\w+\.dll$', name) else source, kind)
              for name, source, kind in a.binaries if wanted((name, source, kind))]
a.datas = [entry for entry in a.datas if wanted(entry)]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Pixakeet',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\icon.ico'],
)

# Per l'installer: la stessa app già estratta, che si apre in 1,3 s invece di 2,1 (cartella dist/Pixakeet)
folder_exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='Pixakeet', upx=False, console=False, icon=['assets\\icon.ico'])
COLLECT(folder_exe, a.binaries, a.datas, upx=False, name='Pixakeet')
