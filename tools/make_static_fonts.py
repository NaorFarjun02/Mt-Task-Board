"""Instance the Frank Ruhl Libre variable font into static weights.

Qt 6 does not instantiate this variable TTF — it registers the family but
silently falls back for every glyph — so the app ships pinned static cuts
instead. Regenerate with:  python tools/make_static_fonts.py
"""
import pathlib
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
SOURCE = ASSETS / "FrankRuhlLibre[wght].ttf"
WEIGHTS = {"Regular": 400, "Bold": 700}


def main() -> None:
    for style, weight in WEIGHTS.items():
        font = TTFont(SOURCE)
        instancer.instantiateVariableFont(font, {"wght": weight}, updateFontNames=True, inplace=True)
        out = ASSETS / f"FrankRuhlLibre-{style}.ttf"
        font.save(out)
        print(f"{out.name:32} weight={weight:<4} {out.stat().st_size:>7,} bytes")


if __name__ == "__main__":
    main()
