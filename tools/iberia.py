"""The Iberia section: Lisbon round Cape St Vincent and through the Strait to Cartagena, with the Moroccan
and Algerian shore opposite and the Balearics in the north-east corner.

It lies directly south of Biscay, sharing the 39.6 N line, where both trace the same Portuguese coast.
The Strait of Gibraltar is carved a little wider than its four leagues so the tiles leave a channel.
"""
from europe import Section, box

IBERIA = [
    (-9.0, 40.0), (-8.98, 39.75), (-9.07, 39.6), (-9.15, 39.4), (-9.38, 39.36), (-9.3, 39.2), (-9.42, 38.96),
    (-9.5, 38.78), (-9.42, 38.69), (-9.2, 38.69), (-9.1, 38.72), (-9.02, 38.8), (-8.95, 38.88), (-8.92, 38.75),
    (-8.98, 38.65), (-9.1, 38.66), (-9.23, 38.66), (-9.22, 38.55), (-9.21, 38.41), (-9.0, 38.47), (-8.9, 38.5),
    (-8.88, 38.42), (-8.8, 38.2), (-8.87, 37.95), (-8.8, 37.5), (-8.9, 37.2), (-8.99, 37.02), (-8.95, 37.0),
    (-8.67, 37.08), (-8.53, 37.12), (-8.25, 37.08), (-7.93, 37.0), (-7.65, 37.12), (-7.42, 37.18), (-6.95, 37.2),
    (-6.6, 37.0), (-6.43, 36.8), (-6.43, 36.74), (-6.36, 36.62), (-6.25, 36.58), (-6.29, 36.53), (-6.2, 36.4),
    (-6.09, 36.28), (-6.03, 36.18), (-5.92, 36.18), (-5.6, 36.01), (-5.45, 36.08), (-5.43, 36.17), (-5.36, 36.15),
    (-5.34, 36.11), (-5.33, 36.2), (-5.15, 36.42), (-4.88, 36.5), (-4.62, 36.54), (-4.42, 36.72), (-4.1, 36.74),
    (-3.88, 36.75), (-3.52, 36.72), (-3.02, 36.75), (-2.6, 36.75), (-2.46, 36.83), (-2.19, 36.72), (-1.9, 36.95),
    (-1.85, 37.14), (-1.58, 37.4), (-1.1, 37.54), (-0.98, 37.58), (-0.68, 37.63), (-0.75, 37.75), (-0.68, 37.98),
    (-0.55, 38.2), (-0.48, 38.34), (-0.23, 38.5), (-0.13, 38.54), (0.23, 38.73), (0.1, 38.84), (-0.17, 38.97),
    (-0.25, 39.17), (-0.33, 39.45), (-0.25, 39.65), (-0.1, 40.0),
]
AFRICA = [
    (-10.5, 31.0), (-9.8, 31.6), (-9.55, 32.0), (-9.35, 32.2), (-9.24, 32.3), (-9.27, 32.55), (-9.03, 32.73),
    (-8.5, 33.25), (-8.35, 33.3), (-7.6, 33.6), (-7.4, 33.7), (-7.15, 33.8), (-6.82, 34.04), (-6.67, 34.27),
    (-6.4, 34.75), (-6.3, 34.88), (-6.15, 35.2), (-6.03, 35.47), (-5.92, 35.79), (-5.8, 35.78), (-5.75, 35.82),
    (-5.55, 35.85), (-5.4, 35.87), (-5.28, 35.9), (-5.35, 35.85), (-5.33, 35.7), (-5.27, 35.62), (-5.1, 35.45),
    (-4.7, 35.2), (-4.3, 35.15), (-3.93, 35.25), (-3.5, 35.2), (-3.2, 35.25), (-2.97, 35.44), (-2.93, 35.29),
    (-2.85, 35.15), (-2.2, 35.08), (-1.86, 35.1), (-1.38, 35.3), (-1.2, 35.58), (-0.9, 35.72), (-0.65, 35.72),
    (-0.3, 35.85), (0.08, 35.93), (0.6, 36.15), (1.3, 36.52), (2.0, 36.58), (2.2, 36.6), (2.45, 36.6),
    (3.06, 36.77), (3.2, 36.8), (3.9, 36.92), (5.0, 36.95), (5.0, 31.0),
]
ISLANDS = [
    [(1.2, 38.98), (1.35, 39.08), (1.6, 39.1), (1.6, 38.95), (1.4, 38.85), (1.22, 38.88)],  # Ibiza
    [(1.38, 38.72), (1.55, 38.7), (1.5, 38.65), (1.4, 38.66)],  # Formentera
    [(2.35, 39.6), (2.5, 39.5), (2.7, 39.53), (2.75, 39.37), (3.0, 39.27), (3.25, 39.35), (3.45, 39.6),
     (3.48, 39.75), (3.2, 39.95), (2.8, 39.85), (2.4, 39.65)],  # Mallorca
]
LANDMASSES = [("iberia", IBERIA), ("africa", AFRICA)] + [("island", polygon) for polygon in ISLANDS]
FLATS = [
    [(-9.05, 38.86), (-8.9, 38.92), (-8.88, 38.65), (-9.0, 38.64)],  # the Tagus' inland sea
    [(-6.32, 36.6), (-6.15, 36.62), (-6.13, 36.45), (-6.25, 36.48)],  # the Bay of Cádiz
]
CHANNELS = [
    ([(-9.45, 38.66), (-9.25, 38.68), (-9.12, 38.7), (-9.0, 38.75)], 1.8),  # into the Tagus at Lisbon
    ([(-6.42, 36.8), (-6.33, 36.83), (-6.32, 36.87), (-6.27, 36.93), (-6.20, 36.94), (-6.18, 37.00),
      (-6.12, 37.03), (-6.07, 37.05), (-6.08, 37.12), (-6.13, 37.17), (-6.10, 37.22),
      (-6.05, 37.24), (-6.05, 37.28), (-6.00, 37.29), (-6.03, 37.32), (-6.0, 37.36)], 1.8),  # Guadalquivir
    ([(-6.86, 34.045), (-6.83, 34.035), (-6.80, 34.03), (-6.78, 34.02)], 0.4),  # Bou Regreg at Salé (0.4 on the 1x grid, fixed width at 4x)
    ([(-6.2, 35.96), (-5.6, 35.96), (-5.3, 36.0), (-5.0, 36.05)], 1.8),  # the Strait
]
PORTS = (("1", -9.12, 38.7), ("2", -8.66, 36.96), ("3", -6.0, 37.36), ("4", -5.33, 35.94), ("5", -4.38, 36.54),
         ("6", -0.98, 37.46), ("7", -6.81, 34.04), ("@", -8.4, 36.85))


