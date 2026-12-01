# Against the Current

The first voyage starts at anchor on a raft in the Red Sea. Press Space to get underway, read the wind and current, and dock at Jeddah, Suakin, and Massawa in any order. Three merchant sailboats travel between the ports and pause in harbor on their own schedules.

The game world is grounded in real geography and real ports. This opening uses a north-up [Natural Earth coastline](https://www.naturalearthdata.com/downloads/10m-physical-vectors/) with compressed distances, widened east–west scale, and piers placed in navigable water.

## Food, water, and trade

You start with 1,000 coins, five food, and six water. One real second is one hour on the voyage clock. After getting underway, you use one food every 15 hours and one water every 10 hours at sea, including while anchored. Running out of either drains health.

Docking opens the local market. All three ports sell food, water, salt, cloth, and spices. Supplies have their own storage, with up to 18 each. The cargo hold carries up to 16 units of trade wares. Prices vary with each port's stock relative to demand, and move with every unit you trade.

Trade in lots of 1, 5, 10, or All. Pick a lot with the chips at the top of the market or keys 1 to 4, then buy or sell. Hold Shift to buy as much as you can carry or afford, or to sell everything aboard. Holding B or S keeps trading. Below the table, the market quotes what your lot would cost or bring for the good under the cursor. Beside it, the port's merchant tells you which goods are scarce and which are in glut.

Paddling into strong headwinds and repeatedly using Read the Water build fatigue, which weakens paddling. At 40% hull or below, bailing a leak adds fatigue at sea, even at anchor. Use lumber to repair the hull. Coasting, anchoring with a sound hull, and resting in port reduce fatigue. Health recovers in port when you have both food and water.

## Run the prototype

From the project directory, create a Python environment, install Pygame Community Edition, and launch the game.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

The chart and interface are designed at 2560 × 1440. Resize the window to fit your desktop or press F11 for full screen.

| Key | Action |
| --- | --- |
| Up | Paddle forward |
| Left / Right | Steer |
| Down | Brake. Wind and current still push the raft |
| Space or A | Drop or raise anchor |
| C | Read the water around the raft |
| E | Dock when close to a pier, or cast off |
| T | Open or close the market while docked |
| Up / Down in market | Select a good |
| 1–4 in market | Lot size: 1, 5, 10, or All |
| B / S in market | Buy / sell one lot, or click the price. Hold to repeat |
| Shift + B / S or click | Buy all you can, or sell all aboard |
| R | Spend one lumber to repair the hull |
| F11 | Toggle full screen |
| Enter | Restart after the raft breaks or you collapse |
| Esc | Close the market or quit |

Wind shifts during the voyage, and local currents move the raft through stretches of the Red Sea. Press C to watch the water for six seconds, either underway or at anchor. Local foam shows how the water is moving, and the helm reports the flow at your position. On the helm dial, the gilt needle shows your heading, the blue arrow shows which way the wind blows, and a teal arrow shows the current while you read the water. Every vessel flies a red pennant that streams downwind and flutters, rides the swell, and leaves a wake when under way. The speed readout is speed over ground in knots on the compressed game scale. Glancing off the shore at low speed is safe, but a fast strike damages the hull. The voyage is complete after you dock at all three ports, and you can keep sailing afterward.

## Art and the chart

The look takes its cue from 16-bit seafaring games: a dense pixel-art chart, ships that read at a glance, and a navigator's desk of wood, brass, and parchment around it. Everything is drawn by code. The chart and its props are painted at one third of screen resolution and enlarged 3×, so every pixel is a 3 × 3 block.

- `ships.py` is the ship kit: materials, hull, rig and fitting builders, and the renderer. Hulls take bands of planking and seam styles (sewn stitching, clinker laps), pointed or transom ends, and posts, castles, rudders or steering oars. Rigs cover square sails, lateens and Chinese battened lugs. Each model is drawn at art resolution on a 2× grid, finer than the chart's 3×, so ships stay small on the map but keep dense detail: dithered shading between tones, hemmed sails, a glint along the rail, an outline and a curl of spray at the bow. The camera sits low and each heading is pulled toward the nearest side-on view, and each rig turns as one piece toward the viewer, so ships read in profile the way ship artists draw them. Crew are hand-pixelled figures that stand, haul, steer, or sit, and the ones on the near side stand in front of the sails. Images are cached by heading, wind, and pennant frame. At draw time each vessel bobs on the swell by whole pixels and, under way, trails a foamy V wake on the chart's own grid.
- `shipyard.py` holds the vessel types, each a short recipe built from the kit with a note on the evidence behind it. The voyage uses the castaway's raft and the jalba, the Red Sea's sewn-plank pilgrim and cargo ship: black oiled hull limed below the waterline, coir stitching, square palm-mat sails on two masts and a stern rudder. The yard also holds, ready for later voyages:
  - a Hanseatic cog (13th–14th century);
  - a Mediterranean nave with two lateens and quarter steering oars (13th century);
  - a Song ocean junk with battened sails (13th century);
  - a Portuguese caravela latina with the Order of Christ's cross on its sails (15th century);
  - a carrack with a high forecastle, a main topsail over a fighting top, and a lateen mizzen (late 15th–16th century);
  - a Venetian galea sottile with oar banks, a spur, and a stern awning (14th–16th century).

  Add a type with `@ship_type`.
- `market_art.py` paints the merchant's stall beside each market: an awning in the port's colours, the harbour behind, the merchant at his counter, and goods piled in front. It also writes his greeting from the day's prices.
- `terrain.py` paints the chart from its tiles: coasts, banded depths, fringing reefs, relief shading lit from the north-west, peaks, acacias, palms, and port towns.
- `ui.py` draws the chart frame with its degree scale, the helm dial, the ledger sidebar with the ship's log, and the market.

### Chart tiles

`map.txt` is a grid of tiles, one character each. Sailing only distinguishes land from water, so new terrain can be painted without changing how the raft handles. Use these tiles to chart any region of the world:

| Tile | Terrain |
| --- | --- |
| `~` | Open sea. Depth shades from the distance to land |
| `%` | Reef shallows. Navigable, painted as coral banks |
| `.` | Sand and coastal plain |
| `:` | Salt flat |
| `,` | Scrub and acacia |
| `"` | Fertile ground and palm groves |
| `^` | Hills |
| `A` | Mountains |
| `S` | Grassy upland steppe |
| `T` | Forest |
| `*` | Snow and high peaks |
| `@` | The raft's starting point, on water |
| `1` `2` `3` | Jeddah, Suakin, and Massawa piers, on water |

The chart labels use medieval Arabic names: Baḥr al-Qulzum for the Red Sea, al-Ḥijāz, Tihāma, Bilād al-Bujja, and al-Ḥabasha.

## Credits

The interface is set in [EB Garamond](https://github.com/georgd/EB-Garamond) by Georg Duffner, bundled in `assets/fonts` under the SIL Open Font License 1.1 (`assets/fonts/OFL.txt`).
