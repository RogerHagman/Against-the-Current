"""Put a detailed painting onto the game's 3-pixel grid, for a wide port scene.

    python tools/paint_scene.py painting.png assets/scenes/shipyard-north.png 300 298

The painting is cropped about its middle to the scene's shape, shrunk to one pixel per grid cell, sharpened a
touch, and held to 256 colours of its own without dithering. The game draws it three times larger with no
smoothing, so it sits on the same grid as everything else. Needs Pillow, which only this tool uses.
"""
import sys

from PIL import Image, ImageEnhance, ImageFilter

COLOURS = 256


def paint(source, width, height):
    image = Image.open(source).convert("RGB")
    across, down = image.size
    if across / down > width / height:  # too wide: take the middle
        crop = round(down * width / height)
        image = image.crop(((across - crop) // 2, 0, (across - crop) // 2 + crop, down))
    else:  # too tall: keep the bottom, where the quay and the work are
        crop = round(across * height / width)
        image = image.crop((0, down - crop, across, down))
    small = image.resize((width, height), Image.LANCZOS)
    small = small.filter(ImageFilter.UnsharpMask(radius=1.2, percent=120, threshold=2))
    small = ImageEnhance.Contrast(small).enhance(1.08)
    return small.quantize(colors=COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")


if __name__ == "__main__":
    source, target, width, height = sys.argv[1:5]
    paint(source, int(width), int(height)).save(target, optimize=True)
