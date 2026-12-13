"""Roger's painted pictures of the trade goods and provisions (assets/goods, 256 pixels square with alpha), and
of each port's special good (assets/goods/specials, by the port's name in plain letters: malaga for Málaga).

They stand in for the drawn hold icons wherever a good is shown: small (ICON) in the hold, the sidebar and the
ledger, larger (LARGE) in the market's rows. A port's special is shown with its own picture at that port's
market once it is brought out, under the icon name special_icon(port).
"""
import unicodedata
from pathlib import Path

import pygame

ART = Path(__file__).parent / "assets" / "goods"
ICON = 30  # the size of the drawn icons they replace
LARGE = 50


def special_icon(port):
    return f"special:{port}"


def slug(port):
    return unicodedata.normalize("NFKD", port).encode("ascii", "ignore").decode().lower()


def sized(image, side):
    """Shrunk in halves first, so the fine lines of the painting survive."""
    while image.get_width() > side * 2:
        image = pygame.transform.smoothscale(image, (image.get_width() // 2, image.get_height() // 2))
    return pygame.transform.smoothscale(image, (side, side))


def path(icon):
    """The painting behind an icon name: a good's icon, or a port's special_icon()."""
    from market import GOODS
    if icon.startswith("special:"):
        return ART / "specials" / f"{slug(icon.split(':', 1)[1])}.png"
    return next((ART / f"{product.key}.png" for product in GOODS.values() if product.icon == icon), ART / "-")


PICTURES = {}


def picture(icon, side):
    """A good's painting at any size, kept once made; None when it has none."""
    if (icon, side) not in PICTURES:
        found = path(icon)
        PICTURES[icon, side] = sized(pygame.image.load(found), side) if found.is_file() else None
    return PICTURES[icon, side]


def install(icons, large):
    """Put the pictures in the desk's icons (small) and large icons, by icon name."""
    from market import GOODS, SPECIALS
    pictures = {product.icon: ART / f"{product.key}.png" for product in GOODS.values()
                if (ART / f"{product.key}.png").is_file()}  # a good with a stand-in icon keeps the other's picture
    pictures.update({special_icon(port): ART / "specials" / f"{slug(port)}.png" for port in SPECIALS})
    for name in list(icons):  # the chandler's stores and other icons with a painting of their own name
        if name not in pictures and (ART / f"{name}.png").is_file():
            pictures[name] = ART / f"{name}.png"
    for name, path in pictures.items():
        if path.is_file():
            image = pygame.image.load(path)
            icons[name], large[name] = sized(image, ICON), sized(image, LARGE)


JOBS = Path(__file__).parent / "assets" / "jobs"


def install_jobs(icons, large):
    """Roger's paintings for the jobs that carry no ware (assets/jobs/envoy.png, rescue.png), under the job's
    kind as its icon name; freight and guild orders show their ware's painting instead."""
    from contracts import ICONS
    for kind, fallback in ICONS.items():
        path = JOBS / f"{kind}.png"
        if path.is_file():
            image = pygame.image.load(path)
            icons[kind], large[kind] = sized(image, ICON), sized(image, LARGE)
        elif fallback in icons:
            icons[kind] = icons[fallback]
            if fallback in large:
                large[kind] = large[fallback]
