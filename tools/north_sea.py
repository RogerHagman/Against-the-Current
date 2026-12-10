"""The North Sea section: Scotland's east coast from the Forth to the Pentland Firth, Orkney and
Shetland, and the Norwegian coast from Lindesnes to Stad.

It lies directly north of the Narrow Seas, sharing the 55.6 N line, and its east edge just overlaps
the Baltic's west edge (6.26-6.7 E), where both trace the same south Norwegian coast. The west edge
cuts Scotland's west coast and the Hebrides at 6.5 W, as the Narrow Seas' does. Bergen's islands and
skerries are left as coast; a channel is carved in to its wharf, and up the Forth to Leith.
"""
from europe import Section, box

SCOTLAND = [
    (-1.6, 55.3), (-1.75, 55.62), (-2.0, 55.77), (-2.13, 55.9), (-2.52, 56.0), (-2.85, 56.05), (-3.2, 55.97),
    (-3.6, 56.0), (-3.75, 56.05), (-3.6, 56.06), (-3.3, 56.06), (-3.15, 56.11), (-2.8, 56.2), (-2.6, 56.27),
    (-2.8, 56.36), (-2.95, 56.44), (-3.15, 56.4), (-3.1, 56.47), (-2.95, 56.47), (-2.7, 56.5), (-2.55, 56.57),
    (-2.45, 56.7), (-2.2, 56.95), (-2.07, 57.13), (-1.95, 57.3), (-1.78, 57.5), (-2.0, 57.69), (-2.5, 57.68),
    (-3.0, 57.68), (-3.3, 57.72), (-3.8, 57.6), (-4.2, 57.5), (-4.1, 57.62), (-3.78, 57.86), (-4.05, 57.88),
    (-3.95, 58.0), (-3.65, 58.12), (-3.3, 58.3), (-3.09, 58.44), (-3.03, 58.64), (-3.37, 58.67), (-3.6, 58.6),
    (-4.0, 58.58), (-4.4, 58.55), (-5.0, 58.63), (-5.2, 58.3), (-5.4, 57.9), (-5.8, 57.85), (-5.65, 57.5),
    (-5.7, 57.3), (-5.85, 57.0), (-6.22, 56.73), (-5.8, 56.65), (-5.47, 56.41), (-5.6, 56.2), (-5.55, 55.95),
    (-5.75, 55.75), (-5.75, 55.5), (-5.6, 55.25), (-5.45, 55.5), (-5.45, 55.8), (-5.4, 55.95), (-5.15, 55.83),
    (-5.0, 55.95), (-4.85, 55.96), (-4.87, 55.79), (-4.7, 55.6), (-4.65, 55.3),
]
NORWAY = [
    (8.0, 57.5), (7.05, 57.98), (6.66, 58.25), (6.0, 58.45), (5.65, 58.7), (5.55, 58.9), (5.7, 59.0), (5.6, 59.15),
    (5.25, 59.15), (5.15, 59.35), (5.2, 59.6), (5.1, 59.8), (5.0, 60.05), (4.95, 60.25), (5.3, 60.3), (5.35, 60.42),
    (5.2, 60.5), (4.9, 60.55), (4.75, 60.8), (4.9, 61.05), (4.95, 61.3), (4.9, 61.6), (5.1, 61.9), (5.1, 62.2),
    (5.6, 62.35), (6.1, 62.5), (6.7, 62.62), (8.0, 62.8),
]
ISLANDS = [
    [(-5.35, 55.72), (-5.1, 55.72), (-5.05, 55.45), (-5.35, 55.45)],  # Arran
    [(-6.3, 57.7), (-6.1, 57.7), (-5.95, 57.55), (-5.7, 57.28), (-5.95, 57.15), (-6.1, 57.05), (-6.35, 57.2),
     (-6.6, 57.35), (-6.7, 57.5)],  # Skye
    [(-6.35, 56.3), (-6.0, 56.3), (-5.7, 56.45), (-5.85, 56.6), (-6.15, 56.65), (-6.35, 56.55)],  # Mull
    [(-6.55, 55.85), (-6.15, 55.95), (-6.0, 55.8), (-6.1, 55.62), (-6.35, 55.65)],  # Islay
    [(-6.0, 55.85), (-5.7, 56.1), (-5.85, 56.14), (-6.05, 55.92)],  # Jura
    [(-6.6, 57.75), (-6.4, 57.9), (-6.35, 58.1), (-6.2, 58.3), (-6.25, 58.5), (-6.6, 58.55), (-7.0, 58.4),
     (-7.0, 57.75)],  # Lewis and Harris
    [(-3.4, 58.95), (-3.35, 59.12), (-3.1, 59.15), (-3.0, 59.05), (-3.0, 58.96), (-3.2, 58.88)],  # Orkney Mainland
    [(-2.92, 58.96), (-2.85, 59.03), (-2.7, 59.0), (-2.8, 58.9), (-2.95, 58.92)],
    [(-3.42, 58.88), (-3.2, 58.86), (-3.15, 58.75), (-3.32, 58.74)],  # Hoy
    [(-2.95, 59.36), (-2.8, 59.32), (-2.92, 59.22)],  # Westray
    [(-2.65, 59.3), (-2.4, 59.3), (-2.58, 59.2)],  # Sanday
    [(-1.3, 59.85), (-1.15, 60.1), (-1.05, 60.3), (-1.2, 60.5), (-1.35, 60.6), (-1.6, 60.5), (-1.6, 60.3),
     (-1.35, 60.2), (-1.35, 60.0)],  # Shetland Mainland
    [(-1.15, 60.52), (-0.95, 60.56), (-1.0, 60.7), (-1.15, 60.66)],  # Yell
    [(-0.95, 60.7), (-0.78, 60.72), (-0.82, 60.84), (-0.95, 60.82)],  # Unst
]
LANDMASSES = [("scotland", SCOTLAND), ("norway", NORWAY)] + [("island", polygon) for polygon in ISLANDS]
FLATS = [
    [(-1.95, 55.62), (-1.75, 55.68), (-1.7, 55.55), (-1.85, 55.5)],  # the Holy Island sands
    [(-3.95, 57.68), (-3.85, 57.62), (-4.1, 57.55), (-4.15, 57.6)],  # the Moray Firth's inner flats
]
CHANNELS = [
    ([(-2.5, 56.07), (-2.85, 56.08), (-3.17, 56.02)], 1.8),  # up the Forth to Leith
    ([(4.6, 60.39), (4.9, 60.39), (5.2, 60.39)], 1.8),  # through the skerries to Bergen
    ([(-2.96, 59.2), (-2.96, 59.03)], 1.6),  # into Kirkwall Bay
    ([(-3.53, 57.9), (-3.86, 57.75), (-4.13, 57.55)], 1.4),  # the inner Moray Firth towards Inverness
    ([(-2.43, 56.5), (-2.87, 56.46), (-3.31, 56.44)], 1.4),  # the Firth of Tay past Dundee
    ([(-2.87, 56.05), (-3.42, 56.12), (-3.92, 56.17)], 1.6),  # the upper Forth towards Stirling
]
PORTS = (("1", -3.17, 56.02), ("2", -1.98, 57.14), ("3", -2.96, 59.05), ("4", 5.18, 60.39),
         ("@", -1.5, 56.4))


