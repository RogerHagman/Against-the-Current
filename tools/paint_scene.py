"""Put a detailed painting onto the game's 3-pixel grid, for a port scene.

    python tools/paint_scene.py painting.png assets/scenes/shipyard-north.png 140 192
    python tools/paint_scene.py --pixel-art art.png assets/scenes/market-south-pixels.png 140 192
    python tools/paint_scene.py --full art.png assets/scenes/market-south-poor.png 420 576

The painting is cropped about its middle to the scene's shape, shrunk to one pixel per grid cell, sharpened a
touch, and held to 256 colours of its own without dithering. The game draws it three times larger with no
smoothing, so it sits on the same grid as everything else. Needs Pillow, which only this tool uses.

--pixel-art is for art already drawn as pixels at about the scene's size: each grid cell takes the colour
most of it already is, so the colours stay exactly as drawn, as rich as they were, with no blending,
sharpening, contrast or palette.

--full keeps a picture's own quality: it is cropped and shrunk smoothly to the scene's full screen size
(420 by 576), every colour kept, and the game draws it as it is.
"""
from collections import Counter
import sys

from PIL import Image, ImageEnhance, ImageFilter

COLOURS = 256


def crop(image, width, height):
    """The middle of a picture too wide for the scene's shape, or the foot of one too tall."""
    across, down = image.size
    if across / down > width / height:  # too wide: take the middle
        crop = round(down * width / height)
        image = image.crop(((across - crop) // 2, 0, (across - crop) // 2 + crop, down))
    else:  # too tall: keep the bottom, where the quay and the work are
        crop = round(across * height / width)
        image = image.crop((0, down - crop, across, down))
    return image


def paint(source, width, height):
    image = crop(Image.open(source).convert("RGB"), width, height)
    small = image.resize((width, height), Image.LANCZOS)
    small = small.filter(ImageFilter.UnsharpMask(radius=1.2, percent=120, threshold=2))
    small = ImageEnhance.Contrast(small).enhance(1.08)
    return small.quantize(colors=COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")


def pixel_art(source, width, height):
    image = crop(Image.open(source).convert("RGB"), width, height)
    cell_w, cell_h = image.width / width, image.height / height
    pixels = image.load()
    small = Image.new("RGB", (width, height))
    for y in range(height):
        for x in range(width):
            x0, y0 = int(x * cell_w), int(y * cell_h)
            x1, y1 = max(x0 + 1, int((x + 1) * cell_w)), max(y0 + 1, int((y + 1) * cell_h))
            inner = [pixels[i, j] for i in range(x0 + (x1 - x0 > 2), x1 - (x1 - x0 > 2))
                     for j in range(y0 + (y1 - y0 > 2), y1 - (y1 - y0 > 2))]  # away from the cell's edges
            small.putpixel((x, y), Counter(inner).most_common(1)[0][0])
    return small


def full(source, width, height):
    return crop(Image.open(source).convert("RGB"), width, height).resize((width, height), Image.LANCZOS)


if __name__ == "__main__":
    args = sys.argv[1:]
    how = full if "--full" in args else pixel_art if "--pixel-art" in args else paint
    source, target, width, height = [arg for arg in args if not arg.startswith("--")][:4]
    how(source, int(width), int(height)).save(target, optimize=True)