def land_kind(lon, lat, mass, coastal, random):
    """F field, " irrigated huerta, , scrub and dehesa, S dry steppe, ^ hills, A mountains, * snow,
    T cork oak and pine, f marsh, : salt flat, . sand."""
    at = box(lon, lat)
    roll = random.random()
    if mass == "island":
        return "," if roll < 0.4 else "F" if roll < 0.75 else "T"
    if mass == "iberia":
        if at(-6.6, -5.9, 36.75, 37.15):
            return "." if coastal else "f"  # the Guadalquivir marshes
        if at(-3.6, -2.8, 36.95, 37.15):
            return "*" if roll < 0.5 else "A"  # the Sierra Nevada
        if at(-8.9, -7.5, 37.15, 37.45):
            return "^" if roll < 0.6 else ","  # Monchique and the Algarve hills
        if lat < 37.2 and lon < -7.4:
            return "F" if roll < 0.55 else ","
        if at(-6.3, -3.0, 37.15, 38.0):
            return '"' if roll < 0.5 else "F" if roll < 0.9 else ","  # the Guadalquivir valley
        if at(-6.4, -5.4, 36.0, 36.9):
            return "F" if roll < 0.6 else ","  # Jerez and the Cádiz country
        if at(-5.5, -1.5, 36.5, 37.7):
            return "A" if roll < 0.35 else "^" if roll < 0.8 else ","  # the Baetic ranges
        if at(-7.5, -2.5, 37.9, 38.6):
            return "^" if roll < 0.5 else "," if roll < 0.8 else "T"  # the Sierra Morena
        if at(-2.6, -0.6, 36.7, 38.3):
            return "," if roll < 0.6 else "^" if roll < 0.9 else ":"  # dry Murcia and Almería
        if at(-0.7, 0.3, 38.85, 39.7):
            return '"' if roll < 0.6 else "F"  # the huerta of Valencia
        if at(-1.0, 0.3, 38.2, 38.85):
            return "," if roll < 0.6 else "^"
        if lon < -7.0 and lat < 38.9:
            return "," if roll < 0.45 else "F" if roll < 0.8 else "T"  # the Alentejo's cork-oak montado
        if lon < -8.0:
            return "F" if roll < 0.45 else "T" if roll < 0.75 else ","
        if at(-7.5, -5.0, 38.4, 39.6):
            return "," if roll < 0.5 else "S" if roll < 0.8 else "T"  # the Extremaduran dehesa
        return "S" if roll < 0.45 else "F" if roll < 0.8 else ","  # La Mancha
    # North Africa.
    if at(-5.6, -3.0, 34.8, 35.4):
        return "A" if roll < 0.4 else "^" if roll < 0.8 else "T"  # the Rif
    if at(-6.1, -5.2, 35.4, 36.0):
        return "^" if roll < 0.4 else "T" if roll < 0.65 else "F"
    if at(-6.7, -5.4, 34.2, 35.3):
        return '"' if roll < 0.5 else "f" if roll < 0.7 else "F"  # the Gharb plain
    if -6.3 < lon < -3.5 and abs(lat - (32.55 + (lon + 6.0) * 0.62)) < 0.32:
        return "A" if roll < 0.5 else "^" if roll < 0.8 else "T"  # the Middle Atlas, south-west to north-east
    if lat < 31.9 and -9.5 < lon < -4.5:
        return "A" if roll < 0.8 else "*"  # the High Atlas
    if at(-6.0, -4.0, 33.8, 34.4):
        return "F" if roll < 0.7 else "S" if roll < 0.9 else '"'  # Fès and Meknès
    if lon < -6.5:
        return "F" if roll < 0.4 else "S" if roll < 0.8 else ","  # the Atlantic plains
    if lat > 35.4 and lon > -1.5:
        return "^" if roll < 0.5 else "F" if roll < 0.8 else "T"  # the Tell
    if lat > 33.6:
        return "S" if roll < 0.5 else "," if roll < 0.8 else ":"  # the high plateaux and their chotts
    return "." if roll < 0.4 else "," if roll < 0.8 else "^"


SECTION = Section(column=-47, row=160, cols=146, rows=80, landmasses=LANDMASSES, flats=FLATS, channels=CHANNELS,
                  ports=PORTS, land_kind=land_kind, seed=31)
