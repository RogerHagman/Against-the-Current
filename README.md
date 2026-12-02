# Against the Current

The game opens on a choice of waters: the Red Sea around 1300, or the Narrow Seas (the English Channel and the southern North Sea) around 1350. The seas are not joined yet, so each is a voyage of its own; pick one with Left and Right and Enter, or click it.

In the Narrow Seas you start on a raft off the North Foreland and trade between London, Brugge, Southampton, Calais, Harfleur, Bremen and Bristol in wool, wine, salt and Baltic goods, among tides, sandbanks and grey water. Not every port has everything: Calais, the wool Staple, has no shipyard, and Bristol has no counting house. The ships are the north's: the balinger, the cog and the hulk.

The first Red Sea voyage starts at anchor on a raft. Press Space to get underway, read the wind and current, and trade between five ports: Quseir in the north, Jeddah, Suakin, Massawa, and Aden beyond the strait of Bab al-Mandab. Trade your way up from the raft to a sewn ship of your own, sign on a crew, and put your savings with the Karimi merchants' counting house or into shares in the merchant ships that ply the same sea.

The game world is grounded in real geography and real ports. The chart is north-up, drawn from a [Natural Earth coastline](https://www.naturalearthdata.com/downloads/10m-physical-vectors/) with compressed distances, a widened east–west scale, and piers placed in navigable water. It is larger than the window: the view follows your ship, and M shows the whole chart.

## Food, water, and trade

You start with 1,000 coins, five food, and six water. One real second is one hour on the voyage clock. After getting underway, you alone use one food every 15 hours and one water every 10 hours at sea, including while anchored; a crew eats more (see below). Running out of either drains health.

Docking opens the port: up to four places along the quay, as tabs (click them, or use Left and Right). Each has a painted scene and a word from whoever keeps it.

- **Market.** Every port sells food, water, salt, cloth, and spices. Prices follow each port's stock against its demand, move with every unit you trade, and drift back toward the port's usual level a little each day as caravans and other ships come and go. Aden, where the India ships unload, has cheap spice and dear water; Quseir sends Egypt's grain and linen down the sea and pays well for pepper.
- **Shipwright.** Buy a bigger ship, with your old one taken in part exchange at a price that falls with the state of her hull. Buy lumber, or pay the yard to make the hull good. Each port builds what its yards know.
- **Inn** (the funduq, the merchants' inn of the period's ports). Sign on sailors from the day's pool for a fee, or pay them off. Buy a round to hear what another port is paying.
- **Counting house.** The Karimi house keeps your account in every port. Deposits earn 0.6% a day. It lends up to a limit set by your ship and your shares, at 1.5% a day; let a debt run far past the limit and the house takes your deposits and then your shares. You can also buy shares in the three merchant ships' ventures. When a ship comes in, she sells her cargo in the real market, and 70% of the profit is paid to the shareholders' accounts; a reef, pirates or spoiled bales cut the value of her shares.

Medieval Islamic law frowned on interest, so the period's houses usually framed their returns as a share of the profit of a partnership (a *qirad*). The game simply pays it daily.

Trade in lots of 1, 5, 10, or All (in the counting house, 100, 500, or 1,000 coins, or 1, 5, or 10 shares). Pick a lot with the chips or keys 1 to 4, then press B or S for a row's two actions, or click them. Hold Shift for All. Holding B or S keeps going. Below the table is a quote for your lot, or what the chosen row means.

## Ships and crew

| Vessel | Price | Hold | Stores | Crew | Rig |
| --- | --- | --- | --- | --- | --- |
| Castaway's raft | — | 16 | 18 | you alone | paddle and mat sail |
| Sunbuq | 3,000 | 32 | 30 | 3–8 | lateen |
| Jalba | 9,000 | 60 | 48 | 8–20 | two square mat sails |
| Markab | 20,000 | 120 | 80 | 18–40 | two square mat sails |
| Balinger | 3,000 | 32 | 30 | 3–8 | one square sail, and sweeps |
| Cog | 9,000 | 64 | 48 | 8–20 | one square sail |
| Hulk | 20,000 | 130 | 80 | 18–40 | one great square sail |

The first four sail the Red Sea; the balinger, cog and hulk are built in the Narrow Seas.

Only the raft has a throttle: you paddle with Up and brake with Down. A ship is worked by her sails. Up shakes out a reef and Down takes one in, through full sail, one reef, two reefs and close-reefed. The crew needs time to do it, more when the ship is short-handed, and the sidebar shows the reefing under way. No sail setting stops a ship: to stop, drop the anchor. A ship steers by the water flowing past her rudder, so with little way on she barely answers the helm; the raft turns on the spot. How hard the sails draw depends on the angle between your heading and the wind: square sails drive hardest with the wind behind and cannot sail much closer than a beam reach; the lateen points highest; the raft simply paddles. The sidebar shows how much of her sail is drawing. A keel stops a ship sliding sideways, so a ship crabs far less than the raft. Below her minimum crew a ship is slow and working her tires you; a full crew adds a little speed. Every four sailors eat and drink as much as you, and each is paid 6 coins a day at dawn. If you cannot pay, the unpaid desert. Bigger ships turn slower, shrug off harder shore strikes, and take more lumber to repair at sea.

Supplies have their own storage, and the cargo hold carries trade wares; both grow with a bigger ship (18 stores and 16 bales on the raft).

Paddling into strong headwinds and repeatedly using Read the Water build fatigue, which weakens paddling. At 40% hull or below, bailing a leak adds fatigue at sea, even at anchor. Use lumber to repair the hull. Coasting, anchoring with a sound hull, and resting in port reduce fatigue. Health recovers in port when you have both food and water.

## Run the prototype

From the project directory, create a Python environment, install Pygame Community Edition, and launch the game.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Run the rule checks and the headless play-throughs (they drive the real game loop with scripted keys, without opening a window):

```sh
.venv/bin/python -m unittest
```

The chart and interface are designed at 2560 × 1440. Resize the window to fit your desktop or press F11 for full screen.

| Key | Action |
| --- | --- |
| Up | Raft: paddle forward. Ship: shake out a reef |
| Down | Raft: brake. Ship: take in a reef. Only the anchor stops a ship |
| Left / Right | Steer |
| Space or A | Drop or raise anchor |
| C | Read the water around you |
| E | Dock when close to a pier, or cast off |
| T | Open or close the port while docked |
| Z | The close view: the water round the ship four times nearer, with towns drawn in full |
| M | The whole chart, with every port and ship |
| Left / Right or Tab in port | Market, shipwright, inn, counting house |
| Up / Down in port | Choose a row |
| 1–4 in port | Lot size |
| B / S in port | A row's first or second action (buy / sell, hire / pay off, deposit / draw, borrow / repay), or click it. Hold to repeat |
| Shift + B / S or click | As much as you can |
| R | Repair the hull with lumber |
| F11 | Toggle full screen |
| Enter | Restart after the ship breaks or you collapse |
| Esc | Close the port or quit |

In the opening menu, Left and Right choose a sea, Enter sets out, and Esc quits.

## The close view

Press Z to see the water around the ship at four times the chart's scale. This is how a fight will look, and it is the view for threading a passage between sandbanks. Ships are drawn twice their chart size.

Up close, you can tell from the ground what a port offers. A pier runs out to the anchorage from a stone quay, and the port's amenities stand on lots of their own:

- the shipyard on the shore, with a hull on its slipway;
- the market square with striped stalls and a market cross or a well;
- the counting house, stone-built under a stepped gable, with a coin sign;
- the inn with its tankard sign, or in the Red Sea a walled funduq round a courtyard.

Landmarks come next: a church or a mosque, a treadwheel crane on the quay, a castle. Houses fill the rest, gabled brick and timber in the north and flat-roofed coral stone in the Red Sea.

Around each town stand its industries, on the ground that suits them:

- windmills, cloth yards and vineyards on open fields;
- sheepfolds on the downs and moors;
- salt pans on the fens and salt flats;
- timber camps and charcoal clamps in the woods;
- mines and quarries in the hills;
- date and incense groves in the south;
- fisheries along the strand.

A town supports one industry, and another for every ten points of prosperity. Investment will add more.

Wind shifts during the voyage, and local currents move the raft through stretches of the Red Sea. Press C to watch the water for six seconds, either underway or at anchor. Local foam shows how the water is moving, and the helm reports the flow at your position. On the helm dial, the gilt needle shows your heading, the blue arrow shows which way the wind blows, and a teal arrow shows the current while you read the water. Every vessel flies a red pennant that streams downwind and flutters, rides the swell, and leaves a wake when under way. The speed readout is speed over ground in knots on the compressed game scale. Glancing off the shore at low speed is safe, but a fast strike damages the hull. The chart's frame carries a degree scale for whatever part of the sea is in view.

## Art and the chart

The look takes its cue from 16-bit seafaring games: a dense pixel-art chart, ships that read at a glance, and a navigator's desk of wood, brass, and parchment around it. Everything is drawn by code. The chart and its props are painted at one third of screen resolution and enlarged 3×, so every pixel is a 3 × 3 block.

- `ships.py` is the ship kit: materials, hull, rig and fitting builders, and the renderer. Hulls take bands of planking and seam styles (sewn stitching, clinker laps), pointed or transom ends, and posts, castles, rudders or steering oars. Rigs cover square sails, lateens and Chinese battened lugs. Each model is drawn at art resolution on a 2× grid, finer than the chart's 3×, so ships stay small on the map but keep dense detail: dithered shading between tones, hemmed sails, a glint along the rail, an outline and a curl of spray at the bow. The camera sits low and each heading is pulled toward the nearest side-on view, and each rig turns as one piece toward the viewer, so ships read in profile the way ship artists draw them. Crew are hand-pixelled figures that stand, haul, steer, or sit, and the ones on the near side stand in front of the sails. Images are cached by heading, wind, and pennant frame. At draw time each vessel bobs on the swell by whole pixels and, under way, trails a foamy V wake on the chart's own grid.
- `shipyard.py` holds the vessel types, each a short recipe built from the kit with a note on the evidence behind it. The Red Sea uses four: the castaway's raft; the sunbuq, a small sewn coaster with one raked yard (Ibn Battuta sailed in them; the rig is inferred from later craft); the jalba, the sewn-plank pilgrim and cargo ship with a black oiled hull limed below the waterline, coir stitching, square palm-mat sails on two masts and a stern rudder; and the markab, the Karimi merchants' great sewn ship with a roofed deckhouse aft. The yard also holds, ready for later voyages:
  - a Hanseatic cog (13th–14th century);
  - a Mediterranean nave with two lateens and quarter steering oars (13th century);
  - a Song ocean junk with battened sails (13th century);
  - a Portuguese caravela latina with the Order of Christ's cross on its sails (15th century);
  - a carrack with a high forecastle, a main topsail over a fighting top, and a lateen mizzen (late 15th–16th century);
  - a Venetian galea sottile with oar banks, a spur, and a stern awning (14th–16th century).

  Add a type with `@ship_type`.
- `market_art.py` paints the merchant's stall beside each market: an awning in the port's colours, the harbour behind, the merchant at his counter, and goods piled in front. It also writes his greeting from the day's prices. `port_art.py` paints the other three scenes in the same style: a sewn hull on the stocks with the shipwright's adze raised, the funduq's arcaded courtyard at dusk, and the money-changer on his carpet with his balance, coin, ledgers and strongbox. `north_art.py` paints the Narrow Seas' own four under a grey sky: a market stall under a shingled pentice with woolpacks, wine casks, a herring barrel and a steelyard; a clinker cog on the stocks beside a pit-saw and a pitch pot; an alehouse with a hearth, ale casks and a trestle table; and the Italian bankers' room with its chequered counting cloth, jettons and leaded window. The port screen picks the set by the sea's style.
- `seas.py` holds each sea as data: its chart, bounds, ports (what they stock, build and offer, their town's look and landmarks), currents, merchant ships, chart names, water colours, and the style its towns are built in. A new sea is a new `Sea` and a chart.
- `terrain.py` paints the chart from its tiles: coasts, banded depths, fringing reefs in warm seas and sand flats in cold ones, field strips and hedgerows, relief shading lit from the north-west, peaks, trees, and port towns with minarets or spires. Its `Camera` picks the part of the chart in view, easing after the ship and snapping to the 3× pixel grid.
- `close.py` is the close view. It repaints the chart's tiles at 28 art pixels a tile, in chunks of 8 × 8 tiles, a few per frame; until a chunk is ready, the chart's own painting stands in for it. Each chunk is built with whole-surface pygame operations: smoothscaled tile fields, noise, threshold masks and shifted blends. No pixel loop runs in Python. Every chunk is painted with a margin and sampled so that neighbours meet without a seam.
- `town.py` lays out each port for the close view and paints its buildings. `BUILDINGS` maps each building type to a painter. `INDUSTRIES` lists what each kind of ground can be put to, and `lay_out` places them by the town's prosperity and any investments. A new special building is a painter and a placement rule.
- `menu.py` draws the opening choice of sea.
- `ui.py` draws the chart frame with its degree scale, the helm dial, and the ledger sidebar with the ship's log. `port_ui.py` draws the port's four tabs.
- `vessels.py` sets what each ship carries, needs and costs, and the polar tables for each rig; `bank.py` holds the counting house's account and the merchant ventures.

### Chart tiles

`map.txt` is a grid of tiles, one character each. Sailing only distinguishes land from water, so new terrain can be painted without changing how the raft handles. Use these tiles to chart any region of the world:

| Tile | Terrain |
| --- | --- |
| `~` | Open sea. Depth shades from the distance to land |
| `%` | Shallows. Navigable; coral banks in warm seas, sand and mud flats in cold ones |
| `.` | Sand and coastal plain |
| `:` | Salt flat |
| `,` | Scrub and acacia |
| `"` | Fertile ground and palm groves |
| `^` | Hills |
| `A` | Mountains |
| `S` | Grassy upland steppe |
| `T` | Forest |
| `*` | Snow and high peaks |
| `F` | Open fields, ploughed in strips |
| `B` | Bocage: small hedged fields |
| `H` | Heath and moor |
| `f` | Fen and marsh |
| `D` | Chalk downs |
| `P` | Pinewood |
| `@` | The raft's starting point, on water |
| `1` to `7` | Port piers, on water, numbered as in the sea's port list |

The chart labels use medieval Arabic names: Baḥr al-Qulzum for the Red Sea, al-Ḥijāz, Tihāma, Madyan, Najd, al-Yaman, Ṭūr Sīnāʾ, al-Ṣaʿīd (Upper Egypt), Bilād al-Bujja, al-Ḥabasha, and Bilād al-Barbar for the Somali coast.

### Growing the world

`tools/extend_map.py` grows the chart region by region. It keeps the existing tiles as they are and classifies the new ones from real coastlines: a tile is water where its centre falls inside one of the region's sea polygons, given in longitude and latitude, and land of a kind chosen by simple regional rules (the granite of southern Sinai, the Red Sea Hills behind a sand plain, the Nile's fertile strip). The Red Sea block was grown north to Suez and Aqaba and east into the Gulf of Aden this way. To add the next region, add its sea polygons and land rules, grow the bounds, and update the sea's `bounds` in `seas.py`.

`tools/narrow_seas.py` draws `maps/narrow_seas.txt` from scratch in the same way: landmass polygons in longitude and latitude, tidal flats such as the Wadden Sea and the Goodwin Sands, carved river mouths (Thames, Solent, Severn, Zwin, Seine, Weser), and regional rules for the ground, whose edges wander with smooth noise. Its labels are the period's Latin: Mare Germanicum, Mare Britannicum, Anglia, Flandria, Normannia.

## Credits

The interface is set in [EB Garamond](https://github.com/georgd/EB-Garamond) by Georg Duffner, bundled in `assets/fonts` under the SIL Open Font License 1.1 (`assets/fonts/OFL.txt`).
