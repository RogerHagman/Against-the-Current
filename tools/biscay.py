"""The Bay of Biscay section: the Loire to the Douro, Brittany's south coast round to northern Portugal.

It lies directly south of the Narrow Seas (they share the 47.6 N line from 6.5 W eastward) and north
of Iberia (the 39.6 N line). Where the coast crosses its northern edge it follows narrow_seas.py's
Brittany, so ships pass between the two off Penmarc'h and Quiberon.
"""
from europe import Section, box

FRANCE_AND_SPAIN = [
    (2.0, 48.5), (-4.4, 48.5), (-4.37, 47.8), (-4.2, 47.8), (-3.9, 47.8), (-3.5, 47.7), (-3.2, 47.65),
    (-3.12, 47.48), (-2.95, 47.55), (-2.75, 47.5), (-2.55, 47.3), (-2.2, 47.27), (-2.17, 47.22), (-2.1, 47.11),
    (-2.0, 47.03), (-2.05, 46.85), (-1.95, 46.7), (-1.78, 46.5), (-1.5, 46.38), (-1.3, 46.3), (-1.18, 46.2),
    (-1.15, 46.16), (-1.1, 46.0), (-1.08, 45.85), (-1.12, 45.8), (-1.23, 45.69), (-1.06, 45.6),
    # The Médoc and the long straight Landes shore, then the Basque and Cantabrian coasts.
    (-1.1, 45.45), (-1.15, 45.2), (-1.2, 44.9), (-1.25, 44.65), (-1.3, 44.4), (-1.38, 44.0), (-1.45, 43.65),
    (-1.52, 43.53), (-1.56, 43.47), (-1.66, 43.39), (-1.78, 43.37), (-1.98, 43.32), (-2.2, 43.3), (-2.5, 43.38),
    (-2.72, 43.42), (-3.02, 43.34), (-3.22, 43.38), (-3.45, 43.45), (-3.8, 43.47), (-4.1, 43.43), (-4.75, 43.42),
    (-5.06, 43.46), (-5.66, 43.55), (-5.85, 43.66), (-5.93, 43.59), (-6.5, 43.56), (-7.04, 43.55), (-7.5, 43.73),
    (-7.68, 43.79), (-7.87, 43.77), (-8.1, 43.65), (-8.25, 43.5), (-8.33, 43.36), (-8.45, 43.36), (-8.55, 43.3),
    (-8.81, 43.32), (-9.18, 43.15), (-9.27, 42.88), (-9.05, 42.77), (-9.05, 42.55), (-8.85, 42.48),
    (-8.95, 42.35), (-8.75, 42.25), (-8.85, 42.15), (-8.88, 41.87), (-8.83, 41.7), (-8.77, 41.38), (-8.67, 41.14),
    (-8.65, 40.9), (-8.75, 40.64), (-8.87, 40.15), (-8.98, 39.75), (-9.07, 39.6), (-9.15, 39.4), (-9.4, 39.35),
    (-9.45, 39.0), (-0.1, 39.0), (2.0, 39.0),
]
ISLANDS = [
    [(-3.27, 47.35), (-3.15, 47.38), (-3.05, 47.3), (-3.15, 47.27)],  # Belle-Île
    [(-2.3, 47.05), (-2.2, 47.03), (-2.15, 46.95), (-2.27, 46.93)],  # Noirmoutier
    [(-2.4, 46.74), (-2.3, 46.73), (-2.3, 46.68), (-2.4, 46.68)],  # Yeu
    [(-1.56, 46.25), (-1.35, 46.22), (-1.3, 46.17), (-1.5, 46.18)],  # Ré
    [(-1.45, 46.05), (-1.3, 46.0), (-1.2, 45.83), (-1.3, 45.8), (-1.4, 45.95)],  # Oléron
]
LANDMASSES = [("mainland", FRANCE_AND_SPAIN)] + [("island", polygon) for polygon in ISLANDS]
FLATS = [
    [(-2.15, 47.1), (-1.98, 47.05), (-2.05, 46.9), (-2.2, 46.95)],  # the Bay of Bourgneuf
    [(-1.3, 46.35), (-1.1, 46.35), (-1.1, 46.25), (-1.3, 46.27)],  # the Anse de l'Aiguillon
    [(-1.25, 45.98), (-1.08, 45.98), (-1.08, 45.75), (-1.22, 45.78)],  # the Marennes basin
]
CHANNELS = [
    ([(-2.3, 47.24), (-2.0, 47.28), (-1.8, 47.25), (-1.58, 47.21)], 1.8),  # the Loire up to Nantes
    ([(-2.06, 46.99), (-1.97, 46.97), (-1.88, 46.98), (-1.82, 46.99)], 1.8),  # the Dain towards Machecoul
    ([(-2.10, 46.89), (-2.03, 46.89), (-1.96, 46.89), (-1.92, 46.97)], 1.8),  # southern arm of the Dain
    ([(-1.13, 46.30), (-1.05, 46.31), (-0.99, 46.31)], 1.8),  # Sèvre Niortaise to Marans
    ([(-1.206, 46.238), (-1.234, 46.138)], 1.8),  # passage east of Ré
    ([(-1.151, 45.913), (-1.261, 45.812)], 1.8),  # the Pertuis de Maumusson
    ([(-1.13, 45.87), (-1.07, 45.865), (-1.02, 45.865)], 1.8),  # Gulf of Brouage to Broue
    ([(-1.2, 45.63), (-0.95, 45.5), (-0.78, 45.3), (-0.68, 45.1), (-0.6, 44.95), (-0.57, 44.86)], 1.8),  # Gironde
    ([(-1.475, 43.49), (-1.43, 43.55), (-1.40, 43.63), (-1.39, 43.72),
      (-1.40, 43.79), (-1.46, 43.79)], 1.8),  # Adour from Bayonne to Vieux-Boucau
    ([(-3.15, 43.5), (-3.05, 43.36), (-2.96, 43.28)], 1.8),  # the Nervión up to Bilbao
    ([(-8.90, 41.87), (-8.84, 41.88), (-8.82, 41.905), (-8.76, 41.91)], 1.8),  # Minho mouth
    ([(-8.75, 41.14), (-8.62, 41.14)], 1.8),  # the Douro at Porto
    ([(-8.80, 40.70), (-8.72, 40.67), (-8.65, 40.64)], 1.8),  # open bay at Aveiro
]
PORTS = (("1", -1.6, 47.21), ("2", -1.155, 46.155), ("3", -0.58, 44.87), ("4", -1.475, 43.49), ("5", -2.96, 43.28),
         ("6", -8.395, 43.37), ("7", -8.63, 41.14), ("@", -3.4, 47.2))


