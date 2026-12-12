"""The Ireland section: the whole west and south of Ireland, from Malin Head round to Carnsore Point,
with the open Atlantic beyond.

It lies directly west of the Narrow Seas, sharing the 6.5 W line, where Ireland's east coast runs on
into the Narrow Seas chart (Dublin is there). Its south edge, 49.6 N, opens on nothing: a ship bound
for Biscay goes by the Narrow Seas. Channels are carved up the Suir to Waterford, into Cork harbour,
up the Shannon to Limerick and into Galway Bay. The Barrow and Bannow Bay lead to New Ross and Clonmines.
"""
from europe import Section, box

IRELAND = [
    (-6.15, 55.22), (-6.5, 55.25), (-6.95, 55.18), (-7.0, 55.25), (-7.37, 55.38), (-7.55, 55.2), (-7.8, 55.25),
    (-8.0, 55.2), (-8.28, 55.13), (-8.5, 54.95), (-8.45, 54.85), (-8.75, 54.7), (-8.45, 54.6), (-8.15, 54.63),
    (-8.2, 54.47), (-8.5, 54.3), (-8.65, 54.22), (-9.0, 54.2), (-9.2, 54.25), (-9.5, 54.32), (-9.95, 54.25),
    (-10.1, 54.1), (-10.2, 53.95), (-9.9, 53.8), (-9.95, 53.62), (-10.2, 53.55), (-10.25, 53.4), (-9.9, 53.3),
    (-9.6, 53.25), (-9.1, 53.27), (-8.95, 53.22), (-9.0, 53.12), (-9.3, 53.13), (-9.45, 53.05), (-9.45, 52.95),
    (-9.93, 52.56), (-9.5, 52.63), (-9.0, 52.67), (-8.65, 52.68), (-8.62, 52.63), (-9.0, 52.6), (-9.4, 52.57),
    (-9.7, 52.5), (-9.85, 52.42), (-9.75, 52.25), (-10.48, 52.1), (-10.0, 52.05), (-10.2, 51.95), (-10.35, 51.85),
    (-10.15, 51.75), (-10.1, 51.6), (-9.8, 51.6), (-9.6, 51.55), (-9.82, 51.45), (-9.4, 51.5), (-9.0, 51.55),
    (-8.52, 51.68), (-8.3, 51.78), (-8.0, 51.88), (-7.85, 51.95), (-7.6, 52.05), (-7.3, 52.1), (-6.95, 52.15),
    (-6.6, 52.17), (-6.36, 52.18), (-6.35, 52.35), (-6.2, 52.6), (-6.05, 52.95), (-6.1, 53.2), (-6.15, 53.3),
    (-6.06, 53.38), (-6.15, 53.6), (-6.25, 53.75), (-6.38, 54.0), (-6.1, 54.05), (-5.85, 54.2), (-5.5, 54.4),
    (-5.45, 54.6), (-5.75, 54.68), (-5.8, 54.85), (-6.0, 55.05),
]
ISLANDS = [
    [(-6.98, 56.5), (-6.75, 56.55), (-6.72, 56.47), (-6.95, 56.45)],  # Tiree
    [(-6.65, 56.66), (-6.45, 56.7), (-6.42, 56.6), (-6.6, 56.56)],  # Coll
    [(-6.55, 55.85), (-6.15, 55.95), (-6.0, 55.8), (-6.1, 55.62), (-6.35, 55.65)],  # Islay, as on the North Sea's
]
LANDMASSES = [("ireland", IRELAND)] + [("island", polygon) for polygon in ISLANDS]
FLATS = [
    [(-9.02, 52.69), (-8.98, 52.78), (-8.94, 52.78), (-8.95, 52.70)],  # Fergus mouth
    [(-9.0, 52.66), (-8.7, 52.67), (-8.7, 52.62), (-9.0, 52.61)],  # the Shannon's mudflats below Limerick
]
CHANNELS = [
    ([(-7.0, 52.05), (-6.98, 52.18), (-7.05, 52.24), (-7.1, 52.26)], 1.8),  # up the Suir to Waterford
    ([(-7.0, 52.26), (-6.99, 52.30), (-6.96, 52.34), (-6.95, 52.37), (-6.94, 52.395)], 1.8),  # Barrow
    # Two arms of Bannow Bay retain one land tile for Bannow Island at this scale.
    ([(-6.85, 52.18), (-6.85, 52.22), (-6.87, 52.255)], 1.8),
    ([(-6.76, 52.245), (-6.85, 52.251)], 1.8),
    # Offset the Fahan channel east so the 4x tracer leaves one land tile for Inch.
    ([(-7.474, 55.043), (-7.40, 55.042), (-7.40, 55.13), (-7.47, 55.13)], 1.8),
    ([(-8.27, 51.7), (-8.28, 51.8), (-8.38, 51.87), (-8.40, 51.89), (-8.44, 51.897),
      (-8.475, 51.898)], 1.8),  # through Lough Mahon to Cork
    ([(-9.95, 52.58), (-9.4, 52.6), (-9.0, 52.63), (-8.68, 52.65), (-8.65, 52.66), (-8.625, 52.667)], 1.8),  # up the Shannon to Limerick
    ([(-9.7, 53.2), (-9.3, 53.21), (-9.08, 53.24)], 1.8),  # into Galway Bay
]
PORTS = (("1", -7.1, 52.25), ("2", -8.475, 51.898), ("3", -8.625, 52.667), ("4", -9.053, 53.270), ("@", -8.0, 51.55))


def land_kind(lon, lat, mass, coastal, random):
    """F field, B bocage, H heath and moor, f bog, A mountains, T oakwood, . dunes."""
    at = box(lon, lat)
    roll = random.random()
    if mass == "island":
        return "H" if roll < 0.6 else "F" if roll < 0.85 else "."
    if coastal and (at(-8.6, -8.0, 55.0, 55.4) or at(-6.5, -6.0, 52.2, 52.6)):
        return "."
    if at(-10.6, -9.3, 51.6, 52.3) or at(-10.2, -9.4, 53.35, 53.75) or at(-8.3, -7.7, 54.75, 55.2):
        return "A" if roll < 0.55 else "H" if roll < 0.9 else "f"  # Kerry, Connemara and Donegal's mountains
    if at(-9.6, -8.4, 53.0, 53.25):
        return "H" if roll < 0.7 else "F"  # the Burren
    if at(-8.5, -7.0, 52.9, 53.8) or at(-10.1, -9.0, 53.9, 54.3):
        return "f" if roll < 0.6 else "F" if roll < 0.85 else "H"  # the Bog of Allen, the Mayo bogs
    if at(-8.8, -6.3, 51.7, 52.6):
        return "F" if roll < 0.55 else "B" if roll < 0.85 else "T"  # Munster's and Leinster's pastures
    return "B" if roll < 0.5 else "F" if roll < 0.75 else "f" if roll < 0.9 else "T"


SECTION = Section(column=-90, row=-10, cols=90, rows=70, landmasses=LANDMASSES, flats=FLATS, channels=CHANNELS,
                  ports=PORTS, land_kind=land_kind, seed=41)
