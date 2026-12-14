# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller Windows one-file spec. TESSERACT_HOME is set by GitHub Actions."""
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

hiddenimports = []
for package in ("pyautogui", "pygetwindow", "pytesseract", "PIL"):
    try:
        hiddenimports += collect_submodules(package)
    except Exception:
        pass

# 将 Tesseract 主程序、依赖 DLL 和简体中文/英文语言包一起装入 EXE。
datas = []
tesseract_home = os.environ.get("TESSERACT_HOME", "")
if not tesseract_home:
    raise RuntimeError("TESSERACT_HOME 未设置，无法打包 OCR 引擎。")
tess_root = Path(tesseract_home)
if not (tess_root / "tesseract.exe").exists():
    raise RuntimeError(f"找不到 tesseract.exe：{tess_root}")
for file_path in tess_root.rglob("*"):
    if file_path.is_file():
        relative_parent = file_path.relative_to(tess_root).parent
        dest = Path("tesseract") / relative_parent
        datas.append((str(file_path), str(dest)))

analysis = Analysis(
    ["app.py"],
    pathex=[str(Path.cwd())],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "numpy", "scipy"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="KaipanlaCollector",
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
