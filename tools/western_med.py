"""The Western Mediterranean section: Valencia and Barcelona, the Gulf of Lion and Marseille, the Riviera to
Genoa and Pisa, Corsica, Sardinia and the Balearics, and the Barbary shore from Algiers to Tunis.

Its south-west part overlaps Iberia's north-east corner (0.89 W-4.39 E, 35.8-39.6 N), where both trace
the same Valencian and Algerian coasts and the same Balearics. Valencia's anchorage is kept north of
39.5 N, so a ship sailing up the coast on Iberia's chart passes onto this one before she reaches it.
"""
from europe import Section, box
from iberia import AFRICA as IBERIA_AFRICA, IBERIA as IBERIA_COAST, ISLANDS as BALEARICS

SPAIN_AND_FRANCE = [(-1.5, 37.6)] + IBERIA_COAST[IBERIA_COAST.index((-0.98, 37.58)):IBERIA_COAST.index((-0.1, 40.0))] + [
    (-0.04, 39.98), (0.2, 40.2), (0.4, 40.36), (0.75, 40.6), (0.9, 40.72), (0.75, 40.85), (1.0, 41.05),
    (1.25, 41.12), (1.6, 41.2), (2.0, 41.27), (2.17, 41.36), (2.4, 41.5), (2.8, 41.68), (3.2, 41.9), (3.2, 42.1),
    (3.15, 42.25), (3.32, 42.32), (3.1, 42.45), (3.05, 42.7), (3.1, 43.0), (3.5, 43.27), (3.7, 43.4), (4.0, 43.55),
    (4.2, 43.47), (4.6, 43.35), (4.9, 43.4), (5.05, 43.33), (5.37, 43.3), (5.5, 43.2), (5.93, 43.1), (6.2, 43.1),
    (6.4, 43.15), (6.64, 43.27), (6.95, 43.55), (7.27, 43.7), (7.5, 43.78), (7.8, 43.8), (8.2, 43.9), (8.48, 44.3),
    (8.75, 44.42), (8.93, 44.42), (9.2, 44.33), (9.5, 44.2), (9.83, 44.08), (10.1, 43.95), (10.25, 43.8),
    (10.28, 43.68), (10.3, 43.55), (10.5, 43.3), (10.52, 42.93), (10.8, 42.85), (11.1, 42.55), (11.1, 42.4),
    (11.5, 42.35), (11.8, 42.1), (12.5, 41.75), (12.5, 46.0), (-1.5, 46.0),
]
AFRICA = IBERIA_AFRICA[IBERIA_AFRICA.index((-1.2, 35.58)):IBERIA_AFRICA.index((3.9, 36.92)) + 1] + [
    (4.5, 36.9), (4.9, 36.85), (5.1, 36.78), (5.05, 36.72), (5.2, 36.62), (5.6, 36.62), (5.77, 36.82), (6.3, 37.0),
    (6.6, 37.08), (6.9, 36.9), (7.25, 37.08), (7.77, 36.92), (8.2, 36.95), (8.76, 36.96), (9.2, 37.2), (9.87, 37.3),
    (10.25, 37.17), (10.22, 36.95), (10.3, 36.82), (10.45, 36.72), (10.6, 36.85), (11.05, 37.08), (11.1, 36.85),
    (10.7, 36.45), (10.55, 36.38), (10.64, 35.83), (11.0, 35.5), (11.0, 35.0), (-1.5, 35.0),
]
ISLANDS = BALEARICS + [
    [(3.82, 40.05), (4.1, 40.08), (4.3, 39.87), (4.0, 39.83), (3.8, 39.95)],  # Menorca
    [(9.35, 43.0), (9.45, 42.7), (9.55, 42.3), (9.4, 41.85), (9.25, 41.4), (9.15, 41.38), (8.8, 41.55),
     (8.6, 41.9), (8.6, 42.2), (8.7, 42.55), (9.1, 42.75), (9.3, 42.68)],  # Corsica
    [(8.25, 41.05), (8.6, 40.95), (9.2, 41.25), (9.55, 41.1), (9.65, 40.8), (9.7, 40.5), (9.65, 40.1), (9.6, 39.6),
     (9.55, 39.15), (9.1, 39.2), (8.85, 38.88), (8.4, 39.05), (8.4, 39.4), (8.45, 39.9), (8.4, 40.3),
     (8.15, 40.6), (8.2, 40.9)],  # Sardinia
    [(10.1, 42.82), (10.45, 42.85), (10.42, 42.72), (10.1, 42.73)],  # Elba
]
LANDMASSES = [("europe", SPAIN_AND_FRANCE), ("africa", AFRICA)] + [("island", polygon) for polygon in ISLANDS]
FLATS = [
    [(0.65, 40.55), (1.0, 40.6), (0.95, 40.8), (0.75, 40.75)],  # off the Ebro's mouth
    [(4.1, 43.42), (4.7, 43.3), (4.8, 43.38), (4.2, 43.48)],  # off the Camargue
    [(10.15, 43.7), (10.27, 43.7), (10.27, 43.55), (10.15, 43.55)],  # Porto Pisano's shoals
]
CHANNELS = [
    ([(0.68, 40.80), (0.85, 40.78)], 2.0),  # across the later El Fangar spit
    ([(3.12, 43.03), (3.05, 43.10), (3.0, 43.17)], 1.2),  # lagoon approach to Narbonne
    ([(4.07, 43.53), (4.12, 43.55), (4.19, 43.565)], 1.2),  # Canal Viel to Aigues-Mortes
    ([(4.83, 43.34), (4.70, 43.55), (4.63, 43.68)], 1.0),  # Grand Rhône to Arles
    ([(10.26, 43.585), (10.30, 43.58)], 1.0),  # Porto Pisano lagoon entrance
    ([(10.4, 37.0), (10.38, 36.86)], 1.6),  # into the Gulf of Tunis at La Goulette
]
PORTS = (("1", 2.2, 41.375), ("2", 5.345, 43.295), ("3", 8.93, 44.24), ("4", 10.30, 43.58), ("5", 10.38, 36.88),
         ("6", 5.2, 36.7), ("7", -0.18, 39.53), ("@", 4.5, 42.2))


