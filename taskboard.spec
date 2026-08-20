# PyInstaller build definition. Run with:  pyinstaller taskboard.spec
# The fonts and icon must travel inside the bundle — app/paths.asset() reads
# them back out of sys._MEIPASS when frozen.
block_cipher = None

analysis = Analysis(
    ["run.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("assets/FrankRuhlLibre-Regular.ttf", "assets"),
        ("assets/FrankRuhlLibre-Bold.ttf", "assets"),
        ("assets/OFL.txt", "assets"),
        ("assets/icon.ico", "assets"),
    ],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtNetwork"],
    cipher=block_cipher,
)

pyz = PYZ(analysis.pure, analysis.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.zipfiles,
    analysis.datas,
    name="MtTaskBoard",
    debug=False,
    strip=False,
    upx=False,
    console=False,          # no console window behind the GUI
    icon="assets/icon.ico",
)
