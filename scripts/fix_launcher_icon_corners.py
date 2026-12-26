#!/usr/bin/env python3
"""Make the four custom launcher artworks safe on Android splash/launcher surfaces.

The artwork already has a rounded-square silhouette, but its outside corner pixels
were opaque dark colours. Apply an antialiased alpha mask without cropping,
rescaling, or changing the RGB artwork.
"""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ASSET_DIR = Path("launcher-icons")
ASSETS = (
    "lion-nordic-dark-192.webp",
    "lion-nordic-white-192.webp",
    "lion-nordic-orange-192.webp",
    "lion-nordic-brush-192.webp",
)
SIZE = 192
CORNER_RADIUS = 20
SUPERSAMPLE = 4


def make_mask(width: int, height: int) -> Image.Image:
    scale = SUPERSAMPLE
    mask = Image.new("L", (width * scale, height * scale), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle(
        (0, 0, width * scale - 1, height * scale - 1),
        radius=CORNER_RADIUS * scale,
        fill=255,
    )
    return mask.resize((width, height), Image.Resampling.LANCZOS)


def main() -> None:
    for filename in ASSETS:
        path = ASSET_DIR / filename
        if not path.is_file():
            raise SystemExit(f"Required launcher icon is missing: {path}")

        with Image.open(path) as source:
            image = source.convert("RGBA")

        if image.size != (SIZE, SIZE):
            raise SystemExit(f"{filename}: expected {SIZE}x{SIZE}, got {image.size}")

        mask = make_mask(*image.size)
        image.putalpha(ImageChops.multiply(image.getchannel("A"), mask))
        image.save(path, format="WEBP", lossless=True, quality=100, method=6)

        with Image.open(path) as check:
            rgba = check.convert("RGBA")
            alpha = rgba.getchannel("A")
            corners = (
                alpha.getpixel((0, 0)),
                alpha.getpixel((SIZE - 1, 0)),
                alpha.getpixel((0, SIZE - 1)),
                alpha.getpixel((SIZE - 1, SIZE - 1)),
            )
            if any(value != 0 for value in corners):
                raise SystemExit(f"{filename}: opaque corner pixels remain: {corners}")
            if alpha.getpixel((SIZE // 2, 0)) != 255 or alpha.getpixel((0, SIZE // 2)) != 255:
                raise SystemExit(f"{filename}: rounded mask removed part of a straight icon edge")
            if alpha.getpixel((SIZE // 2, SIZE // 2)) != 255:
                raise SystemExit(f"{filename}: icon centre became transparent")

        print(f"Transparent rounded corners verified: {filename} (192x192, lossless WebP)")


if __name__ == "__main__":
    main()