def land_kind(lon, lat, mass, coastal, random):
    """F field, B bocage, H heath and moor, A mountains and fells, P pine and birch, T oakwood, f bog,
    . dunes."""
    at = box(lon, lat)
    roll = random.random()
    if mass == "island":
        if lat > 59.8:
            return "H" if roll < 0.7 else "A"  # Shetland's peat and moor
        if lat > 58.7:
            return "F" if roll < 0.45 else "H" if roll < 0.85 else "f"  # Orkney's farms and heather
        return "A" if roll < 0.35 else "H" if roll < 0.85 else "P"  # the Hebrides
    if mass == "norway":
        if lat < 59.0 and lon < 6.2:
            return "F" if roll < 0.4 else "H" if roll < 0.8 else "."  # the Jæren plain
        if coastal:
            return "A" if roll < 0.4 else "H" if roll < 0.75 else "P"
        return "A" if roll < 0.6 else "P" if roll < 0.9 else "*"
    if coastal and (at(-2.6, -1.6, 55.55, 56.0) or at(-2.1, -1.7, 57.2, 57.7)):
        return "."
    if at(-3.9, -2.4, 55.75, 56.45):
        return "F" if roll < 0.65 else "B" if roll < 0.85 else "T"  # the Lothians, Fife and the Tay
    if at(-3.6, -1.7, 57.0, 57.7) or at(-4.3, -3.2, 57.45, 57.75):
        return "F" if roll < 0.55 else "B" if roll < 0.8 else "P"  # Buchan, Moray and the Laigh
    if at(-3.5, -2.4, 56.45, 57.0):
        return "F" if roll < 0.45 else "H" if roll < 0.8 else "T"  # Angus and the Mearns
    if lat > 58.3 and lon > -3.8:
        return "H" if roll < 0.55 else "F" if roll < 0.8 else "f"  # Caithness
    if lon < -4.6 or at(-4.6, -3.0, 56.5, 57.3):
        return "A" if roll < 0.55 else "H" if roll < 0.85 else "P"  # the Highlands
    if lat < 56.0:
        return "H" if roll < 0.6 else "F" if roll < 0.85 else "B"  # the Borders and Clydesdale
    return "H" if roll < 0.5 else "A" if roll < 0.75 else "P"


SECTION = Section(column=0, row=-70, cols=120, rows=70, landmasses=LANDMASSES, flats=FLATS, channels=CHANNELS,
                  ports=PORTS, land_kind=land_kind, seed=37)