def land_kind(lon, lat, mass, coastal, random):
    """F field, " irrigated huerta, , scrub and maquis, ^ hills, A mountains, * snow, T pine and oak,
    f marsh, . sand, S dry steppe."""
    at = box(lon, lat)
    roll = random.random()
    if mass == "island":
        if lon > 8.0:
            return "^" if roll < 0.45 else "," if roll < 0.8 else "T"  # Corsica's and Sardinia's maquis hills
        return "," if roll < 0.4 else "F" if roll < 0.75 else "T"  # the Balearics
    if mass == "africa":
        if lat > 36.3 and lon < 9.0:
            return "^" if roll < 0.5 else "F" if roll < 0.75 else "T"  # the Tell and Kabylia
        if at(9.5, 11.2, 36.3, 37.3):
            return "F" if roll < 0.6 else '"' if roll < 0.85 else ","  # the Tunisian wheat and olive country
        return "S" if roll < 0.5 else "," if roll < 0.85 else "^"
    if coastal and (at(3.0, 4.9, 43.2, 43.6) or at(0.6, 1.0, 40.5, 40.9)):
        return "f" if roll < 0.6 else "."  # the Camargue's and the Ebro delta's marshes
    if at(-1.0, 0.3, 38.85, 40.0):
        return '"' if roll < 0.6 else "F"  # the huerta of Valencia, as on Iberia's
    if at(-1.0, 0.3, 38.2, 38.85):
        return "," if roll < 0.6 else "^"
    if at(0.5, 2.7, 42.3, 42.9) or at(6.3, 7.7, 43.9, 46.0):
        return "*" if roll < 0.3 else "A"  # the Pyrenees and the Alps
    if at(7.7, 10.2, 44.1, 44.7):
        return "^" if roll < 0.6 else "T" if roll < 0.85 else "A"  # the Ligurian Apennines
    if at(10.2, 12.5, 42.3, 44.0):
        return "F" if roll < 0.45 else "^" if roll < 0.75 else "T"  # Tuscany
    if lon < 3.4 and lat < 42.3:
        return "F" if roll < 0.45 else "," if roll < 0.75 else "^"  # Catalonia and Aragon
    if lat < 44.0:
        return "F" if roll < 0.4 else "," if roll < 0.7 else "T"  # Languedoc and Provence's vines and garrigue
    return "F" if roll < 0.55 else "T" if roll < 0.85 else "^"


SECTION = Section(column=51, row=108, cols=114, rows=90, landmasses=LANDMASSES, flats=FLATS, channels=CHANNELS,
                  ports=PORTS, land_kind=land_kind, seed=47)
