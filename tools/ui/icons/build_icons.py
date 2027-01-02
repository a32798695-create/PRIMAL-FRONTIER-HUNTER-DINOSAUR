#!/usr/bin/env python3
"""Renders the vector icons to assets/icons/<name>.png (128 px, white on transparent) and a contact sheet.

Needs `pip install resvg-py`. Usage: tools/ui/icons/build_icons.py [contact_sheet.png]
"""
import io
import os
import sys

import resvg_py
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animals  # noqa: E402
import general  # noqa: E402
from draw import svg  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "icons")


def render(content: str, size: int) -> Image.Image:
    data = bytes(resvg_py.svg_to_bytes(svg_string=svg(content, size), skip_system_fonts=True))
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    # Solid white under transparent pixels, so that filtering and mip maps never darken an edge.
    white = Image.new("RGBA", image.size, (255, 255, 255, 0))
    white.putalpha(image.getchannel("A"))
    return white


def sheet(names: list, icons: dict, path: str, columns: int = 12) -> None:
    cell = 120
    rows = (len(names) + columns - 1) // columns
    board = Image.new("RGB", (columns * cell, rows * cell), (22, 30, 25))
    draw = ImageDraw.Draw(board)
    for i, name in enumerate(names):
        x, y = (i % columns) * cell, (i // columns) * cell
        big = render(icons[name], 76)
        small = render(icons[name], 28)
        board.paste((239, 230, 210), (x + 8, y + 8), big.getchannel("A"))
        board.paste((224, 162, 74), (x + 88, y + 34), small.getchannel("A"))
        draw.text((x + 6, y + 94), name[:19], fill=(150, 160, 145))
    board.save(path)


def main() -> None:
    icons = {**general.ICONS, **animals.ICONS}
    os.makedirs(OUT, exist_ok=True)
    for name, content in icons.items():
        # Two channels are enough for a white picture and halve its memory on the device.
        render(content, 128).convert("LA").save(os.path.join(OUT, name + ".png"), optimize=True)
    print(len(icons), "icons")
    if len(sys.argv) > 1:
        sheet(sorted(icons), icons, sys.argv[1])


if __name__ == "__main__":
    main()
