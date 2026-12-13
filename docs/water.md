# Building water for a retraced sea

Start with a passage from a harbour mouth past a headland into open water. The player should be able to pick out the coast, see where the shelf falls away and watch the wind raise whitecaps beyond the headland. Keep those landmarks in the same place when the player presses **Z**.

[Regional settings](../data/water.toml) apply to the sailing chart and Z on the retraced 4× maps. Restart the game after editing. The settings are applied over the painted charts at runtime, so the existing chart cache and saved voyages can stay in place.

## Choose a regional palette

Use the sea key from [traces.toml](../data/traces.toml). Add one table per new chart. Start with a neighbouring sea, then work from the shore outwards. For example, these are the Baltic settings.

```toml
[baltic]
palette = ["afc9a0", "49998c", "226878", "16415a", "0b243c"]
shine = 0.48
spacing = 1
clarity = 0.43
```

| Setting | Meaning |
| --- | --- |
| `palette` | Five six-digit RGB hex strings without a leading hash. Use a pale waterline, coloured shallows, shelf, offshore blue or green, then the darkest open sea. |
| `shine` | 0 to 1. Controls the intensity of warm glints in patches of sunlight. Keep whitecaps visible above the brightest glints. |
| `clarity` | 0 to 1. Higher values carry the shallow colours farther out and show more patches of sandy bottom. |
| `spacing` | 0.5 to 2, default 1. Higher values spread the crests farther apart. Keep one spacing across the region so a crest crossing a port boundary stays continuous. |

Check the palette in greyscale. The darkest colour should still leave room for shadows in the troughs. Keep the brightest highlights for surf and breaking crests. If every shoal looks like foam, reduce shine and check the first two colours.

For a **Caribbean** chart, try pale sand, brilliant cyan and clear blue over the shelf with a quick fall to deep indigo. Start near the Red Sea's clarity. For a **green river-fed port** on a southern coast, try olive shallows, jade and a cooler green channel with lower clarity. Keep the offshore colours close to the surrounding sea. Choose the water for the local bottom, river and exposure. A sheltered inlet can look very different from the next headland.

## Give a port its own approach

Use the exact port name from [ports.toml](../data/ports.toml), including accents. Quote names containing spaces or punctuation. A port inherits any omitted colours, shine and clarity from its region. Supply all five colours when changing the palette.

```toml
[baltic.ports.Stockholm]
radius = 34
offset = [13, 3]
palette = ["abc89c", "489084", "255f70", "163e55", "0b243c"]
clarity = 0.5
```

The centre follows the chart's port marker. The optional offset moves it east and south in 4× tiles. Negative values move west and north. Stockholm's centre sits 13 tiles east and 3 south of the marker, out among the islands. Omit the offset for a harbour centred on its quay.

Use a positive radius in tiles. The inner third gets the full treatment. The outer two thirds fade smoothly back to the sea. Try 4–8 tiles for a small inlet. The blend is circular and can reach across a peninsula. Check the far shore and adjacent ports. Where areas overlap, the game applies them in chart port order, with later ports blending over earlier ones.

## Keep navigation readable

[water_art.py](../water_art.py) derives an **illustrated depth** from distance to land and marked flats or reefs (`%`). A blurred shelf, small variations in the bottom and paired dark and pale contour lines give the coast relief. These contours have no depth in metres. Use the actual chart tiles for hazards and safe passage. The painter preserves reef and bank markings, beaches, surf, quays and labels.

[waves.py](../waves.py) samples the same bottom in chart coordinates for both zooms. The chart keeps wave contrast low near land. Z adds ripples and spray. Wind, upwind shelter and ocean swell drive the moving water and ship motion. For a new ocean boundary, review the ocean edges in [weather.toml](../data/weather.toml) and the fetch calculation in [seaway.py](../seaway.py). Water colours have no effect on navigation, weather or damage.

## Check the result

1. Run `python main.py --test-4x`. Compare the port, the shelf and open sea on the sailing chart and with **Z**. Look for an unbroken waterline around small islands, recognisable reef markings and readable ships and labels.
2. Sail across the blend in both directions. Pan past a headland and zoom twice. Contours should stay fixed to the land and there should be no hard circle at the port boundary.
3. Compare a lee shore with exposed water in a breeze, gale and storm. Whitecaps should build toward open water and cover more of the sea in a storm. Check that the chart stays easy to follow as the wind turns.
4. Revisit Visby for an exposed coast, Stockholm for narrow channels and Jeddah for reefs. Check the neighbouring chart at each crossing.
5. Run the rendering and sailing tests from the project root.

```sh
AGAINST_THE_CURRENT_TEST_4X=1 python -m unittest tests.test_water_art tests.test_waves tests.test_seaway tests.test_performance
```
