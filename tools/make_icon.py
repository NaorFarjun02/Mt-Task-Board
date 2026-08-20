"""Draw the application icon and pack it as a multi-resolution .ico.

The motif is the artboard's own thumbnail: three board columns on paper, capped
with the magenta, cyan and ink plates. Regenerate with:
    python tools/make_icon.py
"""
from __future__ import annotations

import pathlib
import struct
import sys

from PySide6.QtCore import QBuffer, QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
SIZES = (16, 32, 48, 64, 128, 256)

PAPER = "#f3f2f2"
SURFACE = "#eae9e9"
PLATES = ("#aa0b56", "#0088b0", "#201e1d")


def render(size: int) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(PAPER))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    painter.setPen(Qt.PenStyle.NoPen)

    unit = size / 32.0
    margin = 3 * unit
    gap = 1.5 * unit
    column_width = (size - margin * 2 - gap * 2) / 3
    top = 6 * unit
    height = size - top - margin
    cap = max(1.0, 2 * unit)

    for index, plate in enumerate(PLATES):
        left = margin + index * (column_width + gap)
        painter.setBrush(QColor(SURFACE))
        painter.drawRect(QRectF(left, top, column_width, height))
        colour = QColor(plate)
        if index == 2:
            colour.setAlphaF(0.45)
        painter.setBrush(colour)
        painter.drawRect(QRectF(left, top, column_width, cap))

    # the masthead rule above the columns
    painter.setBrush(QColor("#201e1d"))
    painter.drawRect(QRectF(margin, margin + unit, size - margin * 2 - column_width - gap, 1.6 * unit))
    painter.end()
    return pixmap


def png_bytes(pixmap: QPixmap) -> bytes:
    store = QByteArray()  # must outlive the buffer that writes into it
    buffer = QBuffer(store)
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    pixmap.save(buffer, "PNG")
    buffer.close()
    return bytes(store)


def pack_ico(images: dict[int, bytes], target: pathlib.Path) -> None:
    """ICO container with a PNG payload per size (supported since Vista)."""
    count = len(images)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    entries, payloads = b"", b""
    for size, data in sorted(images.items()):
        dimension = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dimension, dimension, 0, 0, 1, 32, len(data), offset)
        payloads += data
        offset += len(data)
    target.write_bytes(header + entries + payloads)


def main() -> int:
    images = {size: png_bytes(render(size)) for size in SIZES}
    pack_ico(images, ASSETS / "icon.ico")
    render(256).save(str(ASSETS / "icon.png"))
    print(f"icon.ico  {len(SIZES)} sizes  {(ASSETS / 'icon.ico').stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    # QPixmap needs a live QApplication; keeping it at module scope avoids a
    # teardown crash while pixmaps are still alive.
    APP = QApplication(sys.argv[:1])
    raise SystemExit(main())
