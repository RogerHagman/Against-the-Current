"""The Gulf of Finland section: Reval to the Neva, with Viborg's bay on the Finnish shore, Narva on the
Estonian, and Lake Ladoga and Lake Peipus inland.

Its west part overlaps the Baltic's east edge (23.2-24.96 E, 57.0-61.6 N), where both trace the same
Estonian and Finnish coasts and the Gulf of Riga; Riga itself lies just south of it, on the Baltic. The
Hanse's ships went no further than the Neva mouth, where Novgorod's goods came down by river boat, so
Novgorod's market is kept there. Channels are carved to Viborg, Narva and the Neva.
"""
from europe import Section, box, inside

FINLAND = [
    (21.0, 62.7), (21.45, 61.6), (21.45, 61.2), (21.35, 60.85), (21.2, 60.6), (21.6, 60.5), (22.2, 60.38),
    (22.6, 60.0), (22.95, 59.82), (23.3, 59.95), (23.8, 60.02), (24.4, 60.1), (24.9, 60.15), (25.5, 60.25),
    (26.0, 60.38), (26.5, 60.42), (27.0, 60.47), (27.5, 60.52), (28.0, 60.52), (28.4, 60.6), (28.68, 60.72),
    (28.85, 60.68), (28.7, 60.45), (28.75, 60.35), (29.1, 60.2), (29.5, 60.17), (29.9, 60.12), (30.2, 60.02),
    (30.35, 59.92), (34.5, 59.9), (34.5, 62.8),
]
ESTONIA = [
    (22.0, 56.5), (22.6, 57.75), (22.6, 57.6), (22.8, 57.5), (23.1, 57.38), (23.22, 57.16), (23.5, 57.0),
    (23.6, 56.98), (23.9, 57.02), (24.03, 57.06), (24.25, 57.15), (24.35, 57.3), (24.4, 57.6), (24.35, 57.85),
    (24.4, 58.05), (24.5, 58.38), (24.1, 58.25), (23.75, 58.35), (23.5, 58.57), (23.55, 58.8), (23.53, 58.94),
    (23.45, 59.2), (23.7, 59.25), (24.05, 59.35), (24.4, 59.45), (24.75, 59.45), (25.5, 59.6), (26.0, 59.6),
    (26.5, 59.55), (27.0, 59.45), (27.5, 59.42), (28.0, 59.45), (28.3, 59.62), (28.5, 59.8), (28.8, 59.78),
    (29.1, 59.88), (29.5, 59.92), (29.8, 59.9), (30.25, 59.88), (34.5, 59.86), (34.5, 56.5),
]
ISLANDS = [
    [(21.85, 58.2), (22.1, 58.55), (22.4, 58.6), (22.9, 58.62), (23.35, 58.5), (23.1, 58.3), (22.5, 58.2),
     (22.05, 57.92)],  # Saaremaa, as on the Baltic's
    [(22.1, 58.95), (22.4, 59.05), (22.9, 59.0), (23.0, 58.8), (22.6, 58.72), (22.2, 58.85)],  # Hiiumaa
    [(26.9, 60.1), (27.05, 60.12), (27.05, 60.02), (26.92, 60.02)],  # Hogland
    [(29.63, 60.035), (29.83, 60.045), (29.83, 59.99), (29.63, 59.985)],  # Kotlin
]
LANDMASSES = [("finland", FINLAND), ("estonia", ESTONIA)] + [("island", polygon) for polygon in ISLANDS]
# Inland lakes: water on the chart, but out of reach of the sea.
LAKES = [
    [(31.0, 60.02), (30.5, 60.25), (30.1, 60.6), (30.3, 61.0), (30.8, 61.3), (31.6, 61.55), (32.4, 61.65),
     (32.9, 61.3), (32.8, 60.7), (32.6, 60.4), (32.0, 60.08), (31.4, 60.0)],  # Ladoga
    [(27.4, 58.95), (28.0, 59.0), (28.2, 58.7), (27.8, 58.3), (27.7, 57.9), (27.3, 57.95), (27.4, 58.4)],  # Peipus
    [(31.0, 58.35), (31.5, 58.3), (31.6, 58.15), (31.15, 58.1)],  # Ilmen, by Novgorod
]
FLATS = [
    [(29.85, 60.05), (30.15, 60.0), (30.2, 59.92), (29.9, 59.9)],  # the Neva's shallow bay
]
CHANNELS = [
    ([(25.55, 60.23), (25.55, 60.28), (25.58, 60.32), (25.65, 60.36), (25.66, 60.39)], 1.6),  # Borgå inlet
    ([(28.3, 60.42), (28.55, 60.6), (28.7, 60.69)], 1.8),  # up Viborg's bay
    ([(28.05, 59.62), (28.04, 59.47), (28.10, 59.42), (28.20, 59.38)], 1.6),  # Narva to the falls
    ([(29.3, 59.97), (29.7, 59.95), (30.25, 59.94)], 1.8),  # past Kotlin to the delta
    ([(30.22, 59.94), (30.41, 59.94), (30.55, 59.85), (30.80, 59.83), (31.04, 59.95)], 1.6),  # Neva
]
PORTS = (("1", 24.75, 59.65), ("2", 28.05, 59.52), ("3", 30.1, 59.94), ("4", 28.68, 60.68), ("@", 26.2, 59.9))


def land_kind(lon, lat, mass, coastal, random):
    """P pine and birch, T mixed wood, F field, f bog and marsh, . dunes."""
    at = box(lon, lat)
    roll = random.random()
    if any(inside((lon, lat), lake) for lake in LAKES):
        return "~"
    if mass == "island":
        return "P" if roll < 0.7 else "T" if roll < 0.9 else "."
    if mass == "finland":
        if lat < 60.6 and lon < 23.0:
            return "F" if roll < 0.55 else "P"
        return "P" if roll < 0.75 else "f" if roll < 0.9 else "T"
    if at(29.5, 31.8, 58.0, 59.85) or at(27.2, 28.6, 57.9, 59.2):
        return "f" if roll < 0.55 else "P" if roll < 0.85 else "T"  # Ingria's and the Narva's bogs
    if lon > 22.6 and lat > 57.4:
        return "P" if roll < 0.55 else "T" if roll < 0.8 else "f"  # Livonia and Estonia, as on the Baltic's
    return "T" if roll < 0.5 else "F" if roll < 0.85 else "f"  # Courland


SECTION = Section(column=270, row=-70, cols=96, rows=56, landmasses=LANDMASSES, flats=FLATS, channels=CHANNELS,
                  ports=PORTS, land_kind=land_kind, seed=43)