def land_kind(lon, lat, mass, coastal, random):
    """F field and vine, B bocage, H heath, f marsh, T oakwood, P pine, ^ hills, A mountains, S and , the
    dry Meseta, . dunes."""
    at = box(lon, lat)
    roll = random.random()
    if mass == "island":
        return "." if coastal and roll < 0.4 else "F" if roll < 0.8 else "H"
    if coastal and at(-1.5, -1.1, 43.6, 45.6):
        return "."  # the Landes dunes
    if at(-1.4, -0.7, 46.2, 46.45) or (coastal and at(-1.3, -0.9, 45.6, 46.2)):
        return "f"  # the Marais Poitevin and the Charente marshes
    if at(-1.4, -0.4, 43.7, 45.0):
        return "H" if roll < 0.55 else "f" if roll < 0.75 else "P"  # the Landes: heath, marsh and pine
    if at(-1.1, -0.23, 44.6, 45.6):
        return "F" if roll < 0.8 else "f"  # the Bordelais' vines
    if at(-1.3, -0.23, 45.6, 46.6):
        return "F" if roll < 0.75 else "T"
    if lat > 46.4 and lon < -1.0:
        return "B" if roll < 0.65 else "F" if roll < 0.9 else "T"  # Brittany, the Vendée bocage
    if lat > 46.0:
        return "F" if roll < 0.7 else "B"
    if at(-1.8, 1.6, 42.55, 43.0) and lon > -1.2:
        return "A" if roll < 0.8 else "^"  # the high Pyrenees
    if at(-1.8, 1.6, 42.4, 43.25):
        return "^" if roll < 0.55 else "T" if roll < 0.85 else "A"
    if lat > 43.2 and lon > -1.4:
        return "F" if roll < 0.55 else "T" if roll < 0.8 else "^"  # Gascony
    if at(-6.8, -4.0, 42.8, 43.25):
        return "A" if roll < 0.6 else "^"  # the Cantabrian range and the Picos
    if at(-4.5, -1.8, 42.9, 43.5):
        return "^" if roll < 0.45 else "T" if roll < 0.8 else "B"  # the Basque hills
    if at(-7.2, -4.0, 43.2, 43.8):
        return "B" if roll < 0.6 else "T"  # Asturias
    if lon < -7.0 and lat > 41.9:
        return "B" if roll < 0.45 else "T" if roll < 0.7 else "^"  # Galicia
    if at(-8.0, -7.2, 40.2, 40.5):
        return "A" if roll < 0.6 else "^"  # the Serra da Estrela
    if lon < -7.5:
        return "B" if roll < 0.4 else "F" if roll < 0.75 else "T"  # northern Portugal
    if at(-5.6, -4.8, 40.15, 40.4):
        return "A" if roll < 0.6 else "^"  # the Sierra de Gredos
    if at(-6.5, -3.0, 40.15, 41.0):
        return "^" if roll < 0.6 else "T" if roll < 0.8 else ","  # the Sistema Central
    if at(-3.0, -0.5, 40.0, 41.8):
        return "^" if roll < 0.5 else ","  # the Iberian range
    if at(-2.5, -0.23, 41.2, 42.4):
        return "," if roll < 0.5 else "S" if roll < 0.8 else "F"  # the Ebro's dry valley
    if lat > 40.8:
        return "F" if roll < 0.5 else "S" if roll < 0.85 else ","  # the northern Meseta's wheat
    return "S" if roll < 0.5 else "," if roll < 0.8 else "F"


SECTION = Section(column=-47, row=80, cols=104, rows=80, landmasses=LANDMASSES, flats=FLATS, channels=CHANNELS,
                  ports=PORTS, land_kind=land_kind, seed=29)
