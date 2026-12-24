# Changelog

Every version of Against the Current, newest first. Each versioned commit adds its entry here.

A new feature or mechanic raises the middle number (0.18, 0.19); a fix to a released version raises the last (0.18.1, 0.18.2).

## 0.68.0 — 2026-12-24: A Windows version

- **A program of its own.** `tools/package_game.py` packages the game with its art and libraries as a folder that runs without Python. GitHub builds the Windows version for every pull request and every change to `main`, runs the tests on Windows and sails the finished game before keeping it. See [README.md](README.md#the-windows-version).
- **Packaged games paint their charts.** The chart cache was keyed on the painter's source file, which a packaged game doesn't carry, so it would have stopped at the first chart. It now goes by the version there.
- **The renderer check is Linux's alone.** It asks Python whether the graphics driver works. A packaged game has no Python to ask, so it would have started itself instead and then drawn in software.
- **Sharp on scaled screens.** The game tells Windows it handles the screen's scaling, so Windows no longer stretches and blurs the window.
- **An icon.** The window and the program carry the cog from Roger's ship painting.
- **Crash reports.** An error that stops the game is written to `crash.txt` beside the saves.
- `--benchmark --report FOLDER` writes the benchmark's report to a folder of your choice. Tests: `tests/test_packaging.py`, `tests/test_window.py`.

## 0.67.0 — 2026-12-14: At the helm and ashore

- **Helm and harbour.** A golden header and brass fittings frame the chart. The header shows the sea, weather, stores and accounts. Press **N** in close view to hide or show building names.
- **At the inn.** Merchants and sailors share news one item at a time. The old seadog tells his longer tales in passages. Revisit dated entries in the ledger and turn between notes without closing the reader.
- **Books ashore.** The chandler sells ledger bindings. At the chart house, browse three titles per page, read an illustrated excerpt from the first leaf and preview each binding before buying.
- **The shipyard.** The yard sells cannonballs for 5 coins each. The header shows the count beside lumber. Older saves start with zero.

## 0.66.1 — 2026-12-13: Steadier water under way

- **Close-view flicker.** Fast ships could outrun the painted water and make the whole sea flash between frames. The Z view now prepares waves ahead of the ship and keeps the visible water in place while the next patch arrives.
- **Map and cabin controls.** M opens the map empty-handed. Repeat 1 or 2 or click the instrument’s tray to put it down. I opens the cabin or boat, where the painted objects now have more shortcuts. The bunk, chest and coat or cabinet preview future features.
- **Regional waters.** All nine retraced 4× seas now have their own colours, coastal contours and sun glints on the sailing chart and in Z. Stockholm’s approach shows how to blend local water into a region. See [the water guide](docs/water.md).

## 0.66.0 — 2026-12-13: Three new ships at the yards

- **Ocean junk.** Aden sells this imported trader for 16,500 coins. Her three battened lug sails let her sail closer to the wind than a markab. She carries 96 bales and 76 units each of food and water.
- **Carrack.** Lisbon, Seville and Genoa offer the fleet’s largest merchant ship for 40,000 coins. Her hold takes 180 bales, with room for 130 units each of food and water. Carracks in earlier saves gain the extra space too.
- **Galea sottile.** Barcelona and Tunis sell this light galley for 11,000 coins. Hold **O** to row through a calm. With at least 16 sailors, hold **Shift+O** to sprint. The oars and stroke sounds quicken together. At 75% fatigue the crew settle back to a steady pace. At exhaustion they rest until fatigue falls to 90%.

## 0.65.0 — 2026-12-13: A closer look at the fleet

- **A redrawn fleet.** All 14 ships, from the raft to the largest sailing ships, share their new hulls and fittings across the sailing chart, coastal close view and ship portraits.
- **Ship viewer.** Press **V** at the opening menu to rotate and zoom in on any ship. Try different sail settings, watch the crew haul bowlines with **W**, or press **J** and then **K** to see the helm crew bring the ship about.
- **All hands to reef.** Press **Q** in the viewer. The captain signals from aft, deckhands take the lines and others climb to the yards. Sailors steer around fittings and one another, with footsteps matched to the distance they travel.
- **Deck sounds.** All hands and Ready about use captions and gestures for the orders. You hear waves, footsteps, ropes and sails without spoken dialogue.
- **Moving seas on the retraced 4× charts.** On the sailing chart and in the Z close view, waves run downwind, build in open water and ease in the lee of islands. Ships ride the swell. Strong winds bring breaking crests and spray. The existing sea-state rules still govern speed, fatigue and hull wear.

## 0.64.0 — 2026-12-13: Long-term fatigue

- **Worn down** (Roger): driving the crew at the end of their strength (fatigue at 100%) builds long-term fatigue, 3 points an hour, up to 60. It's shown as a purple band growing from the base of the fatigue bar, and ordinary rest won't lift the day's fatigue below it.
- It eases very slowly: 0.05 an hour under way, 0.25 at anchor and 0.6 alongside, and a full night at the inn takes off about a third (less in a poorer inn). `[worn]` in `data/weather.toml`.
- Worn down, the crew work slower and less well (Roger): she handles up to 18% worse at the full 60, on top of the day's weariness, so she trims, makes way and comes about less well.
- The fatigue bar's tooltip explains it. Saves keep it; older saves start with none.
- `Voyage.worn`, `wear_down`; `ui.gauge(base=...)`. Tests: `tests/test_worn.py`.

## 0.63.0 — 2026-12-13: The sea state

- **Waves** (Roger: small boats for shallow water, big sturdy ships for the ocean). Every spot at sea has a sea state, from calm through slight, moderate and rough to very rough. It's raised by the steady wind over the open water upwind of her (the fetch): under a weather shore the sea stays slight even in a fresh breeze, while far out it builds to its full height. Where the open water runs past an ocean edge of the chart (the North Sea's north, the Atlantic sides of Biscay, Iberia, Ireland and the Narrow Seas), the ocean's swell rolls in on top. `[sea_state]` in `data/weather.toml`.
- **Each ship rides a sea of her own** (`seas` in `data/ships.toml`): raft calm; færing slight; pescareza, sunbuq, jalba, markab and balinger moderate; cog and caravel rough; hulk and nave very rough.
- **In a sea too big for her** she loses 15% of her drive for each state above her own, and her crew tire faster. Two or more states above it (Roger's choice on the decision card), the waves work her seams too: her hull wears slowly, but never past a leak's edge by the waves alone. A small ship in calm or slight water is in her element and 6% quicker.
- The sidebar names the sea under the wind ("Sea moderate"), in red when it's too big for her, with a tooltip on how she takes it. The plate cautions "Sea rough for her · Keep under the land".
- `seaway.py`; `Voyage.sea_state`, `work_her_seams`. Tests: `tests/test_seaway.py`.

## 0.62.1 — 2026-12-13: The gale is the plate's to tell

- The words beside the compass no longer add "gale making up" or "storm coming" (Roger: it overflowed). The plate alone warns of a gale or storm on its way; the words name the steady wind and say whether it is rising or easing, both read from the same steady wind as before.

## 0.62.0 — 2026-12-13: The wind window on the compass

- Roger's new compass behaviour: a wedge-shaped window on the dial sits at the bearing the wind blows *from*, inside the rim and under the two insets. It is fixed to the compass card, so a south-westerly sits between S and W whatever her heading.
- Its fill shows the steady wind now (not the gusts) in five bands: near-calm, pale white (calm, light airs); light breeze, light blue (light, gentle, moderate); strong breeze, deep blue (fresh, strong); gale, light purple; storm, dark purple.
- While the wind is on its way into another band, rising or easing, the window's border blinks slowly in the coming band's colour. Only the thin border blinks, never the fill (Roger asked for the change under way only, not the navigator's forecast).
- `PaintedDials.draw_window`, `WIND_BANDS`, `wind_band`. Tests: every scale name falls in one band; the window sits where the wind comes from and blinks only on a change.

## 0.61.2 — 2026-12-13: The plate and the wind words agree

- The red plate warned of a gale while the words beside the compass said "Strong breeze" (Roger). The plate read the wind with its gusts and the gale the log had named, while the words read the steady wind. Now both read the steady wind. A gust past a gale's strength no longer turns the plate red, and while a named gale or storm builds, the words say so too: "Strong breeze, gale making up" or "Strong breeze, storm coming", beside the plate's "Gale making up" or "Storm coming".
- Test: the plate and the wind words name the same wind, in gusts and as a gale or storm builds.

## 0.61.1 — 2026-12-13: Roger's skill and job paintings

- The sidebar's eight skills (Read the water, Bowlines, Ready about, Plot the beat, All hands, Reef, Anchor, Repair) are Roger's new paintings on square tiles, as in his mock-up: dark oak while idle, navy (#172B45) while at work. Each is named underneath (Current, Bowlines, Tack, Beat, All hands, Reef, Anchor, Repair), and one at work shows its hours left, or Active. The pictures stay in colour; the tile alone tells idle from at work, so one painting per skill does.
- Envoy and rescue jobs show Roger's paintings (`assets/jobs/envoy.png`, `rescue.png`) at the guildhall and in the ledger, in place of the drawn ledger and heart. Freight and guild orders still show their ware.
- Test: the desk has a painting for each wareless job, and the job's icon names it.

## 0.61.0 — 2026-12-12: Reading the water pays

- **The tide** (Roger: reading the water should be worth using): in the tidal seas the flood and ebb set in open water. Reading (C) says which way the stream sets, whether it is fair or foul for her, and when it turns. While you read, the helmsman rides a fair stream for extra speed (up to 1.5 knots at springs in the Narrow Seas) and keeps out of a foul one, so it never costs you. `[tides]` in `data/weather.toml`.
- **Shoals:** 17 sandbanks and reefs across the seas (`data/shoals.toml`), plus the rutter's six and every reef or flats tile. While you read, the ones within sight are stippled on the chart with their names, and the helmsman keeps her clear. Sailing blind over one, she may take the ground, likelier at low water. Roger chose no hull harm: she lies aground until the rising tide lifts her off, or a few hours in a sea without tides. Space kedges her off in half an hour of hard work, and the plate says so in red. Just off, she won't ground again until she leaves the shoal water. A port's pilots bring her in clear of any shoal, and a raft draws too little to ground.
- **Signs of land:** muddy river water, gulls or weed tell of a harbour not yet on your charts, up to two and a half times sight away. The notice gives its direction and distance, not its name, and a query marks the chart roughly where it lies (off by up to a fifth of the way) until you sight it. This fits the port fog: it is how you find harbours you haven't seen.
- `waters.tide`, `turns_in`, `height`; `Voyage.tide_words`, `work_the_tide`, `shoals`, `shoal_here`, `shoal_signs`, `land_signs`, `sign_marks`, `take_ground`, `kedge`; `signs`, `aground` and `afloat` are saved (signs in degrees). `ui.draw_shoal`, `draw_sign`. Tests: `tests/test_reading_water.py`.

## 0.60.1 — 2026-12-12: Roger's painted icons, and a crowded title bar

- The last code-drawn icons give way to Roger's paintings, in the trade goods' style: the coins and the ledger, the lost venture's wreck, the awning, the ten skies in the title bar (sun, moon, sun and cloud, moon and cloud, cloud, rain, snow, storm, fog and the Red Sea's haze), and the anchored, docked and beating marks under the compass. His vinegar and remedies replace the stand-ins drawn in 0.53.2.
- They are 256-pixel paintings in `assets/goods/`, named after the icon they replace, so the game picks them up without any code change.
- The eight town shop signs Roger painted are kept in the project's art folder, not in the game: at the close view's 5 pixels they blur, and the drawn signs read better.
- **Nothing covers the stores:** docked at a port with a long name in weather with a long name (Castiglione della Pescaia, "Fair, some cloud"), the money was drawn over the food and water. When the bar can't hold everything even with the money's words, rates and figures shortened, the sea's name gives way in port; the port's name says where you are.
- **Two coins** (Roger: use both, situationally): the stack of coins stands for the purse, in the title bar and the ledger; Roger's lone florin marks a sum or a price: the account and the loan in the title bar, and the coin on the market's Buy and Sell and on the port's priced buttons.
- `Desk.title_rest` measures the least room the bar needs after the sea's name. Test: Roger's crowded bar at Castiglione keeps every part of the header apart.

## 0.60.0 — 2026-12-12: Iberia and the Strait traced at 4x

- The 584 × 320 tile chart has seven ports: Lisbon, Lagos, Seville, Ceuta, Málaga, Cartagena and Salé. Land covers 58.8% of the chart, with no reef tiles.
- The Guadalquivir now bends through the marshes from Bonanza past Coria to Seville. The 4x tracer still uses its fixed channel width.
- Salé’s quay now sits inside the Bou Regreg, reachable from the Atlantic.
- The regenerated chart check found 74,884 tiles reachable by ship and no chokepoints.
- The benchmark painted 50 blocks in 9.9 s at a peak of 189 MB. Frame times were 16.2 ms median, 17.4 ms p90, 23.8 ms p99 and 29.6 ms maximum. The hitch rate was 0.9%, and all metrics stayed within budget.

## 0.59.0 — 2026-12-12: The sandglass and the pilot’s rutter on the chart table

- Click the sandglass or press 3 once out of sight of port. The ship’s boy keeps it until your next fix, marking each intervening half hour with a cross between the hourly dots. Your dead-reckoning ring widens half as fast while he keeps time.
- Carry the Narrow Seas rutter to see three tidal races marked with dashed rings and six named shoals marked with stippled patches. The marks follow those waters across the edge of a neighbouring chart.

## 0.58.0 — 2026-12-12: The Western Mediterranean traced at 4x

- The 456 × 360 chart has eleven reachable ports and 98,759 tiles reachable by ship. Land covers 38.3% of the chart, with no reef tiles. The checker found no chokepoints, and every tile in the Bay of Biscay overlap matched.
- Added Aigues-Mortes and opened the Canal Viel approach through the lagoons.
- Moved Barcelona’s anchorage from the Llobregat mouth to the waters off the city beach.
- Moved Marseille’s anchorage east to the approach to the old harbour, the Lacydon.
- Moved Pisa’s anchorage to Porto Pisano and opened its lagoon entrance.
- Cut through the later El Fangar spit to approximate the medieval Ebro delta.
- Added Narbonne and opened a route through the Bages-Sigean lagoon.
- Added Arles and opened the Grand Rhône from the sea to the town.
- Added Castiglione della Pescaia at the mouth of Lake Castiglione.
- Added local markets for all four new ports, including Peccais salt at Aigues-Mortes and cloth at Narbonne.
- The benchmark painted 48 blocks in 11.1 s at a peak of 186 MB. Frame times were 16.1 ms median, 16.9 ms p90, 29.1 ms p99 and 41.0 ms maximum. The hitch rate was 1.8%, and all metrics stayed within budget.
- The costliest parts were `Desk.draw` (3.48 ms), `CloseView.draw` (2.32 ms), `main.present` (1.68 ms), `main.draw_chart` (1.65 ms) and `ships.render` (0.61 ms). The run took 28 s.

## 0.57.1 — 2026-12-12: The Limfjord, Strand and Hel on the 4x Baltic chart

- Enter the Limfjord from the Kattegat at Hals and sail west into the inner fjord. A sandbar at Thyborøn closes the passage to the North Sea.
- Sail around Strand, the low fen island of Rungholt, off the North Frisian coast.
- Round the tip of Hel to enter Puck Bay, now sheltered by a continuous sand spit.
- An older 4x save may place your ship on land if you saved on water that is now shore.

## 0.57.0 — 2026-12-12: Take up an earlier voyage on the 4x test

- Choose Continue or press F9 to find earlier voyages below the five save slots. The most recently set aside comes first. Each row shows the voyage summary and when you last saved.
- Scroll with the mouse wheel or move with the arrow keys. Click a voyage or press Enter to take it up. Press R or right-click to give it a name.
- Taking up an earlier voyage sets your current autosave aside and keeps the original copy of the voyage you chose. Docking or quitting saves your progress in the resumed voyage.

## 0.56.5 — 2026-12-12: renumber reads a fix as a fix

- `renumber_pr.py` decided feature or fix by comparing the branch's version with where it branched from. After a catch-up merge moved that point, a fix such as PR 83 (0.55.1, caught up to 0.57.1) read as a feature and took 0.57.0. It now goes by the number the branch first took: X.Y.0 is a feature, anything else is a fix.

## 0.56.4 — 2026-12-12: Clashing PRs are renumbered by code, even inside the workflows

- `archon workflow run renumber <PR number>` (`.archon/workflows/renumber.yaml`, `.archon/scripts/renumber_pr.py`) fixes a PR whose only clashes with main are `__version__.py` and `CHANGELOG.md`. It merges main in (never a rebase), takes the next number after main's (feature or fix, read from the PR's own bump), puts the PR's changelog entry on top renumbered, runs the tests, pushes, retitles the PR and merges it into `next`. It has no model step.
- Any other conflict, or a failing test, stops it before anything is pushed.
- feature and trace-sea run it themselves. Just before opening their PR, a `catchup` step merges main in and takes the next number if another PR merged while they worked. As their last step, a `sweep` fixes every open PR that GitHub says now clashes with main (`renumber_pr.py --all`), and reports any it can't fix.
- Changelogs are merged by whole entries (`.archon/scripts/changelog_merge.py`), never by git's line hunks, which could give one entry's bullets to another's heading. `to_next.py` uses it too.
- A PR's title now comes from the newest CHANGELOG heading, so a catch-up merge can't become the title.

## 0.56.3 — 2026-12-12: The dock hint shows only within reach of a pier

- The sailing footer offers E to dock only when the pier is close enough to reach over clear water. The hint stays hidden when you set out in open water on a traced sea.

## 0.56.2 — 2026-12-12: Archon workflows use smaller models where they can

- trace-sea: the checker and the data edits (and their fixes after review) run on Codex's mid model, Terra. The changelog entry runs on Luna, the small one. Sonnet looks at the port shots and reviews the edits. Opus keeps the history research.
- feature: Terra checks the plan. The build stays on Codex's big model, and Opus keeps the plan and the review.
- Both PR bodies are now written by a script (`.archon/scripts/pr_body.py`), with no model call: the newest CHANGELOG entry, the files changed, then each step's report.

## 0.56.1 — 2026-12-12: The 4x harbours trade their own wares

- The harbours that only the 4x charts have now trade their own wares, instead of borrowing their nearest market's at half stock:
  - Lynn: wool, grain, herring and salt out; stockfish, wine, Baltic timber and wax in.
  - Le Collet: the Bay of Bourgneuf's salt, and Poitou wine.
  - New Ross: wool, hides and grain.
  - Clonmines: lead from its mines, hides and herring.
  - Borgå: timber, tar, salmon and some furs.
  - Koporye: furs, wax, flax and hides.
  - The 4x Red Sea's harbours: Aydhab (spices, ivory), Yanbu (dates for Medina), al-Tur (dates) and Zeila (myrrh, frankincense, ivory and hides).
- Each of these wants salt, cloth and grain where it doesn't make them.
- A test checks that every port on any chart has wares of its own, and the trace-sea workflow is told to add wares for any port it creates.

## 0.56.0 — 2026-12-12: Port fog

- Only the ports of the sea you begin in are on your charts at first. Any other port comes onto them when she sails within about 15 miles of it ("Lynn in sight. It's on your charts now."), when you dock there, or when you take a job bound there.
- A port not on your charts has no label on the chart, the close view or the chart table, and a route can't be hooked onto it.
- A port named in talk at the inn or by a passing master is heard of: you know its name, but not where it lies.
- An older save keeps every port it knew: those you've docked at and every port of the seas you've reached.

Fixed:

- The guildhall opened slowly on the 4x charts, because it searched the chart for each job's route. It now uses the routes the merchant ships already sail.

## 0.55.0 — 2026-12-12: The sidebar's skills and the desk's book answer a click

- Every picture in the sidebar's row of active skills can be clicked as well as given by its key. A click on the reef picture takes in a reef; a right-click shakes one out. Each tooltip says so.
- The book on the chart table's desk opens the ledger, as L does. It glows under the pointer.

Fixed:

- Docking at one of the 4x charts' extra harbours (Lynn, Le Collet, New Ross, Clonmines, Borgå, Koporye) no longer crashes the market. Each now trades in its nearest market's wares, holding half that market's stock.
- A save where such a harbour's market was left empty gets its wares when you next reach that sea.
- A market with nothing on it greets you with a plain welcome.

## 0.54.0 — 2026-12-12: The chart table goes on across the seas, and docks you

- The chart table (M) is seamless. The seas you've reached lie round the one you're in, each at its true place by longitude and latitude. The wheel zooms out until all of them fit, and a drag carries on across them. Waters you haven't reached stay blank vellum, and no mark can be laid there. A reached sea that isn't painted yet this session is drawn plainly from its chart.
- A route can run on into the next sea. The helm steers to the seam, and her marks, track and reckoning carry over onto the new chart.
- Click on a port (or near it) to make it the route's end. The mark goes on open water by its pier, and she docks by herself when she arrives. A gold ring and pennant on the port, on the chart table and on the chart at sea, show where she's bound. Hovering a port with the straightedge shows the same mark faintly before you click. It works for marks laid in port too, taken up when you cast off.
- Saves keep the port a route is bound for.

## 0.53.3 — 2026-12-12: Archon steps share Codex's session

- In the feature workflow, fix, notes and pr_body now continue build's Codex session (`context: { resume: build }`). In trace-sea, refix and pr_body continue apply's. They already know the plan and the code, so they stop paying to read it all again. Claude's review stays a fresh session, so it is still a true second opinion.
- In those prompts the fixed instructions come first and this run's text comes last, so the start of each prompt is the same every run and stays cached.

## 0.53.2 — 2026-12-12: Painted vinegar and remedies

- The chandler's vinegar (a green-glazed crock with a cup of posca) and remedies (a linen bandage, a phial of tincture, a salve box and herbs) get painted icons in the goods paintings' style, in place of the old 8-pixel ones. The barber-surgeon's job uses the remedies painting too.
- Any icon with a painting of its own name in `assets/goods` now uses it, not only trade goods.
- `tools/icon_art/` holds the small painter that drew them, so they can be redrawn.

## 0.53.1 — 2026-12-12: Archon runs keep away from your saves

- `.archon/config.yaml` gives every Archon run its own saves and chart cache under `/tmp/against-the-current-archon/`, so an agent that starts the game to try a change can't write over your `voyage.json`. Something did on 12 Dec at 11:00, and the 1x import then copied a fresh raft.

## 0.53.0 — 2026-12-12: Saves can't be lost

- Every save first copies the file it replaces into a `Backups` folder, stamped with the time. The newest 12 copies of each save file are kept, then one a day for 30 days.
- Each voyage now carries an id. The autosave never replaces another voyage: if the file holds a different voyage, or a save from before ids that is a day or more further along, or a save that can't be read, it is moved into Earlier voyages first, whatever code asked to save.
- Taking up a save written by another version of the game keeps a copy named `voyage before <version>.json` in Backups, so an update that changes the save layout can always be undone.
- The new save is flushed to disk before it is swapped in.

## 0.52.0 — 2026-12-12: Your 1x voyage goes on at 4x

- `tools/import_1x_save.py` copies your 1x voyage into the first empty 4x save slot (or `--slot N`), so it goes on at 4x where it was: same sea, same port or spot at sea, same ship, crew, hold, books and merchants. Saves keep their places in degrees, so it is the game's own load and save, first on the 1x charts and then on the 4x ones.
- Where the finer 4x coast would leave her ashore, she is moved to the nearest open water; a docked ship is put at her port's pier; a merchant left ashore goes back to port and picks a fresh voyage.
- The 1x save is only read, and a 4x slot that holds a voyage is never written over.

## 0.51.1 — 2026-12-12: Lynn on the Narrow Seas

- Extended the Wash up the Great Ouse and added a port at Lynn.

## 0.51.0 — 2026-12-12: The Gulf of Finland traced at 4x

- The 384 × 224 Gulf chart has 6,351 tiles reachable by ship, 88.6% land and no reefs. All six ports are reachable, the checker found no chokepoints, and the Baltic overlap agrees on 99.91% of tiles.
- Extended the Neva approach through the delta and traced the river past the Okhta to Oreshek.
- Moved Reval’s quay into Tallinn Bay and confirmed that Reval and Narva both fly the Teutonic Order’s flag.
- Traced the Narva inland and moved its quay upriver to the falls.
- Added Swedish Borgå (Porvoo) and opened its river inlet to ships.
- Added a Novgorodian landing on the coast serving the inland fortress of Koporye.
- The benchmark painted 24 blocks in 4.5 s at a peak of 170 MB. Frame times were 16.2 ms median, 17.2 ms p90, 28.2 ms p99 and 62.4 ms maximum. The hitch rate was 2.0%, and all metrics stayed within budget.
- The costliest parts were `Desk.draw` (3.78 ms), `CloseView.draw` (2.42 ms), `main.present` (1.65 ms), `main.draw_chart` (1.43 ms) and `CloseView.paint_some` (0.69 ms). The run took 21 s.

## 0.50.0 — 2026-12-12: Ireland traced at 4x

- The 4x test uses Ireland’s traced chart (`maps/ireland_4x.txt`). Its 360 × 280 tiles include six ports. Land covers 14.2% of the chart, with no reef tiles.
- The chart check reached all six docks and counted 84,297 reachable tiles, with no chokepoints or other problems.
- Added the Barrow branch from Waterford Harbour and a dock at New Ross.
- Extended the Lee approach through Lough Mahon and moved Cork’s dock upstream towards the walled town.
- Extended the Shannon and moved Limerick’s dock upstream towards King’s Island.
- Opened both arms of Bannow Bay around Bannow Island and added Clonmines at the head of the bay.
- Moved Galway’s dock towards the medieval quay by the Spanish Arch.
- Restored the channel east of Inch in Lough Swilly. Inch and Bannow Island each occupy one land tile.
- Added tidal flats at the Fergus mouth to the Ireland section data. The 4x tracer does not draw flats.
- The benchmark painted 30 blocks in 5.3 s with peak memory of 171 MB. Frame times were 16.1 ms median, 16.7 ms at p90, 18.2 ms at p99 and 21.0 ms maximum. The hitch rate was 0.0%, and all measurements stayed within budget.
- The costliest calls were `Desk.draw` (3.31 ms), `CloseView.draw` (2.29 ms), `main.draw_chart` (1.64 ms), `main.present` (1.48 ms) and `ships.render` (0.76 ms). The benchmark took 22 s.

## 0.49.0 — 2026-12-12: The Bay of Biscay traced at 4x

- The 4x Bay of Biscay chart spans 416 × 320 tiles, with 42.2% land, 75,115 tiles reachable by sea and no reef tiles.
- Routed the Adour from Bayonne to its medieval mouth at Vieux-Boucau. The river merges with the sea along part of its course at this scale.
- Moved Bayonne’s dock inland to the southern end of the Adour channel.
- Opened the Dain behind Bouin towards Machecoul, making Bouin an island.
- Added Le Collet as the eighth port on the 4x chart, serving the Bay of Bourgneuf salt trade.
- Opened the Gulf of Brouage east to the anchorage at Broue.
- Extended the Sèvre Niortaise from the Anse de l’Aiguillon to Marans.
- Opened Aveiro’s medieval bay through the later sand spit.
- Moved A Coruña’s dock into the ría.
- Moved La Rochelle’s dock from the approach by Ré to the harbour.
- Opened the Minho mouth and connected its inner pool to the sea.
- Opened two passages that were too narrow for a ship’s hull, one east of Île de Ré and the other through the Pertuis de Maumusson by Île d’Oléron. After one re-trace, the checker found no chokepoints or seam problems. All 6 tests and 23 subtests passed.
- The benchmark painted 35 blocks in 5.7 s and peaked at 177 MB. Frame times were 16.1 ms median, 16.7 ms at p90, 17.1 ms at p99 and 20.6 ms maximum, with 0.0% hitches. The run took 22 s.
- The largest measured costs were `Desk.draw` (3.18 ms), `CloseView.draw` (1.94 ms), `main.draw_chart` (1.44 ms), `main.present` (1.32 ms) and `ships.render` (0.63 ms). All stayed within budget.

## 0.48.0 — 2026-12-12: The Narrow Seas are traced at 4x

- The 4x chart covers 584 × 320 tiles, with 57.7% land and no reef tiles. Its ten ports are London, Brugge, Southampton, Calais, Harfleur, Bremen, Bristol, Newcastle, Dublin and Chester.
- Opened the Marsdiep south of Texel, where ships had to sail 32 tiles to cross a six-tile gap. Both checks passed after the channel was traced again.
- Restored the Zuiderzee from the Wadden Sea to the IJ, Harderwijk and Kampen, with Wieringen as an island.
- Opened the Wantsum from Reculver to Pegwell Bay so ships can sail inside Thanet.
- Opened the Maas past Brielle to Dordrecht along the northern edge of the Grote Waard.
- Opened the Lauwerszee inlet and its approach to Dokkum.
- The benchmark painted 50 blocks in 8.2 s at a peak of 189 MB. Frame times were 16.1 ms median, 16.8 ms at p90, 18.5 ms at p99 and 24.3 ms maximum, with 0.0% hitches and nothing over budget.
- The costliest parts were Desk.draw (3.24 ms), CloseView.draw (2.16 ms), main.present (1.37 ms), main.draw_chart (1.34 ms) and ships.render (0.61 ms). The run took 27 s.

## 0.47.0 — 2026-12-12: The North Sea traced at 4x

- The 4x North Sea chart (`maps/north_sea_4x.txt`) spans 480 × 280 tiles, with 15.7% land and 107,717 tiles reachable by sea. Its ports are Leith, Aberdeen, Kirkwall and Bergen.
- The sailing check found six passages too narrow for the hull. Channels now follow existing water east of Yell, through Yell Sound, through the outer skerries northwest of Bergen, around southern Askøy, on the southwest approach to Bergen and between Eday and Sanday. After the re-trace, the checker found no chokepoints and all 6 tests and 23 subtests passed.
- Opened Karmsund at its northern end so ships can follow the sheltered route past Avaldsnes.
- Moved Bergen’s port to Vågen and replaced the east–west approach with a channel from the north through Byfjorden.
- Reopened Loch Spynie to the Moray Firth near Lossiemouth.
- Moved Aberdeen’s port into the Dee estuary and opened the approach to Shore Brae.
- Extended the Tay channel past Dundee to Perth’s medieval harbour.
- Reopened the Loch of Strathbeg inlet to Rattray.
- The benchmark painted 40 blocks in 6.4 s and peaked at 178 MB. Frame times were 16.1 ms median, 16.8 ms p90, 19.7 ms p99 and 32.5 ms max, with a 0.3% hitch rate. All measured budgets passed in the 23 s run.
- The costliest calls were `Desk.draw` (3.37 ms), `CloseView.draw` (2.02 ms), `main.draw_chart` (1.83 ms), `main.present` (1.37 ms) and `ships.render` (0.91 ms).

## 0.46.2 — 2026-12-12: Codex builds, Claude reviews

- `feature.yaml`: Codex now builds, fixes, writes the changelog and the PR body; Claude plans and reviews Codex's diff. Codex still checks the plan.
- `trace-sea.yaml`: a second opinion after Codex's edits: Claude reviews the data changes (`review`), Codex fixes what is real (`refix`), then tests and commit. The PR body carries the review.

## 0.46.1 — 2026-12-12: Archon's PR step finds its body

- trace-sea and feature write the PR body to Archon's `$ARTIFACTS_DIR` instead of `.git/`, which in a worktree is a file, not a folder, so the North Sea run failed at its PR step. `open_pr.sh` now stops with a clear message if the body is missing.

## 0.46.0 — 2026-12-12: Zoom and pan the chart

- **The wheel zooms the chart.** At the chart table, an open boat's chart board or the raft's chart in hand, the mouse wheel zooms in up to four times and back out to the whole sea. The spot under the cursor stays where it is. While the chart is open the wheel never reefs, even over the tool tray. Everywhere else it reefs as before.
- **The middle button pans.** Hold it down and drag to move about the chart when zoomed in. The view stops at the edge of the sea.
- **Everything follows the zoom.** The rhumb lines are inked on the chart, so they zoom and pan with it. Marks, the pricked track, ports and the dividers land true at any zoom, and the dividers read the same miles and hours. Pricks, port dots and labels keep their size, and the ring showing how far your reckoning may be out grows with the chart. Zoomed in, the chart's pixels stay crisp, and the straightedge, pencil line and dividers stay on the vellum. The dividers' reading always stays in view.
- **The whole sea again.** The chart opens on the whole sea each time you open it, and when you sail into another sea.

## 0.45.11 — 2026-12-12: The gate's text box is read

- trace-sea's fix step and feature's build step now read what you type in the gate's text box (`$decide.output.text`, `$approve.output.text`), and your note wins: "skip 3, put Bergen inside Vågen" is followed. Keep with a note does only what the note asks.
- `to_next.py` keeps the higher version when `next` and the branch disagree, so a fix made after a bigger release can't pull `next`'s number back.

## 0.45.10 — 2026-12-12: Archon worktrees find the Python

- `.archon/config.yaml`: Archon gives each run a fresh worktree with only tracked files, so `.venv/bin/python` was missing and trace-sea failed at its first step. `worktree.linkFiles` now links `.venv` in every new worktree to your checkout's.

## 0.45.9 — 2026-12-12: Codex does the trace work, Claude does the history

- `trace-sea.yaml`: Codex now fixes check failures, writes the changelog, applies the geography fixes and writes the PR body. Claude researches how the sea's coasts looked around 1350 (storm floods, silted harbours, lost islands, the sounds ships used) with web sources, and lists each difference with lon/lat, the fix and its source. Claude still looks at the screenshots; the briefs and the metrics record stay on haiku.

## 0.45.8 — 2026-12-12: Archon runs side by side

- Archon gives each run its own worktree, so a trace and a feature can run at once. `to_next.py` now merges on a detached checkout instead of a shared `next-local` branch, which two worktrees could not both hold, and if another run pushed `next` first it fetches and merges again (up to three tries). Dropping a run no longer switches to `main`, which another worktree may hold.

## 0.45.7 — 2026-12-12: Fixed steps in the Archon workflows are code

- `feature.yaml`: the branch, the test check, the version number, opening the PR, the merge into `next` and the closing summary are now bash steps instead of prompts. They give the same result every time, cost nothing, and can't skip a rule. Prompts still plan, build, review, fix and write the words.
- A `tests` step runs the whole suite after the fixes; a red suite stops the run before any PR.
- `.archon/scripts/`: `bump_version.py` (feature or fix), `open_pr.sh` (always adds the `Archon-Run` line, so the KPI cards count the PR) and `to_next.py` (merges into `next`; settles version and changelog conflicts, aborts on any other).
- `trace-sea.yaml` the same way: trace, bench, screenshots, the version number, tests and commit (`commit_release.py`), PR, `next` and the summary are bash. Prompts still fix check failures, look at the screenshots, check the geography, apply fixes and write the words. The trace starts from `origin/main`, so a messy local main no longer matters.
- The test command at the end of both now checks out `next` first, so your main stays clean.

## 0.45.6 — 2026-12-12: The feature workflow loads

- `feature.yaml`: the approval gate's option `build_codex` is now `build-codex`, because Archon wants option ids in kebab-case and refused to load the workflow.

## 0.45.5 — 2026-12-12: A feature workflow for Archon

- `.archon/workflows/feature.yaml`: `archon workflow run feature "<what you want>"` plans the change with Claude and has Codex check the plan. You approve a short brief. Claude then builds the change with tests, Codex reviews the diff and Claude fixes what is real. The workflow writes the version, changelog and README notes, and you keep or drop the result. A kept change becomes a PR, carrying an `Archon-Run` line for the KPI cards, and goes onto `next`.

## 0.45.4 — 2026-12-12: Archon KPIs for every project

- `tools/archon/` holds a pack that isn't tied to this game: the `kpi-prs` workflow and four cards (PRs merged, Merge rate, Cost per merged PR, Share of lines that are tests). `tools/archon/install.sh` installs both into `~/.archon/workflows`, so they show for every project and under All projects. Then run `archon workflow run kpi-prs 30d` in a project.
- `kpi-prs` counts a pull request when its body has an `Archon-Run: <run id>` line. It records opened, merged or abandoned, plus lines and test lines added, and ties each record to that run, so Archon can put the run's cost against the PR. The trace-sea workflow now writes that line.

## 0.45.3 — 2026-12-12: No more straits a ship can't pass

- **A chokepoint check.** `tools/check_traced.py` (run by tests/test_traced.py and by every trace-sea run) now finds straits that are water on the chart but too narrow for a ship's hull, where the way round is long: three times the straight line and 25 tiles more. For each one it reports the middle and both mouths in lon/lat, so the fix step can carve a channel from mouth to mouth.
- **The 4x Baltic opened up.** Guldborgsund is carved out to both mouths, so a ship can sail from the Lübeck side up to Zealand (Roger got stuck there). Fehmarnsund is opened between Fehmarn and Wagrien. Sounds through Stockholm's skerries, the Åland islands past Mariehamn and the Turku archipelago are opened too.
- **The 4x Red Sea:** the inner passage behind the reefs south of al-Wajh is opened.

## 0.45.2 — 2026-12-12: Tracing stats on Archon's Metrics page

- Archon's Metrics page only shows metric records that workflows write, and cards a workflow pack declares. It never counted our PRs on its own. The trace-sea workflow now ends with a `record` step. That step writes one record each for: the run, a sea kept or dropped, the PR opened, geography problems found and fixed, paint seconds, and frame P99.
- `.archon/workflows/atc/.shared/metric-views.json` declares five cards: Seas traced, Cost per sea, Geography fixed, Frame P99 and Paint time.

## 0.45.1 — 2026-12-12: The tracing PR tells the whole story

- The trace-sea workflow's PR step now gets Codex's geography notes, what the fix step changed and could not change, and the benchmark, so the PR no longer says no fixes were made when they were.

## 0.45.0 — 2026-12-12: The Baltic traced at 4x

- **The Baltic is traced at 4x** (maps/baltic_4x.txt, by `python tools/trace_sea.py baltic`): 680 × 320 tiles from Natural Earth's coastlines, 84,147 of them reachable by sea, with land 57.8% of the chart. On the 4x test the Baltic now sails on this chart.
- **Its ports:** Lübeck, Copenhagen, Visby, Danzig, Riga, Stockholm, Kalmar and Hamburg.
- **Checks:** tools/check_traced.py found no problems and tests/test_traced.py passed (6 passed, 21 subtests).
- **Fixed for c. 1350 after Roger's review** (river and strait channels and port places in tools/baltic.py, re-traced and re-checked with no problems):
  - The Peenestrom is open past Wolgast, so the Szczecin lagoon can be reached from the Greifswalder Bodden.
  - The Curonian lagoon opens to the sea at Memel. The spit stays on the west side of the approach.
  - The Vistula lagoon is restored behind its spit, from Elbing to Königsberg, and the Balga passage (in use from 1311) opens it to the sea.
  - Guldborgsund is open from Guldborg past Nykøbing to the south.
  - Langeland is whole again. The channel to Smålandsfarvandet no longer cuts across Tranekær, so ships sail round the island's northern tip.
  - Ven and Saltholm are islands again: the Sound's channel runs west of Ven and stops before Saltholm.
  - Danzig's dock has moved up the Vistula mouth to the Motława, about 1.5 km from the medieval waterfront instead of 12 km.
  - Kalmarsund's channel no longer splits Öland lengthwise. Kalmar's dock is on the mainland side, about 3 km south of the castle.
  - Riga is reached by the Vecdaugava past Dünamünde, and its dock is upriver, about 1.5 km from the Rīdzene harbour.
  - Copenhagen's harbour is open between Zealand and Amager, with its dock at Gammel Strand.
  - The Trave is carried up to Lübeck's old-town island, and the dock lies about 1.5 km from the waterfront.
- **Benchmark** (tools/bench_sea.py): painted in 9.6 s at a peak of 194 MB, 55 blocks. Frames: median 16.1 ms, p90 16.7 ms, p99 17.7 ms, max 21.5 ms, no hitches, nothing over budget. The costliest parts: Desk.draw 3.29 ms, CloseView.draw 2.29 ms, main.present 1.36 ms, main.draw_chart 1.36 ms, CloseView.paint_some 0.77 ms. The run took 28 s.

## 0.44.4 — 2026-12-12: The tracing gate loads, really

- A comma in the "fix" option's label split it in two, which Archon refused ("'wait' Invalid input"). The label is now quoted.

## 0.44.3 — 2026-12-12: The tracing gate loads

- The trace-sea review gate no longer asks for a free-text answer, which Archon 0.19 refused to load ("'wait' Invalid input"). The gate offers keep, fix first or drop.

## 0.44.2 — 2026-12-12: The tracing workflow opens its own PR

- `.archon/workflows/trace-sea.yaml` now finishes the release itself after Roger's review: it bumps the version and writes the changelog and README notes, commits, pushes a branch, opens the PR (never merges it) and merges the branch into `next`. Runs show up in Archon's Metrics.
- The review gate shows the version the trace will get, and it can keep the trace, fix it first, or drop it, which deletes the branch.

## 0.44.1 — 2026-12-12: Smoother frames on the 4x test

- **No pause on the first Z:** the close view is built while the sea loads, not the first time you press Z, which held that frame up for about 150 ms.
- **The sidebar's portrait waits its turn:** a new picture of your ship (6–7 ms to draw) is drawn on a frame after one where the chart drew no new ship image, or at most six frames late while she turns without pause. The close view now also notices a portrait drawn that frame and lets its painting of the land wait, so the two no longer pile into one 20 ms frame.
- **The footer is fitted once:** its keys were measured afresh every frame to see which words fit (about 270 measurements, half a millisecond). The fit is kept now by the keys and the room, and worked out again only when either changes.
- **The moving water in one sweep:** each block's wave crests are held as numpy columns, so a frame picks out the ones in view and on the swell at once instead of crest by crest. The same crests are drawn.
- **The compass dials turn by the degree:** the course needle and wind markers are turned to the nearest whole degree, and each turning is kept (the last 96 shown), instead of turned smoothly afresh every frame.
- **The close view composes less:** its art is scaled straight into the view, and only the part of the ship layer with ships on it is scaled up and laid over, where every frame used to make and blend a whole-view layer that was mostly clear. The same pixels, cropped at the edges as before.
- **Ship images drawn quicker:** a new ship image places all of her points, outlines, depths and face normals at once in numpy, instead of one point at a time. Every figure comes out as before, so the images are the same pixel for pixel; a cog's chart image takes about 3.4 ms instead of 4.4.
- **Nothing drawn under the chart table:** with M open, the chart or close view beneath it (water, land, ships, weather) was drawn every frame and then covered. It isn't drawn now; the chart's blocks are still readied ahead of the ship.
- **The merchants' routes found quicker:** loading the 4x Red Sea spent over five seconds working out the routes between its ports; it takes under one now. Each port's search for the others is taken up where it stopped instead of begun afresh, and a long line is tested in one numpy sweep, the same points as before. The routes are the same, tile for tile.

## 0.44.0 — 2026-12-12: Tracing the world a sea at a time

- **Any sea can be traced at 4x** (Roger: "a workflow we can run many times as we build the rest of the world map"). `python tools/trace_sea.py <sea>` traces a sea from Natural Earth's coastlines. Each sea is one entry in data/traces.toml, so adding a sea means adding data, not code. The European seas are traced on their shared grid split four ways, so neighbours meet exactly at their seams. Window, ports, launch point and river channels come from each sea's section, and the ground carries over from its hand-drawn chart. On the 4x test, a European sea sails on its traced chart once that chart exists, with its currents scaled to match. Seas not yet traced stay as they are. The Red Sea now traces through the same tool, to the identical chart.
- **Checks for every traced chart** (tools/check_traced.py, tests/test_traced.py):
  - size within its tile budget
  - every port marked once
  - the game loads the chart
  - every port can be reached from the launch point
  - the launch point is in open water
  - currents start on water
  - names sit on the right ground
  - overlapping neighbours agree on land and water
  - no random numbers, and tracing again draws the same chart
- **A per-sea benchmark** (tools/bench_sea.py): paint time, peak memory and frame times, held to the sea's budget. `main.py --benchmark --sea <key>` sails any sea from its launch point.
- **Screenshots of every port** as the game draws them (tools/port_shots.py).
- **An Archon workflow** (.archon/workflows/trace-sea.yaml) chains the steps: trace, check, benchmark, screenshots, then Codex reviews the geography and you get a brief at the gate (keep, fix then keep, or drop). Kept work is committed on a trace-<sea> branch. Tools need `pip install -r requirements-tools.txt` and the data from `python tools/fetch_natural_earth.py`.
- **Fixes:** Bilād al-Barbar's name now sits on the Somali shore rather than in the Gulf of Aden, a misplacement the new checks found. The 4x Red Sea's launch point keeps two tiles of water all round.

## 0.43.0 — 2026-12-12: Save slots on the 4x test

- **Five save slots beside the autosave** (Roger), on the 4x test first (`--test-4x`). F5 opens the slot panel: click a slot to save into it. A slot that holds a voyage asks first ("Click again to write over it"), and the autosave can't be saved into. F9, and Continue on the opening menu, open the same panel to take up any saved voyage. Each save is named for where she is ("Cog off Jeddah, 14 Apr"). R or a right-click renames one: type, Enter keeps it, Escape leaves it as it was. Docking and quitting still write the autosave. The normal game keeps its single save for now.
- **The benchmark sails the 4x Red Sea** when run with `--test-4x` (`python main.py --test-4x --benchmark --headless`), in open water off Jeddah. Its report is named benchmark-<version>-4x-....
- **Under the hood:** save.SLOTS, slot_path, slots, rename, default_name, and a "name" in each save. A save's previous copy is now kept per file (slot 2.previous.json), so slots never overwrite the autosave's. slots_ui.SlotPanel. 643 tests.

## 0.42.0 — 2026-12-12: The 4x world on trial, the captain's cabin and a painted sidebar

### Playing

- **The 4x test** (Roger): `python main.py --test-4x` plays the Red Sea on tiles a quarter the size, so voyages take about four times as long. The chart is traced from real coastlines (Natural Earth, public domain): true to shape at 476 × 684 tiles, about 1.65 nm each, with the real islands and reefs. Four ports join it on this chart only: ʿAydhab, Yanbuʿ, al-Ṭūr and Zaylaʿ. It saves in a "4x test" folder and paints into its own cache, so your own voyage is never read or written. Without the flag the game plays the seas as before.
- **The captain's cabin and chart table (M)** (Roger's paintings): M opens your cabin, and clicking its table sits you at the chart table. Lay a course with the straightedge along the 32 rhumb lines, measure with the dividers, see the marteloio's boards for a leg into the wind, and watch your reckoning's ring widen. Sail a course as reckoned and the crew takes heart. Finer ships have finer cabins in four tiers. Open boats have their own views and a chart board, and the raft has rough ones. It works in port too, and the helm takes up the course when you cast off.
- **A painted sidebar** (Roger's art): panel, rope dividers, helm plates set in Source Serif, and a compass with cardinal windows showing the wind relative to the ship. A row of the **ship's rooms** opens the painted hold (empty, half-full or full, with hatch, rations and ledger to click) and the captain's cabin. A row of **active skills** shows small round pictures, grey while idle and in colour when the crew is at it.
- **The header holds the stores** as icon and figure: lumber, food and water. It fits in port ("Docked"), and the money's words and rates give way when it's crowded.
- **Tooltips** for everything in the header and every skill. Food and water show the days left and how fast they go. The weather shows how hard the heat or cold bites and what eases it (ale, wine, vinegar, the awning).
- **Repairs take time** (Roger): mending the hull takes a few hours, even under way. A new mast takes most of a day and only at anchor. Carpentry speeds both.
- **Plan a route on the whole chart.**

### Under the hood

- The chart painter is numpy and paints in blocks of 64 × 64 tiles (chart_blocks.py), kept on disk and held in memory only around the view. Every noise, border and prop is placed by its longitude and latitude, never by a seed. The game now needs numpy.
- Save format 2 keeps places in degrees, so a voyage survives a change of grid. Older saves still load.
- tools/trace_red_sea.py traces a chart from Natural Earth. `[[red_sea_4x]]` ports in ports.toml are read only on the 4x test. seas.tiles_of stretches current directions for a true-shape chart. chart_table.py, hold_scene.py, ui.sidebar_art, Desk.tips, Voyage.mending. 640 tests.

## 0.41.1 — 2026-12-10: Casting off bow to the sea, lists in pages, and open inlets

- **Casting off bow to the sea** (Roger): when you leave a port your ship is turned about alongside the quay, so she sails out the way she came in, instead of clawing round in the harbour and hitting the quay doing it. If her way in doesn't lead back to open water (she came in at an angle), she takes the nearest heading that does.
- **The chancery's report in pages:** with nine seas it holds more realms than fit, and ran over the news line and the footer. It now shows as many as fit, with ◀ ▶ arrows and "Realms 1–16 of 24" under them.
- **Lists in pages everywhere they can overflow** (Roger): a long list now shows a page at a time with ◀ ▶ arrows (and Page Up / Page Down), instead of being cut off or squeezed:
  - **Port tabs:** lists were cut off at nine rows. Now the warehouse (one row per ware, so it can run long), the guildhall, the inn's officers, the counting house's industries and its shares turn pages, with the arrows at the foot by the town's line.
  - **The hold:** with many kinds aboard, its rows used to close up until they were unreadable. They keep their size now, and turn pages.
  - **The ledger:** the Investments page's ships page through two columns at a time, where the last place used to sum "and N more". The Jobs page's realms that know you page too. "Sea by sea" goes one line a sea when nine don't fit with notes.
- **Inlets you can sail into** (Roger: "places you can't get in, like where Oslo will one day be"): a pass over every chart for firths, fjords and sounds that opened on the sea but were too narrow for a ship. Now open:
  - **The Baltic:** the Oslofjord up to where Oslo will stand, the Little Belt past Middelfart, Smålandsfarvandet between Lolland and Zealand, the Strelasund behind Rügen, the Moonsund behind Muhu, and the Ems mouth.
  - **The North Sea:** the inner Moray Firth towards Inverness, the Firth of Tay past Dundee, and the upper Forth towards Stirling.
  - **The Narrow Seas:** the Humber up to Hull, the Ems into the Dollart, and the Elbe mouth past Cuxhaven.
  - Lakes stay closed as they should: Vänern, Vättern, Mälaren, Ladoga, Peipus and Ilmen. So do Loch Linnhe and the Clyde, which the North Sea chart only shows the far ends of.
- **Under the hood:** `Voyage.seaward()` gives the heading she casts off on. A test casts off from every port in the world and checks she has a clear run ahead; `PortScreen.report_page`, `report_pager` and `report_bottom`; `PortScreen.page`, `pager_rects`, `turn_page`; `HoldPanel.entries`, `per_page`; `LedgerPanel.draw_pager`, `shares_page`, `name_page`. The new channels are in tools/baltic.py, north_sea.py and narrow_seas.py, carved into the existing maps without re-rolling the land; a test checks every inlet joins the open sea. 621 tests.

## 0.41.0 — 2026-12-09: The new seas

### Playing

- **Four new seas** on the European chart, each a choice on the opening menu and joined to its neighbours, so you can sail on into them:
  - **The North Sea** (north of the Narrow Seas and west of the Skagerrak): Leith and Aberdeen under the Kingdom of Scotland, Kirkwall in Orkney and Bergen under the Kingdom of Norway.
  - **Ireland** (west of the Narrow Seas): Waterford, Cork, Limerick up the Shannon and Galway, under the English crown. Its south edge holds like a shore: Biscay is reached by the Narrow Seas.
  - **The Gulf of Finland** (east of the Baltic): Reval and Narva (the Teutonic Order), Viborg (Sweden) and Novgorod at the Neva's mouth, the Republic of Novgorod's.
  - **The Western Mediterranean** (east of Iberia): Barcelona and Valencia (the Crown of Aragon), Marseille (Provence), Genoa, Pisa, and Tunis and Bougie under the Hafsid sultan.
- **New ports on the old charts:** Newcastle up the Tyne, Dublin and Chester up the Dee on the Narrow Seas, and Hamburg up the Elbe in the Baltic.
- **Eight new realms**, with their flags, treasuries, rivals and garrisons: Scotland, Norway, Novgorod, Aragon, Provence, Genoa, Pisa and the Hafsids. New rivalries: Scotland and Norway, Sweden and Novgorod, the Order and Novgorod, Genoa and Pisa, Aragon and Genoa, and Aragon and Genoa each against the Hafsids. Every realm's treasury now holds about two months of its upkeep.
- **Twenty new goods, seventy wares in all** (Roger's list and paintings): **sea coal** (Newcastle), **hopped beer** (Hamburg, Bremen; no Muslim port buys it), **train oil** (Bergen; nor this), **whetstones** (Bergen), **salted salmon** (Waterford, Galway), **frieze** (Dublin), **hides** (Galway, Dublin), **slate** (Chester), **flax** (Reval, Narva), **potash** (Viborg), **walrus ivory** and **caviar** (Novgorod), **red coral** (Barcelona, Tunis, Pisa; wanted by the Red Sea), **paper** and **soap** (luxuries: Valencia and Marseille) and **Saharan gold dust** (precious: Tunis, Bougie). Older goods gained markets in the new ports, and every new good has buyers.
- **Four new unique goods:** **white gyrfalcons** (Bergen, in spring, once you have sold 30 bales there), **Irish wolfhounds** (Galway, thriving, sold 30), **Novgorod sables** (Novgorod, in winter, sold 40) and **Carrara statuary** (Pisa, with a quarry, when the town is rich).
- **The Mediterranean look** (Roger's paintings): Barcelona, Marseille, Genoa and Pisa hang the 27 Mediterranean scenes in every building, by the town's prosperity and the warehouse's stock, and the inn's back room has its own five: the empty table, a sailor, a merchant and the seadog twice. Genoa and Barcelona keep chart houses.
- **The opening menu** fits nine seas: five cards to a row, and with more than five seas the cards go compact, with a smaller chart and a shortened blurb.

### Under the hood

- `tools/north_sea.py`, `tools/ireland.py`, `tools/gulf.py` and `tools/western_med.py` draw `maps/north_sea.txt`, `maps/ireland.txt`, `maps/gulf.txt` and `maps/western_med.txt` on the European grid. The Narrow Seas and Baltic charts kept their tiles: only the new channels' water and the new markers were merged in. Port markers now run `1` to `9` and then `0`.
- `seas.py`: `NORTH_SEA`, `IRELAND`, `GULF`, `WESTERN_MED`, with their currents, merchant ships, labels and colours; `PortInfo.paintings` (`paintings = "mediterranean"` in `ports.toml`) and `Sea.paintings(port)`. `port_ui.painted()` finds a painting by look and level; `BACK_ROOM_LOOKS` and the back room's door per look.
- `data/`: the new ports, realms (`nations.toml`, `people.toml` with the Italian and Russian tongues), rivals and martial temper (`economy.toml`), the new seas' weather, fog, seasons and NAO (`weather.toml`), and the goods. `assets/goods/` has the twenty new goods' paintings (Roger's, 256 x 256).
- **Tests:** crossings into each new sea; nine uniques and seventy wares; the ledger names up to 30 shares and sums the rest. 615 tests.

## 0.40.0 — 2026-12-08: The warehouse and twenty new goods

### Playing

- **The house's warehouse:** a fourth section of the counting house, Warehouse, in every port with a counting house. Store wares from the hold there (the lot chips pick 1, 5, 10 or All), and take them back later, as many as the hold has room for. What they cost you goes in and comes out with them, so the market still reckons your profit right. The house keeps up to 200 bales a port and charges 0.2 coins a bale a day (1.4 a week), running each dawn; the rent is paid when you next take anything out, and nothing leaves until it is. A guild's promised bales stay aboard. Storing and taking spend time in port like loading at the market. Buy cheap and wait for a better price, or leave a cargo in the port where it will sell.
- **Twenty new goods,** each with Roger's painting and a merchant's line, made in some ports and wanted in others:
  - Foodstuffs: **stockfish** (Lübeck, Visby; wanted in Biscay and Galicia), **honey** (Riga, Kalmar, Visby), **cheese and butter** (Bremen, Copenhagen), **rice** (Cartagena, Massawa).
  - Textiles: **linen** (Bremen, Harfleur; wanted in Iberia), **cotton** (Suakin, Quseir, Ceuta; wanted in Seville).
  - Raw materials: **copper** (Stockholm, Kalmar), **tin** (Bristol, Southampton), **lead** (Bristol, London), **alum** (Cartagena, Quseir; wanted in Brugge), **woad** (Bordeaux, Harfleur and the Biscay ports; wanted by the Flemish and English looms), **tar and pitch** (Danzig, Stockholm), **hemp and rope** (Riga), **cork** (Lisbon, Porto, Lagos).
  - Luxuries: **sugar** (Málaga, Salé, Quseir), **saffron** (Cartagena, Málaga), **amber** (Danzig, Riga), **indigo** (Aden), **pearls** (Massawa, Aden), **myrrh** (Aden, Suakin).
- **A market now lists up to ten wares** (it was seven), and its table's rows sit a little closer so all ten fit.
- **Two rarities above exotic** (Roger's ask): **precious** (×1.8) for the rarest luxuries (pearls, amber, saffron, ivory, myrrh, silk and indigo) where no port of the sea trades them, and **unique** (×2.5) for a good made in one port of the world, anywhere but there.
- **Five unique goods,** with Roger's paintings, each made in one port only while its circumstances hold, a couple of lots at a time: **Arras tapestry** (Brugge, with a cloth yard, when the town is thriving), **amber with a fly in it** (Danzig, in autumn, once you have sold 60 bales there), **ambergris** (Bayonne, in winter, with a fishery), **Cordovan leather** (Seville, thriving, once you have sold 40 bales there) and **Balm of Mecca** (Jeddah, thriving, sold 50). Unlike a special good, a unique one is not shown for good: it goes when its season or the town's fortune does, and a flourishing town alone does not bring it out. Its merchant says what is missing ("Come back in winter", "Only a thriving Seville makes cordovan"). New special conditions: `season` and `level`.
- **Arms, a sixth trade** (Roger's ask, making fifty wares): **yew bowstaves** (Kalmar, Stockholm; wanted in England), **mail and plate** (Harfleur), **swords and blades** (Bilbao, Málaga), **crossbows and bolts** (Bayonne, A Coruña) and **naphtha** (Quseir). The arms trade jumps 40% when a realm goes to war and rests 30% higher while it lasts, and rises when its lords revolt; guild orders for them come from the armourers' guild. Each has Roger's painting.
- With four sections, the counting house's chips are a little narrower.
- **The warehouse's own paintings** (Roger's, for the north, the south and the Red Sea): the store fills up in the picture as you fill it, low-stock under a third of its 200 bales, well-stocked under two thirds, then fully-stocked.
- **Market Rates lists every ware you know:** every ware you have met in the markets of the ports you have visited, in your hold or in your warehouses, by trade and then name, twelve to a page with ◀ ▶ arrows beside the Category chip (Roger's ask). A ware this market doesn't trade has no buy price, and its sell price is what a rare buyer here would pay; the ledger card says "Traded in <port>" in green or "Not traded in <port>" in red. Long names fit: the ledger card and the Wares table put "Cheese and butter" in two lines, and Market Rates gives the name more room.
- **Painted ship cards:** a merchant ship's card shows Roger's painted portrait of her type (`assets/ships/<key>.png`, 500 x 360) for all eleven ships, in her sea's own weather; a type without one keeps the drawn portrait.
- **Only the one in the chair talks** (Roger): a round for a merchant brings his prices (and now and then word of a book for sale), a round for a sailor the weather, the sea's news and his lore; a merchant's round no longer brings a sailor's news with it.
- **Older saves get the new goods:** a saved game used to keep its markets exactly as saved, so the twenty new goods never showed up in it. Now a loaded game's markets gain any good their port should sell, fresh, beside what the save kept.

### Under the hood

- `[warehouse]` in `data/economy.toml` (`rent`, `room`). `Voyage.stored`, `stored_paid` and `rent` (saved); `kept`, `warehouse_room`, `rent_due`, `store`, `take`. `PortScreen.bank_warehouse_rows` and `warehouse_wares`; the time a haul takes now counts the warehouse's bales too.
- **The goods:** twenty tables in `data/goods.toml` (`requires` left empty for now: no town industry makes them yet), `assets/goods/<key>.png`, `market_ui.WORDS`. A good's painting now stands in for a drawn hold icon, so a good needs one or the other. `market.MOST_WARES` is 9; `market_ui.PITCH` 80.
- **Tests:** `tests/test_warehouse.py`: in and out with what they cost, kept by port, rent at each dawn and paid first, the room and a guild's bales, the hold's room, saving, and the section on screen. The data tests allow nine wares and a painted icon; the merchant ships' tests send them to Quseir before they buy. 602 tests.

## 0.39.1 — 2026-12-08: The merchant in the back room

- **The merchant's own painting:** when a merchant sits at the back room's near table, the room shows Roger's painting of him, in his fur-trimmed gown with a glass of wine and his book, instead of the sailor's.
- **The empty table is alive too:** its lantern, candle and window snow now stir like the others'.
- **Under the hood:** `assets/scenes/backroom-north-merchant.png`; `scene_life.LIVES` covers the merchant's and the empty table's paintings. A test checks each guest has a painting of their own, and that each one is alive.

## 0.39.0 — 2026-12-08: Fog, tidal races, the pilot's rutter and the inn's back room

### Playing

- **Fog:** in light airs a bank of fog may lie over the sea, most often in spring and early summer in the Channel and the Baltic, rarer in Biscay and off Iberia, never in the Red Sea. A bank lies over one of the weather's zones, so it stands still and you can sail out of it; it is thickest at dawn, burns off by the afternoon, and lifts as the wind rises toward a fresh breeze. The sky is named Mist or Fog, with a fog icon. The chart (and the close view) closes in round your ship: clear water as far as you can see, from about nine tiles in a thin mist to under two in thick fog, then a pale wall, drawn steady. Other ships are hidden beyond what you can see, and in thick fog your navigator cannot read the wind ahead.
- **Tidal races:** the Alderney Race, the Portland Race and the Raz de Sein. The tide turns every 6.2 hours and swells from neaps to springs every 14.8 days; a race runs only around the strongest stream near springs, about one hour in eight. Caught in a running race, a ship is swept along the stream's way (the Alderney Race at up to nearly two tiles an hour, faster than many ships sail), spun round, and from a wind of a fresh breeze her hull is strained in the overfalls. The notice and the News say when she is seized and when she is through. Read the water (C) within nine tiles and you see a race churning ahead, or a few ripples where it is brewing; you always see it at its edge.
- **The pilot's rutter:** a Breton pilot's book of the Narrow Seas, 250 coins at the chart houses of the north and Iberia (not the warrāq). Aboard, it marks every race on the chart with a dotted ring, and reads in the ledger's Books page: seven pages on the tides, the races, Alderney, Portland and the Raz, fog and going on in fog, with drawings of the stream through a month and the hours a race runs. With two books aboard, chips (or the keys 1 and 2) choose the book.
- **The Meteorologica's ninth page:** Of mists, on when and where fog forms.
- **The inn's back room:** the inn's second section, Back room, or click the arch at the end of the northern inn's room (and the arch in the back room to go back). It is Roger's painting of a quiet room with one table near you, and who sits there changes through the day: merchants and sailors come and go from 8 in the morning to 2 at night, each staying an hour or more, the table now and then empty while Alys wipes it down, and every evening one of two old seadogs comes in for an hour or two. The lantern and the candle stir and snow falls past the window. **A round** has moved here and is for whoever sits at the table: a merchant tells what another port is paying, a sailor tells of the sea round here, an old seadog tells one of his tales (each once a voyage), shown on a card with his face; a tale takes him two or three hours, and then he leaves for the day; no round for an empty table. **Wait** sits an hour to see who comes in. The officers seeking a berth sit at the back table, so the inn's Officers section is now part of the back room, and the first section, where you hire hands and take rooms, is called the Common room. The round's row is named for who sits there: Wine for a merchant, Ale for a sailor, A cup for a seadog, or No one. 
- **A new northern inn:** Roger's new painting of the inn's common room, alive like the old one: the fire's tongues rise and fall under the great hood, the wall candle's flame leans and stands, the lantern down the passage stirs, steam rises off the tray's bowls and the table's, snow drifts past the window, and the black and white cat sleeps on the hearth, then pads off, leaps up onto the hood's beam and curls up over the fire. The room's light stays steady.

### Under the hood

- **`waters.py`**: `fog_at` (each watch of `[fog] hours` may bring a sea fog weather, then each zone a bank, all from chances seeded by the sea, zone and watch, so nothing is saved and the voyage's chances are not drawn on), `daily`, `sight`, `named`; `stream`, `running`, `brewing`, `push` and `PLACES` (`Race`). `[fog]` and `[races]` in `data/weather.toml`. `weather.Sky.fog`; `Voyage.fog`, `sight`, `races`, `race_signs`, `in_the_race` (in the motion, with `race` and `race_harm`, not saved); `predicted_wind` is blind in thick fog. `sky.WeatherLayer.veil` draws the fog round the ship, given her place and a tile's size in the scene. `ui.draw_race`; the `fog` icon.
- **The rutter:** `data/rutter.toml` (its pages and `[book]` price and styles); `Voyage.rutter` (saved), `sells_rutter`, `buy_rutter`; the chart house's second row. `ledger_ui.VOLUMES`, `LedgerPanel.volumes` and `volume`; figures `tides` and `race`.
- **The inn:** `data/lore.toml` (`sailors`, `tales`, `seadog_chance`); `Voyage.sea_talk`, `tales` (saved), `seadog` (the card's tale, not saved); `seadog_card.SeadogCard`, with a drawn stand-in for `assets/people/seadog.png`.
- **The back room:** `Voyage.table_visits`, `at_table`, `wait_at_inn`; `[table]` in `data/lore.toml` (replacing `seadog_chance`); `port_ui.GUESTS`, `BACK_ROOMS`, `DOORS`, `PortScreen.painting_name` and `go_through`; `scene_life.BackRoom`; `flame_frames` takes `unit` and `hot` for small flames in full-size paintings. The seadog card cuts his face from his painting.
- **`scene_life.NorthernInn`** follows the new painting, which is drawn at the scene's full size rather than on the 3-pixel grid; it lays the hearth's stones where the cat is painted asleep, so the moving cat can leave its place.
- **Tests:** `tests/test_waters.py`: fog forming in light airs and never in the Red Sea, a bank staying put and burning off, the sky named and the navigator blinded, the veil clear at the ship; the tide's turns and springs, races on open water, a race seizing, spinning and straining her and letting her go, slack water, reading the water and the rutter's marks; the rutter sold where it should be, bought and saved, and the ledger's two books; the merchant and the sailor, the seadog's tales each told once, and his card. The inn's tests follow the merchant's new name and the back room: the table's comings and goings, a seadog each evening, a tale a visit, the arch both ways. 594 tests.

## 0.38.0 — 2026-12-08: The seasons, snow, the North Atlantic Oscillation and the chart house

### Playing

- **The year turns:** the voyage begins on Monday 1 April, and the title bar shows the weekday and the date ("Thu 16 Jan, 14:00") instead of the day's number. Each sea's weather follows the seasons, easing from one season's height to the next: winter, at its height in mid-January, is colder and far stormier (the Narrow Seas and the Baltic have about twice spring's gales and storms, Biscay three times the storms, and the Baltic is some 17 °C colder), so the cold bites the crew and eats into the food unless you stock drink against it; summer, at its height in mid-July, is warmer, with lighter winds and half the gales. The Red Sea's winter is mild and its summer a furnace. Iberia's northerly blows a little harder in summer.
- **Snow:** in freezing air (1 °C or colder) a cold sea's squalls fall as snow: an overcast sky lets fall a light snow, a gale brings snow squalls and a storm a blizzard, named so in the title bar with a snow-cloud icon. On the chart and in the close view the snow drifts down and is carried across by the wind, thicker the harder it blows, in layers that fall at different paces; it falls without the rain's sound. A Baltic winter snows often, a Channel winter now and then on a cold night.
- **Each year has its own winter (the North Atlantic Oscillation):** every 1 October the Atlantic draws its temper for the winter ahead, leaning a little toward the last year's, on a slow swing over decades, and a little toward hard winters as the 1300s slide into the Little Ice Age. A mild year brings the north a wet, wild winter of westerly gales (the Channel half again as stormy, the Baltic some 4 °C milder) and leaves Biscay and Iberia dry and calm; a hard year brings the north a bitter, still winter with spells of east wind (up to about half the Baltic's winter spells) and snow, and drives the Atlantic's storms south into Biscay and Iberia. It is felt fully in winter, half in spring and autumn, hardly at all in summer; the Red Sea is spared. It is never shown as a number.
- **Hearing how the winter goes:** the winter's notice says what kind of winter it is ("a hard, still winter, the wind in the east and the cold bitter"), a strong year is foretold as spring and autumn come, and as winter comes word arrives from the other Atlantic seas of how it goes there and what it does to their prices. From 1 October, a round at the inn may bring an old sailor's signs (the geese went south early, the rowan hangs heavy with berries), right about three times in four.
- **Markets feel the winter:** a hard winter raises the price of grain, food, furs, timber, ale, aqua vitae, wine, wax and herring in the north (up to some 15% for furs at its height in the Baltic, less in the Narrow Seas, a little in Biscay and Iberia), easing in and out with the season; a mild winter lowers them.
- **The chart house:** a new building in eight ports (London, Brugge, Lübeck, Bordeaux, Lisbon, Seville, Jeddah and Aden) that keep books and charts, called by its town's own word: the chart house in the north, the casa de cartas in Iberia, the warrāq (the stationer and copyist) by the Red Sea. It is a tab in the port screen under that name, a tall narrow house with a compass rose on its sign in the close view, and has its card. Its Books are for now the one book there is; charts, rutters and word of distant lands are to come. Roger's nine paintings show it: north, Iberia and the Red Sea, each poor (ruined and poor towns), steady, and prosperous (thriving and rich towns), and on the building's card; a drawn room (a sea chart spread on the table, rolled charts in a basket) stands in if one is missing. With eight tabs in a port, a tab's long name takes the smaller hand.
- **Meteorology, an expert's learning:** each year one chart house has a copy of Aristotle's *Meteorologica* to sell, for 900 coins; a round at the inn may tell you which. Only a level 5 navigator (you or an officer) can learn from it: they study it over 14 days, at sea or in port, and from then on read the signs of the coming winter truly. The learning goes with them if they leave the ship; the book stays for the next.
- **Reading the Meteorologica:** once the book is aboard, the ledger (L) has a Books page with the book open across the spread: eight pages, each a passage after Aristotle and a navigator's gloss on how the weather works (the winds' spells and zones, making way and beating, the seasons, snow, the turning of the years, dearth and plenty, the signs, and the book itself), with pen drawings of the twelve winds' rose, a ship beating to windward and the winters' swing over the years. Up and Down or a click turn the leaves. Anyone can read it; only a master navigator learns to forecast from it.
- **A rescue takes anchoring and time:** sailing past a wreck no longer picks up her people. Come within reach and anchor (Space), and the boats bring them off over some hours: an hour, plus about 20 minutes for each soul (3 to 10, so about 2 to 4 hours). In a gale or worse no boat can go over, and the work waits; weigh anchor and the work done so far is kept. The notice tells you each step. `rescue_hours` and `rescue_hour_per_head` in `[contracts]` of `data/economy.toml`; `Job.worked` and `stage` are saved with the job.
- **Fix: the job card's layout:** a long headline ("9 saved from a cog out of Kalmar, to Lübeck") wraps to a second line instead of running into the pay, and the line about your name sits clear of the quote; a row grows to fit.
- **Word of the season:** the dawn a new season comes to your sea, the notice and the News say so.

### Under the hood

- **`almanac.py`**: the calendar (`of_year`, `date`, `season`) and each sea's seasonal numbers, eased between the seasons' heights (`blend`, `seasonal`). `[calendar]` in `data/weather.toml` sets the start (1 April), the months and the seasons' heights; `[seasons.<sea>]` each sea's `warmth`, `strength`, `gales` and `storms` by season. `weather.climate_for(key, day)` is a sea's climate on a day, and the zones, the wind and the air all use it. `weather.sky()` takes `freezing`, and `Sky` gains `snow`; `[sky]` gains `snow_below` and `light_snow`; `sky.flakes()` draws the snow. `[nao]` sets the index's draw, each sea's change per point (`warmth`, `strength`, `gales`, `storms`, `easterly`, `market`), each good's price share (`[nao.goods]`) and the book (`[nao.book]`); `almanac.nao_year`, `nao_felt`, `draw_nao`, `band`, `hardness`; `climate_for(key, day, nao)`; `Climate.easterly`, chosen in `new_spell` from the roll already made, so it draws no extra chances; `trades.settle(..., weather)`. `Voyage.nao` and `atlantic` (its own chances), `book`, `meteorologist` and `studied` are saved; `nao_index`, `winter_band`, `temper`, `word_of_winter`, `weather_wise`, `winter_prices`, `book_port`, `buy_book`, `student`, `forecaster`, `study`. Ice and the Hanse's winter closed season are saved for later. The chart house: `chart_house = true` in `data/ports.toml` adds the `charthouse` amenity (`seas.AMENITIES`; a port that lists none still gets the six others), `sailing.CHART_HOUSE_OF`, `port_ui.CHART_HOUSE_TABS` and `CHART_HOUSE_TITLES`, `charthouse_rows`, `chart_room` (the drawn scene), `town.chart_house` and `CHART_HOUSE_LABELS`, the `compass` sign; the book's pages are `data/meteorologica.toml`, drawn by `ledger_ui.LedgerPanel.draw_book` and `draw_figure`.
- **Tests:** the calendar, winter colder and stormier than summer in the north, the weather easing between seasons, the voyage feeling the season, the news of a new season, freezing air turning squalls to snow, snow in a Baltic winter but not its summer, and the chart drawing it; a mild year stormy in the north and calm in the south, a hard one bitter with easterlies, summer barely touched, easterly spells, the index drawn on its own chances and saved, the winter's notice and word from other seas, prices in a hard winter, and the Meteorologica bought at a chart house (and not where there is none), learnt only by a master navigator, read truly, and read in the ledger's Books page; the chart house under its local names, and its nine paintings by region and standing. The officers' inn test no longer fails when a recruit happens to be a carpenter. 573 tests.

## 0.37.0 — 2026-12-07: Winds by region, kinder breezes, way carried, time in port, and weekly wages

### Playing

- **The wind blows differently in different places:** the sea is no longer under one wind. The world is cut into zones about three degrees by two (some 200 km across), and each keeps its own spells of weather, drawn from the climate of the sea it lies in and leaning a little toward its neighbours, so a headwind can no longer shut a whole coast at once: work along to where it blows otherwise, or wait for it to change. Between zones the wind is blended, so it shifts gradually as you sail from one into the next, without falling calm where two winds meet.
- **The predicted wind, in the compass:** with navigation aboard (level 1 or better, yours or a chief navigator's), the compass shows a pale dotted arrow for the wind he reads ahead on your heading, and the wind's line reads "Wind SW, ahead W". Level 1 reads one zone on; every two levels more read half a zone further again, up to three.
- **The wind shifts more often:** a spell of ordinary weather lasts 4 to 12 hours instead of 10 to 30, and the wind follows a new spell faster.
- **A breeze is kinder:** the rig takes more press before it strains (a cog under full sail in a fresh breeze now hardly strains at all; a strong breeze still makes it groan, and a gale or storm is as dangerous as ever), beating to windward tires the crew less, fighting too much sail tires them less, and the wind's shove on the hull is smaller.
- **Beating to windward works:** a playtest from Danzig to Copenhagen against the westerlies kept ending with a ship pinned against the coast, tacking on the spot with no way on until the crew dropped. Square rigs now draw better close-hauled (a cog makes about 1.1 knots to windward in a moderate breeze, twice what she did; lateens still point higher and make about 1.75), beating tires the crew less, and the navigator plotting the beat no longer tacks her without way enough to come through the wind, nor onto a tack with the coast straight ahead: he bears away onto a reach to gather way and sea room, and works up again from there. The mark's tack is not taken when it would put her onto the coast, and the helm meets her new heading in a tack instead of swinging past it. In a gale the seas knock her head off the wind, so no ship beats against a storm.
- **A fair wind pays, and she keeps her way:** running before the wind drives a ship up to 30% harder, fading to nothing by 100° off it. A ship going faster than the wind now drives her slows gently instead of stopping short, and turning with her sails full she swings most of her way round with her, so a run before the wind carries her a good way into a side or head wind. Up in the wind's eye, as in a tack by hand, she still loses it, so a smart tack (Q) keeps its edge.
- **Time in port passes as you do business:** while docked the clock stands still, and looking about, switching tabs and reading costs no time. Each piece of business moves the day on: a deal at the market a quarter hour plus the loading, the chandler a quarter hour, the shipwright three hours, hiring or paying off hands or an officer half an hour, the counting house a quarter hour, the chancery's report an hour, a guildhall job half an hour. The world (wages, prices, other ships, the weather) runs on by those hours.
- **A big haul takes longer to load, but not in step:** loading or landing goods costs a quarter hour times the square root of the bales, so one bale takes a quarter hour and a hundred two and a half hours.
- **A night at the inn:** a new row at the inn, "A night's rest", takes rooms for you and hammocks for your hands, and you sleep till six the next morning. It costs money, and what you get depends on the town: a ruined town offers straw in the loft by a cold hearth (half the price of a steady town's, and the crew sleeps off only 60% of their weariness), a poor one a shared room and thin ale, a steady one a clean room and a fiddler, a thriving one a good room with music and supper, and a rich one a fine chamber with a feast and minstrels (two and a half times the price). From a steady town up the crew wakes fully rested, and the better the inn's entertainment, the higher their spirits: from nothing in a ruined town to 16 points of morale in a rich one.
- **Weekly wages:** sailors are paid 35 coins a week, at dawn on Sunday, instead of 6 a day. The voyage begins on a Monday and the clock shows the weekday ("Tue, day 2"). Signing a sailor on costs a week's pay and 5 for each day left until payday: 65 on a Monday, 60 Tuesday, 55 Wednesday, 50 Thursday, 45 Friday, 40 Saturday, and 70 on Sunday once the pay is out. Officers are still paid daily. A Sunday the purse can't cover costs heart by the share left unpaid, and no dawn brings heart back while wages are owed. The plate warns when the purse won't cover what is due by Sunday, and the ledger shows the sailors' wages as a day's share of the week.
- **Making amends:** wages the purse couldn't pay are now owed, and while any are, no dawn brings the crew's heart back. A new row at the inn, "Make amends", has two buttons: pay everything owed with 25% interest to lift that freeze, or with 50% to lift it and win back 6 points of heart at once. The plate says "Wages owed" until you do.
- **Setting the crew's pay:** the rations menu (P) has a new first row, Pay, set from 2 to 8 coins a day per sailor (the going rate is 5, the 35 a week); the week's wages are seven times it. While their wages are paid, a better-paid crew loses heart slower (10% less for each coin above the going rate, 10% more for each below) and is more loyal (15% less chance of desertion a coin above, more below). Paid 2 or 3 a day, deserters always rob you; paid 7 or 8, they never do; in between, as before, only at a quarter's heart or below. The signing fee stays at the going rate.

### Under the hood

- **`weather.py`**: `Zone`, `zone_of`, `zone_centre`, `corners`, `blend`, `cohere` and `neighbours`; `[zones]` in `data/weather.toml` sets the zones' size, cohesion, how far round the ship their weather runs, and how far ahead the navigator reads. `[sail]` gains `fair_gain`, `fair_to`, `carry`, `turn_carry`, `turn_carry_to` and `storm_luff`; `[rigs]` in `ships.toml` draw better close-hauled; `[officers.orders]` gains `tack_way`, and `beat_fatigue` is halved.
- **`Voyage`**: the zone she is in keeps its weather in the old `wind_` fields (with `wind_own` its eased wind); the others near her are in `zones`, drawing their spells from `skies`, a chance of their own begun from the voyage's without drawing on it. `wind_mean` is now the blend where she is; `predicted_wind()` is the wind ahead the compass shows; `fair_gain()` is the fair wind's extra drive. All of it is saved; an older save starts its zones afresh.
- **Port time:** `[port_time]` in `data/economy.toml` sets the hours for each tab's business, the loading curve, the waking hour and the bed and hammock prices, and `[port_time.lodging.<level>]` each prosperity level's room, entertainment, price, rest and morale. `[crew]` has `wage` (a week), `payday` and `signing_day`; `Voyage.weekday`, `days_to_payday`, `signing_fee`, `wages_to_payday`, `owed` (saved), `amends_price` and `make_amends()`; `[morale]` gains `amends_interest`, `amends_generous`, `amends`, `pay_steadies`, `pay_loyalty`, `robbed_at` and `honest_from`; `[crew]` gains `pay`, and `Voyage.pay` (saved) with `set_pay()`. `Voyage.spend`, `port_hours` (saved), `lodging`, `bed_price`, `sleep_at_inn` and `pass_port_time`; `PortScreen.act` charges the hours when business changes anything, and the main loop runs the owed hours two a frame while docked.
- **Tests:** zones near her keep their own weather, sailing into another brings its weather and the one left keeps hers, blending keeps strength, the navigator reads the wind ahead, a fair wind drives harder and she carries her way into a head wind, the navigator bears away when he can't tack, and the zones are saved; port time is spent only on business, a big haul takes longer but not in step, a night runs to dawn, a richer inn costs more and rests and cheers the crew more, and the owed time is saved; sailors are paid only on Sunday, the signing fee falls toward payday, and a short payday keeps heart from returning until amends are made. The sail and wage tests now expect the kinder breeze and the weekly pay. 554 tests.

## 0.36.2 — 2026-12-07: The market's greyed-out buttons keep their words inside

### Playing

- **A greyed-out Buy or Sell button stays readable:** with nothing aboard to sell (or nothing left to buy), the button now says just "None aboard" (or "None to buy") without the coin, and any label too long for its button is set in the smaller hand, so the words no longer spill out past its edge.

## 0.36.1 — 2026-12-07: Painted markets, chandlers, yards, guildhalls, a living northern inn, northern counting houses, redrawn towns and their cards, painted chanceries, and a new market layout

### Playing

- **The guildhall, painted:** every guildhall now shows a painting of its hall in place of the counting room with a notice board. There is one painting for each sea style (a brick and timber hall in the north, a whitewashed arcade in Iberia, an arched hall with lattice screens in the Red Sea) at three standings. A ruined or poor town's hall has one clerk and a single bale, a steady town's has more on the shelves and bales on the floor, and a thriving or rich town's is busy with porters, carts and a queue at the counter. The northern porter and his cart are drawn a quarter larger than in the painting, and the bale stack beside them is gone, so he reads as a grown man.
- **The market and the shipwright's yard, painted:** every market and every yard now shows a painting for its sea style at the same three standings. A poor market has one stall keeper and a single sack, a steady one cloth on the counter and more sacks, and a prosperous one a crowd, porters with bales and baskets of fruit. A poor yard has one shipwright at an open hull, a steady one a helper and timber, and a prosperous one a planked hull with men at work inside it and a stack of boards. These replace the earlier Brugge yard and poor southern market paintings.
- **The chandler, painted:** every chandler's loft is a painting too, at the same three standings. A poor one has a few hooks and a man splicing old rope over patched canvas, a steady one coils and blocks on the wall and a bolt of sailcloth, and a prosperous one a full rack of cordage, rolled canvas and customers at the bench.
- **A living northern inn:** the inn of the north is a painting of a firelit room with the alewife at her tap, serving girls with mugs and bowls and a traveller taking his key, and it moves: the fire's tongues flicker, the candle's flame leans, steam rises off the bowls, snow drifts past the window, and a black and white cat sleeps by the hearth, wakes, leaps up onto the mantel beam, curls up over the fire, and later comes down again. The room's light holds steady; only small things move.
- **The northern counting house, painted:** a panelled room on a snowy night, with a clerk at his ledger by candlelight and the changer at his scales. In a poor town a ragged lad brings an empty purse, in a steady one a few coins are counted out, and in a thriving or rich town a merchant in a fur-trimmed gown hands over a full purse beside stacks of silver. Elsewhere the counting house is drawn as before.
- **The chancery, painted, in every sea:** a stone hall with its master sealing letters at the great desk, his scribe at her ledger and a petitioner at the door, its window on the harbour. In a poor town the shelves are bare and the hanging is ragged, in a steady one the lamps are lit and the scrolls stacked, and in a thriving or rich town the hangings are fringed with gold and the desk is heaped with sealed letters; in the Red Sea a clerk hands a packet across. In Iberia a lady chancellor seals under a tiled dado, her window open on a sunny harbour.
- **A job done says so:** finishing a guildhall job now brings up a card over whatever is on screen, titled for the kind of job (Freight delivered, Guild order complete, Envoy landed, Rescue complete), with a painted banner across its top and a portrait of the one receiving beside their words (`assets/jobs`), the one receiving speaking: the merchant's factor taking the freight, the guild taking its bales, the envoy stepping ashore, the survivors home, each saying what it pays and grumbling if you're late. It shows what the job paid and that your name with the realm grew; a click or Enter goes on. Freight and a guild's bales are now handed over at the market of the port they're bound for, when you open it, and the docking notice says how many jobs wait there; envoys and survivors still go ashore as you dock.
- **Painted trade goods:** every trade good and provision is shown by Roger's painting of it in place of the drawn icon: larger in the market's rows, small in the hold, the sidebar and the ledger. A port's special good, once its market brings it out, is shown in its own picture there (Aden's frankincense, London's wool, Stockholm's and Bilbao's iron and the rest).
- **The market, laid out anew (Roger's design):** the goods sit in a table beside a panel on the chosen one, with its painting large, its trade, what is in store and aboard, the lot chips, and green Buy and red Sell buttons that name the deal ("Buy 5 · 130"), and a word from the merchant about the good. A third section, **Market Rates**, lists the wares by trade, with a Category chip and each one's market rate, beside the **Bookkeeper's ledger**: base price, local supply, price level, the trade's level, customs and the market rate, worked down to the price per bale. Without a bookkeeper or skill in trade its figures stay blank. The old quote and books lines under the table are gone.
- **Click a building in the close view** to open its card: a painting of it close to, after Roger's reference sheets (northern and southern versions of the market, yard, counting house and inn; the chandler and the guildhall show their painted rooms), with the port it belongs to and its standing and people, the realm that holds it and its flag, and what the place is for. An industry's card says what it makes and whether you paid to raise it; a yard's, which ships it builds. Esc, Close or a click outside shuts it.
- **The window opens on a troubled graphics driver:** where the driver can't give the game an OpenGL window (it used to kill the game with an X error before anything was drawn), the game now notices at start-up and opens through EGL instead, or failing that draws in software. Setting `SDL_RENDER_DRIVER` or `SDL_VIDEO_X11_FORCE_EGL` by hand still wins.
- **Towns and their country, redrawn:** in the close view, the market, the shipyard, the counting house, the inn and funduq, the church, the mosque, the harbour crane, the castle and all twelve industries are drawn again in more detail, after a new set of reference pictures. Walls show their masonry or planking, roofs their slates, tiles or thatch, everything is lit from the upper left with a shadow on the ground to its right, and each place reads at a glance: four striped stalls round a market cross or a well, a hull in frame beside the boatbuilders' shed, the crane's treadwheel on a stone quay, lattice sails on the windmill, a dry-stone fold of sheep, a timber-framed grid of salt pans, sawn logs and a smoking charcoal clamp, an adit in the rock with its hoist and ore, stepped quarry terraces, vines in rows, red, blue and undyed cloth on tenter frames, date palms by a channel, flat-crowned frankincense trees, a brick beehive kiln with its fire lit, and a fisherman's hut on stilts beside a rack of drying fish.

### Under the hood

- **`port_ui.PAINTED`** maps the market, the chandler and the shipwright in each sea and level to nine paintings each, the counting house of the north at each level to three more paintings, and the guildhall, each sea style and each of the five prosperity levels to one of nine paintings in `assets/scenes`, kept at the scene's full size (420 × 576) with their own colours.
- **`market_ui.py`** lays out and draws the market tab: the table, the panel, the lot chips and trade buttons in it, and the Market Rates ledger. `PortScreen` keeps the selection, lot, section and the ledger's `category`; `show_rates` opens the ledger on a good.
- **`goods_art.py`** puts the paintings in `assets/goods` (and `assets/goods/specials`, by port) into the desk's icons and its new `large_icons`.
- **`place_card.py`**: `PlaceCard` draws a building's card like a ship's card, and `building_at` finds the building drawn under a click in the close view. The paintings are in `assets/closeups`, named for the building kind with `-north` or `-south` where the two differ (the Levant uses the southern ones).
- **`town.py`** has a few new drawing parts for this: `painted` and `block` fill a shape with a texture (`bricks`, `boards`, `courses`, `straw`) and light it, and `cast_shadow`, `arch`, `cottage`, `crate`, `barrel`, `jar` and `puffs` are shared by the painters. Some buildings reach further, so their clipping reach is larger.
- **`scene_life`** draws what moves over a painting each frame, on the 3-pixel grid: `LIVES` maps a painting to its life, called with the scene's rect and tenths of a second. The inn's flames are a few frames made from the painting itself, each lifting the flame's columns a cell or two.
- **Tests:** each sea's guildhall differs at each standing, and the levels that share a painting share one image; the same for markets, chandlers, yards and the northern counting house; the northern play-through draws none; the inn's cat moves while little else of the picture changes; every industry and landmark has its close-up, a click finds the building drawn there, and its card names the port and realm; the market panel's buttons trade the chosen lot, its link opens Market Rates on the same good, which trades nothing, and the category chip filters the rates. 529 tests.

## 0.36.0 — 2026-12-06: The port screens in sections

### Playing

- **Pills on every tab:** the port tabs split their rows into sections, chosen with rounded pills under the title or with [ and ]: Market (Wares, Provisions), Shipwright (Ships, The yard), Inn (Crew, Officers), Counting house (Account, Industry, Shares) and Guildhall (Posted, Yours). Each section has its own column headings and summary.
- **Less clutter:** the Lot chips show only where a lot applies (not for ships, officers or jobs); provisions no longer carry a "for the voyage" note; the foot of the screen drops the purse, account and hull line, which the title bar and sidebar already show, and keeps one line with the town's standing and your flag.
- **The shipwright, painted:** in the northern seas the shipwright's scene is a detailed painting of a yard in Brugge, put onto the game's 3-pixel grid in 256 colours of its own, at the size of the drawn scenes. Elsewhere the yard is drawn as before.
- **A poor southern market, painted:** in a ruined or poor town of Iberia the market shows a painting of a poor stall under a patched awning, on the same grid; at steadier towns the market is drawn as before.

### Under the hood

- **`port_ui.SECTIONS`** covers five tabs; **`SPLIT`** marks the tabs whose sections are views of one list of rows. `PortScreen.members()` picks a section's rows and `whole_index()` maps a row back to the tab's whole list for `act`, `summary`, `books` and the shipyard's portrait. `EMPTY` names the one row of an empty section. Headers and lots are per view (`"shipwright:ships"`, `"inn:officers"`).
- **Painted scenes:** `port_ui.PAINTED` maps a tab and a sea's style, or those and a town's prosperity level (which wins), to a painting in `assets/scenes`, a third of the scene's size, drawn three times larger without smoothing in the drawn scene's place.
- **`tools/paint_scene.py`** puts a detailed painting onto the grid: cropped to the scene's shape, shrunk with Lanczos, a light unsharp mask and contrast, and 256 colours by median cut without dithering. It needs Pillow; the game doesn't. With `--pixel-art`, for art already drawn as pixels, each grid cell keeps the colour most of it is; with `--full` a picture keeps its own detail at the scene's full size, drawn as it is. The poor market uses `--full`.
- **Tests:** play-throughs and screen tests pick sections; the painting's size and grid, and the poor town's own market. 509 tests.

## 0.35.0 — 2026-12-06: Finishing the economy

### Playing

- **The counting house in sections:** Account, Industry and Shares, chosen with chips under the title or [ and ], so nothing overflows its rows. Any tab can take sections the same way.
- **Funding industry:** the counting house's Industry section lists the town's projects and every industry its ground can take on a free site, making a good its market deals in: a windmill, sheepfold, vineyard, cloth yard, timber camp, mine, salt pans, date grove, fishery, or in the Red Sea an incense grove. Each costs 1,000 to 3,500 coins, at most three projects in a port. The industry belongs to the realm. Begin a project with a lot of your coins and the port's merchants put in theirs every day, so it is funded over months; add more to hurry it. Once paid for it takes 26 to 41 days to build. Every 1,000 coins you put in raises your name with the realm half a point. Once it stands, the port sells you its good up to 20% cheaper for good, by your share of its price; it adds a quarter to the market's ordinary stock of its good, lifts the town two points of prosperity, stands round the town in the close view and counts toward the realm's industries.
- **Wars and crises:** rivals of the game's centuries (England and France, Denmark and the Hanse, Castile and Granada, the Mamluks and the Rasulids, and more) go to war for two to five months, and any realm may meet a failed harvest, a disputed succession or a revolt of its lords. A realm at war adds 2% to its customs and spends 80% of its upkeep again each day, so a long war empties its treasury. Its ports pay more for raw materials and provisions and less for luxuries; a crisis moves its own trades. A ship under an enemy's flag can't trade in the realm's markets or take its jobs. The news comes at once when it touches your flag or your sea, and the chancery's report marks who is at war or troubled.
- **Garrisons and power:** every port has a garrison, by its people and how martial its realm is, and a realm's power is a point for every 100 soldiers in them (warships will add to it later). At war a crown musters them to half again their size and loses men to the fighting, the weaker side faster; a crown short of coin or in a crisis keeps fewer. When a war ends, the realm with less power pays the stronger fifteen days of its upkeep. The chancery's report shows each realm's power, and for 30 days after you buy one, every port screen's header shows the port's garrison and population.
- **Charts load at once:** each sea's painted chart is kept on disk, so entering a sea you've painted before takes about 25 ms instead of one to two seconds.
- **Fixes:** the Iberian yard (Lisbon, Seville) now builds a carvel caravel, frame first, with flush caulked strakes and a curved stem, not a northern clinker hull. Sailing into the world's outer edge, where no chart lies beyond, stops the ship without a shore strike or any harm to the hull. Freight you carry is now plain to see: the hold lists it under your wares (whose it is, where it goes, the days left), and the guildhall's row and terms say it is aboard.

### Under the hood

- **`wars.py`:** `RIVALS`, `CRISES`, `new_day()`, `at_war`, `enemies`, `levy`, `cost`, `lift`, `outbreak`, `outlay`; garrisons: `usual_garrison`, `garrisons()`, `soldiers`, `power`, `wanted`, `muster()`, `terms`. `[wars]` and `[garrisons]` in `data/economy.toml`; `report_fresh` under `[nations]`.
- **`Voyage.garrisons`** (saved), `power(realm)`, `soldiers(realm)`, `make_peace(a, b)`, `port_report(port)`; the chancery's report adds each realm's power and soldiers, and every port's garrison and population.
- **`Voyage`:** `wars`, `crises` and `projects` (each `[industry, good, raised, yours, ready day]`), all saved; `strife()` at dawn, `set_levies()`, `banned(port)`, `strife_words()`; `investable`, `invest`, `add_to_industry`, `work_projects()` at dawn, `standing`, `funded`, `funded_towns`, `discount(port, product)`, `raised()`, `realm_industries(realm)`, `build_days`. `fortunes.new_day` takes `raised`; `Hold.trade` and `quote` take a `discount`. `[industry]` in `data/economy.toml`; `town.Industry.goods`.
- **`Crown.levy`** and **`Crown.customs`** (the rate plus the levy), used for every ship's customs, the crown's income and its burden; `Crown.new_day(..., spend)`. `trades.resting` and `settle` take a `lift`. The chancery's report adds each realm's wars and crisis.
- **`port_ui.SECTIONS`:** a tab's sections; `PortScreen.section`, `view` ("bank:shares"), `lot_sizes`, `switch_section()`, `section_rects()`. Rows, headers, lots and the chosen row follow the view.
- **`terrain.paint_chart(chart, fonts, cache=True)`** reads and writes the painting through `cache_dir()`, `chart_key()`, `load_painting()` and `save_painting()`; `paint_art()` paints. `Chart.is_land` and `is_navigable` take `edge`.
- **`CloseView`** and **`town.lay_out`** stand the funded industries round their towns.
- **Tests:** `tests/test_economy.py`. 506 tests.

## 0.34.0 — 2026-12-06: Jobs at the guildhall

### Playing

- **A guildhall in every port with a market** (the wakala in the Red Sea), the port screen's last tab: a counting room with a board of posted jobs on its wall. It posts jobs afresh every week:
  - **Freight:** a merchant loads bales of his port's ware for another port. They take room in your hold but aren't yours to sell, and you land them when you put in there.
  - **Guild orders:** a guild wants bales of a ware its town doesn't make brought there. Buy them where you can; once you hold them they're kept back from sale. It pays the ware's price and a margin on top.
  - **Envoys:** carry an envoy of the realm to another port. He eats like one of the crew.
  - **Rescues:** a ship is wrecked at sea, marked on the chart with a red ring. Take her people off within reach of the wreck and land them back at the port before the days run out; they eat like crew.
- **Pay:** fees grow with the distance along the sea route, the goods' value, and how tight the days are. No job pays less than 50 coins and 1.2 a tile, trade aboard adds 4% a level, and a captain new to the guildhalls is paid a quarter more for his first jobs, falling away over the first eight kept. A quarter of the fee is paid when you take a job, the rest when it's done.
- **Late and broken:** each day late costs a quarter of the fee. Four days late, lost with the ship, or given up, a job is broken: you owe the advance back and a forfeit, for freight the goods' worth too (the bales left aboard are yours). What the purse can't pay goes on your account.
- **Your name with each realm,** from shunned to honoured: kept jobs raise it, broken ones lower it twice as far, and it eases back each dawn. A good name shows you more jobs and pays 6% more a point; a shunned captain is posted nothing. A raft is shown raft work first, and from level 2 in trade you're shown one job more.
- **On the quay:** the close view shows each port's guildhall: in the north a timbered hall over a stone arcade with a bell turret, in the Levant the wakala with its great arched gate and latticed balcony, in Iberia a whitewashed hall over an arcade with a bell-cote, each with a board of notices by the door.
- **The ledger's Jobs page:** the jobs in hand with the days left, what each pays now and what breaking it costs; facing it, each realm's kept and broken jobs and your name with it. Jobs done and broken are marks on the Assets page's line.

### Under the hood

- **`contracts.py`:** `Job` (saved whole), `offers(seed, sea, port, period, hold)` draws a port's jobs, the same all period; `priced()` sets the fee, advance and forfeit; `route()` and `distance()` measure the sea route, cached. `[contracts]` in `data/economy.toml`.
- **`Voyage`:** `jobs`, `jobs_taken`, `names` and `job_record`, all saved; `job_offers`, `take_job`, `deliver`, `deliver_jobs` (on docking), `give_up_job`, `break_job`, `overdue_jobs` (at dawn), `lose_jobs` (mutiny), `take_off_survivors`, `wrecks`, `passengers` (they eat), `novice`, `job_factor`, `jobs_shown`. `Hold.freight` and `Hold.reserved`, set by `Voyage.sync_hold()`. Deserters no longer try to carry off what isn't yours.
- **`port_ui`:** the guildhall's rows, words and scene; `ledger_ui`: the Jobs page; `ui.draw_wreck`; `town.guildhall` on the quay.
- **Tests:** `tests/test_contracts.py`. 479 tests.

## 0.33.0 — 2026-12-05: Leadership

### Playing

- **Leadership:** a captain with level 5 in one skill and 15 levels in all leads the ship, and every station aboard works 1% better for each of the captain's skill levels: 15% at fifteen, up to 45% with every skill at the top. Each station's work, yours or an officer's, counts as if its level were that much higher, in every skill: the weather read further ahead, the bowlines pointing higher, all hands working harder, less harm from the shore, and so on. It lifts only someone who knows the skill, and the thresholds (trade's market books at level 1, knowing a skill well enough to give its order) still want the level itself.
- **On screen:** the log says "You lead by example: every station aboard works 15% better." and again as it grows. The Crew page's heading reads "The captain · level 16 · leadership +15%", and a line under the skills gives the rule.

### Under the hood

- **`Voyage.leadership()`;** `Voyage.best(skill)` is now the doer's level lifted by it, and `Voyage.known(skill)` is the plain level, for thresholds. Foresight is capped at `FORESIGHT_HOURS` and the overstand at nothing. `leadership = { lead, total, per_level }` under `[officers]` in `data/economy.toml`.
- **Tests:** `tests/test_leadership.py`. 449 tests.

## 0.32.0 — 2026-12-05: Routes, and orders that tire

### Playing

- **Plot a route:** shift-click the sea to lay another mark beyond the last, up to twelve. The dotted line runs on through each, numbered, and she steers for each in turn as she reaches the one before; the navigator keeps plotting the beat (B) from mark to mark. A plain click starts a new route, and right-click or the helm keys let it all go.
- **Every active skill tires the crew,** less the better the hand who does it: reading the water (C) 1.5, the bowlines (W) 4 to haul (8 alone) and 1 an hour close-hauled, plotting the beat (B) 1 and half a point an hour working up to the mark, all hands (Q) 4 to call and 4 an hour, a smart tack (K) 2. Each level of the best hand at the skill takes 15% off, down to a quarter at level 5. The notice says what it cost: "Fatigue +3."

### Under the hood

- **`Voyage.route`** (saved), `set_course(point, add)`, `next_mark()`, `MOST_MARKS`. `ui.draw_course` draws the whole route.
- **`Voyage.skill_fatigue()` and `tire()`;** `fatigue_skill`, `read_fatigue`, `beat_call`, `beat_fatigue` and `hands_call` under `[officers.orders]`. The bowlines' and the tack's costs moved off the old seamanship and command effects onto the same rule.
- **Tests:** routes in `tests/test_course.py`, costs in `tests/test_orders.py`. 440 tests.

## 0.31.0 — 2026-12-05: The officers' orders

### Playing

- **Three officers' skills you call on with a key,** each needing someone aboard with a level in its skill, done better the better he knows it:
  - **Plot the beat (B), navigation:** with a mark set to windward, the navigator works her up to it, tacking nearer the layline than a helmsman would and off the coast before she runs onto it. If someone aboard knows seamanship, his tacks are smart ones. A cog with a level-2 navigator reaches a mark twenty tiles dead to windward in about 29 hours, against 55 for the helmsman alone.
  - **All hands (Q), command:** the watch below works her for 2 hours or more: she's handled 15% better or more, setting sail quicker, carrying more before she's overpressed, and driving harder. It costs 3 morale and tires the crew while they're up.
  - **Ready about (K), seamanship:** she's put about smartly onto the other tack, turning fast, answering the helm with little way on, and carrying most of her way round, so she makes about half as much ground again to windward afterwards as a tack steered by hand.
- **The helmsman overstands a little:** steering for a mark to windward, he now tacks once it lies 6 degrees past the other tack's heading, rather than on the exact layline. Plotting the beat is the way to do better.
- **On screen:** the rail's "Orders" plate lists the keys you can use (B Q K) and shines while one is working. Badges on the ship's portrait show all hands on deck, with the hours left, and the beat plotted. The plate reads "Beating for your mark". With the extra plate, the rail leaves out Sound (V) and Full screen (F11) when it's crowded; the keys still work.

### Under the hood

- **`[officers.orders]`** in `data/economy.toml`, with `tack`, `beat` and `all_hands` experience. The skills' lines on the Crew page name their orders.
- **`Voyage`:** `plot_beat`, `navigate_beat`, `beating_up`, `coast_ahead`, `overstand`, `wind_eye`, `ready_about`, `start_tack`, `tack_quickness`, `call_all_hands`, `hands_boost` and `knows`; fields `beating`, `beat_tacked`, `tack_to`, `tack_crisp`, `tack_time` and `hands_time`, all saved. `ui.orders_key` and `Desk.draw_badges`.
- **Tests:** `tests/test_orders.py`. 430 tests.

## 0.30.0 — 2026-12-05: Ships seen up and down the chart, and steering with the mouse

### Playing

- **Ships show which way they're going:** every ship was drawn turned most of the way to a side-on view, so one sailing north or south still looked as if she were sailing east or west. Now each is drawn at her true heading: sailing south she shows her bow, sailing north her stern.
- **Steer with the mouse:** click the sea and the helm steers for that point, shown by a brass mark and a dotted line from your ship. A mark up into the wind is sailed for close-hauled on the tack she's on, as near the wind as makes the most ground toward it; click on the other side of the wind to tack. She lets the mark go when she reaches it, when you put into port, when you steer with the keys, or when you right-click. The raft paddles for it. Clicking a merchant ship still opens her card.
- **The mouse wheel reefs** (down) and shakes out a reef (up).
- **The plate reads "For your mark"** while she steers for one.

### Under the hood

- **`ships.PROFILE_PULL`** is 0: a ship is drawn at her heading, snapped to the 64 cached steps.
- **`Voyage.course`** (saved), `set_course`, `clear_course`, `best_point` (the angle off the wind that makes the most ground to windward, as her rig draws now, bowlines and all), `course_heading` and `course_turn`. `CloseView.position_at` and `ui.draw_course`.
- **Tests:** `tests/test_course.py`. 413 tests.

## 0.29.0 — 2026-12-05: Hauling the bowlines

### Playing

- **A seaman's skill to work to windward:** press W to haul the bowlines taut. For 4 hours she points 6 degrees higher close-hauled and makes 25% less leeway; then they slacken and the log says so. Off the wind they change nothing.
- **Seamanship makes it better:** each level of the best seaman aboard points her 2 degrees higher still and keeps the bowlines taut 0.8 hours longer. With a level-5 sailing master she makes about twice the ground to windward. You alone haul them half as well.
- **It's work:** hauling them tires the crew a little, and working her close-hauled with them taut tires them a little more each hour. It also teaches seamanship.
- **A badge on the ship's portrait** in the sidebar shows the bowlines taut, with the hours they still hold, and the W key on the rail shines. The sails' drawing gauge, the luffing sails and their sound all follow the angle she draws at.

### Under the hood

- **`bowline_*` under `[sail]` in `data/weather.toml`;** `bowline_degrees` and `bowline_hours` for seamanship under `[officers.effects]`, and `bowlines` experience.
- **`Voyage.haul_bowlines()`,** `bowline_time` (saved), `bowline_degrees()`, `bowline_hours()`, `drawing_point()` and `drawing()`: everything that read the rig's table at her heading now reads it at the angle she draws at.
- **Tests:** `tests/test_bowlines.py`. 405 tests.

## 0.28.0 — 2026-12-05: Morale

### Playing

- **The crew has a heart:** morale, from 0 to 100%, in the sidebar under the ship and at the foot of the ledger's Crew page. Hands no longer walk off the moment something goes wrong.
- **Unpaid wages cost heart, not hands:** a dawn the purse can't pay costs morale by the share left unpaid, 25 points for nothing paid at all. Unpaid officers stay aboard too, and their wages count.
- **Long short rations wear it down:** a whole day on short rations is borne without complaint; after that the crew loses heart by the hour, faster the shorter they go, and twice as fast once the food or water runs out.
- **Pay, food, drink and shore leave bring it back:** a day of full pay and full rations, generous rations at sea, a tot of the best drink aboard at dawn (ale, wine or aqua vitae, at its ration), and time in port.
- **Desertion at landfall:** at half or below, some hands may desert when you put in, more the lower their heart. At a quarter or below, they take two bales of cargo and 18 coins each as they go.
- **Mutiny:** at nothing, the crew takes the ship, cargo, stores and officers, and leaves you the raft with a few days' food and water. Your purse stays with you.
- **Skills:** command slows the loss of heart by 8% a level; a master at arms (arms) makes desertion 15% less likely a level.
- **The plate warns** as morale falls: "Crew discontent" at half, "Crew sullen" at a quarter, "Mutiny brewing" at 10%. At sea the wages warning now reads "Unpaid, they lose heart".

### Under the hood

- **`[morale]` in `data/economy.toml`**, and `cheer` for each drink under `[stores]`. The `desertion` effect now lessens the chance at a landfall; a new `morale` effect is command's.
- **`Voyage`** gains `morale`, `short_hours`, `short_day` and `tots` (all saved), and `pay_wages`, `tot`, `mood`, `desertions`, `carry_off`, `mutiny`, `hearten`, `dishearten` and `join`.
- **Tests:** `tests/test_morale.py` covers wages, rations, drink, shore leave, desertion, theft, mutiny, the plate and saving. 394 tests.

## 0.27.1 — 2026-12-05: Wages warned, the helm restored, news easier to read

### Playing

- **Crews no longer vanish without a word:** sailors who desert unpaid at dawn were told in the same instant as whatever came next (a warning that she was overpressed, say), and the log kept only the last, so a crew could disappear unseen and leave you alone, close-reefed and creeping. Now every notice reaches the log, however many come at once, and the desertion says why: "Your purse couldn't pay the crew at dawn: 3 unpaid sailors deserted."
- **A warning before the money runs out:** the plate turns yellow when your purse can't cover dawn's wages, the crew's and the officers': "Can't pay dawn's wages · Sell, or draw coin" in port, "Unpaid hands desert" at sea.
- **The helm answers as it did:** since a day became a minute, the helm turned at the game's pace, 40% of what it was, so a ship with little way on in a light breeze took a long time to come round. The helm now turns in real time again, whatever the day's length; her speed, the sails and the weather still keep game time.
- **The inn's words, easier to read:** under the keeper's words, what you hear has its own parts, each under a heading, newest first: tonight's talk, the house's letters at the counting house, and what you saw on the quay. The latest line of all stands out on a lighter band with a red mark. The keeper's later words give way when there's news to show, and what doesn't fit says how many more lines wait in the ledger's News.
- **The latest entry picked out:** the newest line of the ship's log in the sidebar, and the newest entry on the ledger's Log and News pages, sit on a band with a red mark.
- **Alone, she can still beat home:** with no crew, a ship close-reefed now draws enough to make ground slowly to windward, where before she could only sag to leeward, so a captain left alone can claw back to a port upwind. Alone and pointing too close to the wind, the plate says so: "No crew, luffing · Bear away, then tack".

### Under the hood

- **`Voyage.notice`** is a property: setting it also queues the words in `Voyage.said`, which `ui.ShipLog.watch` drains each frame. `Voyage.dawn_wages` sums the day's pay. The helm divides game hours back into real seconds (`GAME_SPEED`).
- **`PortScreen.bulletins()`** gives the speech box's parts, and `draw_speech()` draws them.
- **Tests:** two notices in one step both reach the log; the plate warns of unpaid wages at sea and in port; the helm turns the same in real time at any game speed. 370 tests.

## 0.27.0 — 2026-12-05: Officers and skills

### Playing

- **Nine skills, for you and your officers:** trade, seamanship, navigation, command, medicine, carpentry, arms, marksmanship and tactics, each from level 0 to 5. Your level, or an officer's, is one more than the sum of the skills'.
- **Skills grow by doing:** trading teaches trade; hours under sail teach seamanship (twice as fast from a gale up); hours under way and each port made for the first time teach navigation; a crew aboard teaches command, and drilling them at sea teaches arms, marksmanship and tactics; health restored teaches medicine; mending the hull and stepping a mast teach carpentry. A skill that reaches a new level is told in the log.
- **Whoever knows a skill best does the work:** you, unless an officer knows it better. You learn a quarter of what an officer does in your sight, so a good officer teaches you his trade.
- **What the skills do,** at each level of the best hand aboard:
  - **Trade:** from level 1, every market's books are open: its rates, rarity and trade levels. Each level takes a fifth off how far a big order walks the price. One skill now serves every trade, not one for each kind of goods.
  - **Seamanship:** the crew sets and takes in sail 6% quicker and tires 12% less going aloft. Reading the water (C) lasts 1.2 hours longer, and reading it again soon after tires you 1.4 less.
  - **Navigation:** the coming weather is read in the sky two hours ahead, so a level-5 navigator foresees a gale ten hours out. With no navigator aboard, and none of the skill yourself, the gale comes unheralded.
  - **Command:** the crew works the ship 5% better, and hard work tires everyone 8% less.
  - **Medicine:** health returns, and remedies heal, 20% better; short rations wear health 8% less.
  - **Carpentry:** a blow on the shore does the hull 6% less harm, and a repair at sea takes 10% less lumber, at least one.
  - **Arms:** for boarding, when fights at sea come. For now, unpaid sailors desert 15% less.
  - **Marksmanship and tactics:** bows and crossbows, and closing or running in a fight. They wait for the fights to come and do nothing yet.
- **Officers with names:** each inn has three officers seeking a berth, each in a different job, named in the tongue of the port's realm: Arabic in the Levant and the Maghreb, English, French, Flemish, German, Danish and Swedish, Castilian and Portuguese. They change every week. The innkeeper names them, the inn lists them under the sailors with each one's level, fee and wage, and the line beneath gives his skills. Your own officers are listed above them, to pay off.
- **Nine jobs,** each hired for its chief skills and bringing some lesser ones: first mate (command; seamanship, navigation, tactics), sailing master (seamanship; navigation), chief navigator (navigation; seamanship), boatswain (seamanship; command, carpentry), bookkeeper (trade), barber-surgeon (medicine), carpenter (carpentry; seamanship), master at arms (arms; marksmanship, tactics, command) and cadet. A cadet knows nothing yet and costs little (10 coins, 2 a day), but learns half of all the work done aboard, in every skill. You keep one officer of each job, apart from cadets.
- **Officers ask more as they learn:** a fee of 20 coins and 30 more for each level of his skills, and a wage of 4 a day and 4 more for each level. As he learns, his wage rises from the next dawn.
- **More officers' berths:** jalba, balinger and cog 2, markab and caravel 3, hulk and nef 4. The sunbuq keeps one, and small boats have none.
- **The Crew page in the ledger (L):** on the left, your level in each of the nine skills as five squares, the next one filling as you learn, with who aboard knows it best and what it does. On the right, each officer with his job, level, wage and skills, and the berths still free.
- **The sailing master no longer reads the sky by himself:** the weather is now read by navigation, which he knows a little and a chief navigator knows best. His seamanship still reads the water longer and with less strain.

### Under the hood

- **`officers.py`:** `Person` (name, job, experience by skill) with its levels, fee, wage and saving; `recruits(seed, port, realm, period)` draws an inn's officers, the same for a week; `standard(job)` is an officer at his job's usual level, which old saves and tests sign on by name.
- **`data/economy.toml` `[officers]`:** the experience for each level, what earns it, each level's effect, the jobs, the recruits, and the fees and wages. `bookkeeper` and `sailing_master` under `[skills]` are gone. **`data/people.toml`:** given and family names by tongue, and each realm's tongue.
- **`Voyage`:** `captain` and `officers` (people, saved whole) replace the `skills` per kind of goods and the officers by job. `doer()`, `best()` and `practise()` find the best hand and teach the work; `drill()` teaches an hour at sea; `recruits()`, `hire_officer()` and `dismiss_officer()` work the inn. `recruit_seed` and `engaged` keep each inn's officers and those you've signed on. `FORESIGHT_HOURS` replaces the sailing master's foresight.
- **Old saves:** officers saved by job become officers of that job at its usual level, and your best merchant skill becomes your trade.
- **Tests:** `tests/test_officers.py` replaces `tests/test_sailing_master.py`: levels, learning, recruits and berths, wages, what each skill does, saving, the inn's rows and the Crew page. 367 tests.

## 0.26.1 — 2026-12-05: The chandler's own shop

### Playing

- **The chandler has a shop of its own:** its tab showed the market's stall with casks, a coil of rope and a lantern heaped before it. Now it shows the chandler's shop: coils of rope and tackle blocks hung from the beam, lanterns and flasks of aqua vitae and vinegar on the shelves, remedies tied in linen, the chandler behind his counter in the port's colours, and a barrel of tar, casks and an anchor on the floor. The quay shows through a leaded window in the north, open shutters in the south, and a pointed arch in the Levant.

### Under the hood

- **`chandler_art.py`:** `chandlery(size, port, look)` paints the shop for the "north", "south" or "levant" look, from the same palettes, dithering and inked outlines as the other scenes, with the north's and the Levant's figures. `port_ui.SCENES` gives each look its chandler, and `chandler_scene()` is gone.
- **Tests:** each look paints its own shop, not the market's, the same each time, in `tests/test_stores.py`; `tests/test_play.py` sees the chandler's scene painted. 342 tests.

## 0.26.0 — 2026-12-05: The desk

### Playing

- **A desk of oak and brass:** the chart and the sidebar are set in a desk of dark oak planks instead of floating on a navy backdrop, with a studded brass rail along the foot and the keys listed on brass plates. The opening menu sits on the same desk.
- **A title bar across the top:** the game's name, the sea you sail, and the day and hour, moved up from the head of the sidebar. Docked, it names the port under its flag. Your money moves up there too: the coin in your purse, what your account at the counting house holds, and what you owe on its loan, in red while you owe any. The account and the loan each show their daily rate in brackets, "loan (1.8%)", in the counting house's colours: green for what a deposit earns, red for what a loan costs.
- **Lumber beside the hull:** with the money gone from the sidebar, the lumber aboard sits on the hull's row, beside the figure it mends.
- **The plate under the compass:** it says how she sails, her point of sail and canvas ("Broad reach · Full sail"), at anchor or alongside the quay. At anchor an anchor stands at its left, and in port a mooring post with her line made fast, whatever the plate says. When she is in trouble it turns red and says what to do about the worst of it: a gale or storm (below), luffing (bear away), straining or overpressed (take in a reef), leaking or dismasted (repair with R, or make port for lumber), out of food or water, short-handed, or a weary crew. Words too long for one line go on two, the trouble above and what to do below, and the plate keeps one slot either way, so the sidebar doesn't jump.
- **The chart is three rows shorter** to make room for the title bar.
- **Yellow cautions:** between how she sails and trouble, the plate turns yellow for what is coming or wearing on her: a gale or storm foreseen (below), stores for under a day, a hull damaged short of leaking, a rig working hard ("Ready to reef"), or a tiring crew. Each turns red when it becomes trouble.
- **A sailing master:** a second officer at the inn, for 120 coins and 14 a day. Each spell of weather is now settled eight hours before it comes, and he reads it then: the log says hours early that a gale will make up or the wind will freshen, ease or shift, and the plate warns in yellow of a gale or storm on its way until she's close-reefed, anchored or running before it ("Bide in port" if you lie in one). He reads the water for twelve hours rather than six, and reading it again soon after tires you 1% rather than 8%. He takes an officer's berth, so a ship with one berth chooses between him and the bookkeeper.
- **The sky and the temperature:** the title bar shows the sky with its icon, and the air in °C: "Squalls of rain, 11°C". The sky follows the wind, from fair (clear under the moon at night) through cloud and overcast to squalls of rain in a northern gale, blowing dust in a Red Sea gale, and storm. Each sea has its own warmth, warmest in the afternoon, and wind and rain cool it. On the chart and in the close view the light dims under a gale's cloud and more in a storm, rain streaks across slanting with the wind, dust blows under a sandy haze, and lightning flashes in a storm.
- **Heat and cold:** 10–25°C is comfortable and changes nothing. Past it the effects grow, each degree more than the last: heat drinks the water faster, cold eats the food faster, and either tires the crew at sea (so they rest more slowly too). 8°C off Southampton barely shows (stores 5% faster), freezing takes them 40% faster, -10°C more than twice as fast, and -30°C five times as fast, with the crew tiring 10 points an hour, more than easy sailing restores. In port they shelter. The title bar's temperature turns orange in heat and blue in cold, and the provisions show the shorter ration times. The Red Sea is the hot one: about 27°C before dawn and 35°C in the afternoon.
- **The plate warns of heavy weather:** from the moment the log names a coming gale or storm, all the hours the wind takes to build, and while it blows, the plate turns red if she isn't ready for it: "Gale making up from the NW · Close-reef (Down) or anchor (Space)". Close-reefed, she is ready for a gale. A storm she rides out at anchor, or runs before close-reefed, and until then the plate says "Anchor (Space) or run close-reefed", or "or run before it" once she's reefed. On a raft it's "Anchor (Space)". It outranks luffing and a straining rig, but not a leak or empty stores.
- **A chandler in port:** a new place on the quay, between the market and the shipwright, selling the ship's stores: ale (24 coins), wine (64) and aqua vitae (170) against the cold, vinegar (10) against the heat, and remedies (45) for the crew's hurts, each up to the ship's stores of a provision. A Muslim port's chandler sells no drink. Until it has a scene of its own, it shows the market's with casks, a coil of rope and a lantern heaped before it.
- **Ale and aqua vitae are trade goods:** ale from London, Bristol, Brugge, Bremen, Lübeck, Danzig and Copenhagen; aqua vitae, a luxury, from Bordeaux, La Rochelle and Lisbon. Like wine, no Muslim port buys either. A market now lists up to seven wares.
- **The rations (P):** a menu of what the crew is given, from half a ration to half again of food and water, and none to half again of each store. Short rations make the stores last longer at a toll on the crew's health that grows with the shortfall's square: four-fifths rations wear a little on it, far less than starving the last days of a voyage. The menu names each step in words, from "Barely short" to "Starvation rations". Generous rations rest the crew. Drink is given only while the cold bites, vinegar only in the heat, each sparing the crew a share of the bite (ale 30%, wine 45%, aqua vitae 70% at a full ration), and the log says when they start. Remedies dress the crew's hurts when their health falls below 60, restoring 25. The menu shows how long each lasts at sea, and the sidebar's provisions show a ration short of full in red.
- **An awning at the shipwright:** 40 coins and 2% of her price rigs one over her deck, sparing the crew 30% of the heat's bite. It goes with the ship, and a raft has no deck for one.
- **Letters at the counting house, talk at the inn:** the house's letters are read at the counting house alone, not in every place in the port. In the inn they filled the innkeeper's box and pushed the sailors' words over a round off the bottom, so the talk reached only the ledger. What you saw on the quay as you put in still shows everywhere. (`Voyage.post` holds the letters collected, saved with the voyage; `quay` is the port's own news.)
- **Not helpless without a crew:** a ship that has lost her crew was all but unmanageable, the captain wearing out within hours and then barely able to steer. Now short hands tire only working canvas above a close reef, which few hands, or you alone, can tend. With no crew at all you can handle her only close-reefed: whatever is set you take in yourself, over several tiring hours, and Up won't shake out a reef. Then she creeps along at about a third of a crewed ship's close-reefed pace, answering the helm while you rest, and the plate says "No crew · Creep to port close-reefed".
- **A day lasts a minute:** `day_seconds` under `[time]` in `data/economy.toml` sets how long a game day lasts in real seconds, 60 by default (it was 24: one real second an hour), and the game speed follows, from 6 to 96 seconds a day. Ships, weather, meals and wages all keep pace together, so only how long the game takes changes; sound, the ship's effects and the view still run in real time. Reading the water lasts its six game hours, now fifteen real seconds.
- **Minutes on the clock:** the title bar, the ship's log and the ledger show the time to ten minutes, "14:20", rather than the hour alone; at a minute a day, single minutes would blur past.
- **Wider market swings:** prices move harder with scarcity and glut (`swing` 0.75, was 0.65) and range further, from half the base price to twice it (`cheapest` 0.50 and `dearest` 2.00, were 0.65 and 1.65).
- **Each nation sets what money costs:** the counting house now deals at the rates of the flag you fly, not one rate for everyone. Each realm has its own usual rates, from 1.0% a day on a loan in Flanders, where Brugge's money changers kept the north's cheapest money, to 2.0% in France at war and under the Mamluks. A crown moves them as a separate action, at most once in 30 days: up 0.1% a day when its treasury runs low and isn't recovering, down 0.1% when it's full, and otherwise a step back toward its usual. The chancery's news says when it does. A raft, flying no flag, gets the house's own 0.6% and 1.5%. The counting house, the ledger and what you're told when you borrow all show your flag's rates.

### Under the hood

- **`ui.py`:** `desk_backdrop()` replaces `night_backdrop()`; `title_bar()` and `Desk.draw_title()`, which now also draws the purse, the account and the loan (`DEBT` colours a loan and its rate on the dark wood, `GAIN` the deposit's rate); `Desk.draw_lumber()` puts the lumber on the hull's row; `helm_note()` picks the plate's words and whether they are trouble, `heavy_weather()` the warning of a gale or storm, the `anchored` and `docked` icons mark the plate, and `Desk.plate_room()` keeps its words clear of them, `plate_lines()` breaks them over one line or two, and `helm_plate()` draws its red or parchment plate, one line high or two. `TITLE_BAR` and `TOP` place the bar and what stands under it, and `CHART_VIEW` is 56 tiles high. `WEARY` names the fatigue at which the crew are weary.
- **`nations.py`:** `Nation.loan_rate` and `deposit_rate`, from new keys in `data/nations.toml`. `Crown.loan`, `deposit` and `rate_days`, saved with the voyage (an older save starts each realm at its usual rates). `Crown.set_rates()` is the monthly action, taken at dawn once `rate_wait` days have passed. `short()` and `flush()` are the treasury tests the customs review and the rates share. `percent()` writes a daily rate. The rules are `rate_wait`, `rate_step` and the bounds under `[bank]` in `data/economy.toml`, whose `deposit_rate` and `loan_rate` are now the house's rates for a ship under no flag.
- **The sailing master:** `sailing.OFFICERS` lists the officers the inn offers; `Voyage.hire_officer()` and `dismiss_officer()` sign them on and pay them off (`hire_bookkeeper()` stays, as a call to it), and dawn pays every officer's wage. `Voyage.wind_next` is the coming spell, drawn `foresight` hours ahead whoever is aboard and saved with the voyage; `foreseen()` gives it when a sailing master is aboard, and `foresee_weather()` writes his notice. `READ_WATER_FATIGUE` names the 8% a second reading costs. His terms are `sailing_master` under `[skills]` in `data/economy.toml`.
- **Cautions:** `ui.helm_note()` now returns `FINE`, `CAUTION` or `TROUBLE`, from `trouble_note()`, `caution_note()` and `state_note()`; `ready_for()` says whether she's ready for a wind; `helm_plate()` draws yellow lacquer for a caution. `TIRING`, `DAMAGED`, `LOW_STORES`, `WORKING_STRAIN` and `NEAR_PRESS` set when each caution shows.
- **The sky:** `weather.sky()` gives a `Sky` (its name, icon, rain, gloom, dust, lightning) from the wind, the sea's warmth and the hour, and `weather.air()` and `temperature()` the air, `exposure()` how far it lies past the comfortable range, and `severity()` how hard that bites: the degrees past it, d, times (1 + d / `bite`) (`[warmth]` in `data/weather.toml`); `Voyage.sky()`, `air()`, `temperature()` and `exposure()` read them for the voyage; `ration_hours()` shortens water in heat and food in cold, and `exposure_fatigue()` adds to fatigue at sea. `ui.HOT` and `ui.COLD` colour the figure. Each sea in `data/weather.toml` has a `temperature` and a daily `swing`, and `[sky]` holds the rest. The new `sky.py` draws it over the chart and the close view, about a millisecond a frame in a storm. Eight new icons for the sky.
- **Game speed:** `sailing.GAME_SPEED`, the game hours in a real second, from `day_seconds` held within `DAY_SECONDS`, and `game_steps()`, which turns a frame's real seconds into game hours in steps of at most `STEP_HOURS` (0.05), so a fast game can't carry a ship through a shoal in one jump. `main.py` runs the voyage and the sea's traffic on those steps.
- **Sailing alone:** `Voyage.alone()` says whether a ship that wants a crew has none; `trim()` refuses more than a close reef then, and `handle_sail()` orders it. `work_the_ship()` scales the short-handed effort by the canvas set above the close reef. `ui.trouble_note()` gives the plate's words.
- **Stores and rations:** `Voyage.stores` (units of each store), `store_time` and `rations` (the share of a full ration, by provision or store key), and `awning`, all saved with the voyage. `buy_store()` and `sells_store()` at the chandler, `buy_awning()` and `awning_price()` at the yard; `ration()` and `set_ration()`; `store_hours()` and `issuing()`; `eased()` and `bite()` give the heat's and the cold's bite after what eases them; `issue_stores()` issues them each hour at sea and uses a remedy when health runs low; `consume_supplies()` takes the short-ration toll; `rations_rest()` eases fatigue on generous rations. `[stores.*]`, `[rations]` and `[shipyard] awning` in `data/economy.toml`. The new `rations_ui.py` draws the menu. `port_ui.py` adds the chandler tab and the awning row; `town.py` builds a chandler's (an anchor on its sign) on the quay; `seas.AMENITIES` lists it. New icons: ale, aqua vitae, vinegar, remedies and the awning. `market.MOST_WARES` is 7.
- **`sailing.py` and `bank.py`:** `Voyage.rates()` gives (deposit, loan) under your flag. `Account.accrue()` takes the rates.
- **Tests:** the plate's words for each state, every message fitting inside the plate, the layout between the title bar and the footer, the gale and storm warnings, the port's flag in the title bar, and huge sums and debts in it, in the new `tests/test_desk.py`. Each realm's rates, the monthly limit, easing back, the bounds, and older saves, in `tests/test_nations.py`. The house dealing at your flag's rates, in `tests/test_bank.py`. The cautions in `tests/test_desk.py`; the sailing master's hiring, foresight and reading of the water in the new `tests/test_sailing_master.py`; the sky, the temperature, heat and cold (each degree biting harder than the last, and -30°C far worse than 8°C), and the overlay in the new `tests/test_sky.py` (the base-rate tests in `tests/test_voyage.py` hold the air at 18°C). The wind-bounds test in `tests/test_weather.py` allows up to 5.0: drawing spells ahead moved its draws, and the old code passed 4.5 now and then too. The chandler (and no drink in a Muslim port), the stores limit, the awning, what is issued in the heat and the cold and how it eases the bite, remedies, the ration steps, four-fifths rations against starving, generous rest, saving, the chandler tab and the rations menu, in the new `tests/test_stores.py`. The letters at the counting house and not the inn, in `tests/test_ledger.py`. Sailing alone close-reefed, and short hands tiring only above it, in `tests/test_desk.py`. The day's length, the game speed and its steps, in `tests/test_data.py`; the clock's minutes in `tests/test_desk.py`. 341 tests.

## 0.25.0 — 2026-12-05: Letters from the house

### Playing

- **The house's letters:** when a ship you hold shares in comes in, the house pays your share into your account at once, as before, but you no longer hear of it wherever you are. The house's factor in that port writes to you, and the letter waits at the next counting house you put in at, shown under the keeper's words and filed in the ledger's News as Ventures. A port without a counting house keeps you waiting.
- **Bad news runs ahead:** a ship's loss to a reef, pirates or spoiled bales is waterfront talk at once, whether or not you hold her shares, for a sailor at the inn or a ship you hail to pass on. A captain who listens can sell her shares before the letter comes.
- **Watching her come in:** lie in the port as one of your ships arrives and you see her unload, or limp in, for yourself.

### Under the hood

- **`sailing.py`:** `Voyage.letters` (day, words, port), the last 40, saved with the voyage; `write_letter()`, and `see_ashore()` collects them in a port with a counting house into `Voyage.quay`. `PortTraffic.arrive()` returns a notice only when you are in the port, files a mishap as unheard news, and writes the rest as letters; without a voyage it returns the notice as before.
- **Tests:** the letters wait for a counting house, a loss is told first as talk, and you see her come in from the port, in `tests/test_ledger.py`. 262 tests.

## 0.24.2 — 2026-12-05: News comes by word of mouth

### Playing

- **Someone has to bring you the news:** since 0.23.0 the news of this sea's towns, a fire, a plague, a boom or a slump, was filed in the ledger the dawn it happened, as if by magic. Now it waits, unheard, until someone tells you: a sailor at the inn when you stand a round, the crew of a ship you hail, or your own eyes when you put in at the town itself. Each word is told once, freshest first, and nobody bothers with word more than ten days old.
- **What you see on the quay:** putting in at a town that has met a disaster, you see it for yourself; the port screen shows it under the keeper's words while you stay.
- **A hailed ship's card shows what she called across:** her master's words and her crew's news fill the foot of her card. Like the inn's talk, they were filed in News, which the ship's log leaves out, so hailing seemed to do nothing.

### Under the hood

- **`sailing.py`:** `Voyage.unheard` (day, words, port), newest first, the last 24, replaces `abroad`; `happened()` files a town's news there and `hearsay()` tells the freshest and takes it off. `see_ashore()` tells a port's own news on docking and keeps it in `Voyage.quay`, cleared on casting off. The dawn's notice is only what befalls your ship. `save.py` keeps `unheard` and `quay`; an older save's word from abroad is dropped.
- **`ship_card.py`:** `ShipCard.hail()` keeps what the hail filed, and the card shows it for that ship. **`port_ui.py`:** the speech box shows `voyage.quay`.
- **Tests:** a town's news waits to be told, the inn tells it once, the quay shows a port's own news, and a hailed ship's card shows the talk; the tests of plagues and booms now look for the news unheard. 258 tests.

## 0.24.1 — 2026-12-05: The inn tells you what a round bought

### Playing

- **A round at the inn shows what you heard:** since 0.23.0 the talk was filed in the ledger's News, which the ship's log leaves out, so a round took your coins and showed nothing. The innkeeper's box now shows the last round's rumour, and any word from abroad, for as long as you're in that port.

### Under the hood

- **`port_ui.py`:** `PortScreen.buy_round()` keeps what the round filed as news, and `talk_tonight()` gives it back to the inn's speech box in that port.
- **Tests:** the inn shows what a round brought, in `tests/test_ledger.py`. 256 tests.

## 0.24.0 — 2026-12-05: Ships' cards, and hailing a ship

### Playing

- **A card for every merchant ship:** click one on the chart or in the close view to see her picture, name and flag, owner and home port, where she lies or is bound and with what, what she lifts, her shares' prices and how many you hold, and her latest news. Tab, Left and Right step through the sea's ships.
- **Hailing:** under way within three tiles of a merchant ship of your sea, Hail on her card (or Enter) speaks her. Her master calls across what she carries and what he reckons it fetches where she's bound, or that she lies waiting to load, and her crew passes on any word from other seas that hasn't reached you yet. What they tell is filed in the ledger's News, as a rumour and as news. A master has nothing new to tell for twelve hours after.

### Under the hood

- **New `ship_card.py`:** `ShipCard` and `picked()`, which finds the ship drawn nearest a click; `CloseView.screen_of()`. While a card is open the helm waits, as it does for the hold and the ledger.
- **`sailing.py`:** `Voyage.hail()`, within `HAIL_RANGE` and once in `HAIL_HOURS` a ship; `Voyage.hailed`, saved with the voyage.
- **Tests:** the ship cards and hailing in `tests/test_ship_detail.py`. 255 tests.

## 0.23.0 — 2026-12-05: The ship's log in the ledger, and the news

### Playing

- **The ship's log in the ledger:** a third page, Log, keeps the last 400 entries, saved with the voyage, day by day across the spread; Up, Down, Page Up, Page Down and Home page through it. The sidebar shows the newest entry in full and older ones a line each, and Health and Fatigue now share a row, so the log has room for five or six entries again.
- **The log keeps to your ship:** only what befalls her goes in it. Everything else that reaches you goes to a fourth page, **News**, each line tagged: **News** of towns and trades (a plague, a fire, a boom or a slump), **Ventures** (the ships you hold shares in coming in or coming to grief), **Rumours** (what a sailor tells you over a round at the inn) and **Trade secrets** (a port's merchants bringing out their special good to you). The keys 1 to 5, or a click on a tag's name, show one tag or all. A rumour names the port it was heard in ("18 more than it costs in Jeddah"), not "here", so it still reads true in the ledger days later.
- **Word from abroad:** a round at the inn now and then brings word of a disaster in another sea's town, a fire or a plague of the last ten days, told once.

### Under the hood

- **The log:** `ui.ShipLog` keeps `LOG_SIZE` (400) entries and leaves out anything filed as news; `ui.clipped()` cuts a line short with an ellipsis. `LedgerPanel` has Log and News pages, drawn by one `draw_entries()` with paging and the News page's filters, and is handed the log by `main.py`.
- **`sailing.py`:** `Voyage.tell(tag, words)` files a line under one of `NEWS_TAGS` in `Voyage.news` (the last 400). Each dawn's news of this sea's towns and trades is filed as news; news of other seas' towns waits in `Voyage.abroad` for `hearsay()` to tell. The merchant traffic's notices are told as ventures, the inn's gossip as rumours, and a port's special good as a trade secret. `save.py` keeps `news` and `abroad`.
- **Tests:** the log and the news in `tests/test_ledger.py`. 252 tests.

## 0.22.0 — 2026-12-05: A harbour's lee, and sails that split less readily

### Playing

- **A harbour's lee:** close to a port the wind presses her rig 30% less and shoves her bodily 70% less, fading to nothing six tiles out, while her sails drive as hard as ever. Working out of port against an onshore wind is no longer a trap. On a fixed heading, a cog that could not get clear of port in 39 of 168 strong-breeze cases now fails in 17; the rest are river mouths that need tacking.
- **Sails split less readily:** the rig strains only past a press of 140% (was 125%), strains about half as fast, and eases whenever the press drops below that, so the odd gust does no lasting harm. A cog at full sail in a fresh breeze holds about 19 hours, where she held 6; in a strong breeze about 5, where she held 2.4.

### Under the hood

- **`sailing.py`:** `Voyage.shelter()` and `felt_wind()`; the press, and the wind's shove on ship and raft, ease in a harbour's lee (`[harbour]` in `data/weather.toml`). `strain_rig` eases strain whenever the press is below `strain_from`; `strain_from` 1.4, `strain_rate` 22, `strain_ease` 20.
- **Tests:** the harbour's lee and the easier strain in `tests/test_weather.py`, whose ships under sail now sail in open water as its helper always said. 245 tests.

## 0.21.0 — 2026-12-05: Finer ships, and your ship in the sidebar

### Playing

- **Finer ships, the same size:** ships on the chart are drawn with twice the pixels and keep their size. Hulls are planked strake by strake, each plank its own shade: clinker laps are riveted, carvel seams caulked, and decks laid in boards. Linen sails are sewn from cloths, with a bonnet laced on at full sail. The crew are drawn finer, and the outline takes a darker shade of what it borders instead of black.
- **Your ship in the sidebar:** a larger picture of her heads the ship section, drawn as fine as she fits: her sails set, reefed or furled as they stand, heeling, shaking or straining, under her colours. The ship's log has a little less room.
- **The yard shows its ships:** below the shipwright's words, a picture of the ship under the cursor or chosen in the list, under full sail.

### Under the hood

- **`ships.py`, finer art:** `DETAIL` art pixels a unit (2, one art pixel to a screen pixel at `PIXEL` 2); `render()` takes a `detail` and caches each face's outline on screen. `hull()` lays strakes and planks in `~n` shades of each material (`plank_tone()`, `inside_of()`), with rivets, stitching, caulking and deck boards. `sail_grid()` sews linen from cloths, with a bonnet; `FINE_FIGURES` for the crew. The outline is built with whole-surface blits. A chart image takes 2.5–5 ms to draw, against 1.6–3.3 before.
- **Portraits:** `ShipArt.portrait()` picks the finest of `PORTRAIT_DETAILS` that fits the room, keeps 24, and shares the frame's drawing budget. `ui.draw_portrait()` frames one on a dithered sea; the sidebar shows your ship turned bow to the right, following the wind in 16 steps, and animated only while her sails shake or strain. `PortScreen.draw_ship()` shows the yard's.
- **The close view** draws its ships first, and skips that frame's land painting when they drew a new image (never two frames running), so its frames stay within budget.
- **Tests:** new `tests/test_ship_detail.py`. 242 tests.

## 0.20.0 — 2026-12-05: Two small boats

### Playing

- **Two small boats between the raft and a ship:** the **færing**, a Norse four-oared boat with a small square sail, in every yard of the Narrow Seas and the Baltic, and the **fishing caravel** (caravela pescareza), the one-lateen boat the caravel grew from, in every yard of Biscay and Iberia. Each costs 1,500–1,600 coins, a run or two of trade from the raft, holds 22 bales and 22 stores, and needs two hands (room for four). She sails at about nine-tenths of a balinger's or a caravel's speed and needs a reef sooner, and has no berth for an officer.

### Under the hood

- **Ships:** `faering` and `pescareza` in `data/ships.toml`, `shipyard.py` and the `shipwright` lists in `data/ports.toml`; `FAERING` and `PESCAREZA` in `vessels.py`.
- **Tests:** the small boats in `tests/test_ships.py`. 226 tests.

## 0.19.0 — 2026-12-05: A living rig

### Playing

- **Your sails show their trim:** they shorten as the crew takes in each reef (a square sail's foot gathered up to the yard, a lateen's bundled toward it, a junk's battens lowered), and are furled on the yards at anchor and in port. A topsail is the first taken in.
- **She heels:** the harder the wind presses her, the further she leans to leeward, up to 18 degrees, easing over as a gust builds.
- **Straining and luffing:** overpressed and straining, her sail bellies hard and trembles, and she shudders. Pointed too close to the wind to draw, her sails shiver.
- **A split sail** whirls away downwind in shreds.
- **The mast going by the board:** the rig hangs a moment, then topples to leeward, toward you or away behind the hull, and strikes the water with a splash, leaving spars and torn cloth drifting astern.
- **A dismasted ship looks it:** a splintered stump with a scrap of sail on a jury yard, until a new mast is stepped.
- **Spray, splinters and the anchor:** pressed hard and moving well, she throws spray over her bow. A shore strike jolts her and throws splinters, and the anchor goes down with a splash.
- Every other ship sails at full sail, as before.

### Under the hood

- **`ships.py`:** a `Trim` (spread, dismasted, strained, luffing, heel) that the rig builders read through `trimmed()`, so every vessel shows it without a recipe of its own; `furl()` and `jury_rig()`; masts are recorded on the model. `render()` takes a heel and a fall, and can draw the rig alone for the falling mast. `ShipArt` caches by trim too, keeps at most 400 images in other trims, and draws falling rigs with `falling()`.
- **New `ship_fx.py`:** `trim_of()` reads the trim from the voyage; `ShipFx` watches the voyage frame by frame for a split, a lost mast, a shore strike and the anchor, and plays them.
- **The chart and the close view** draw your ship through `ShipFx`.
- **Tests:** new `tests/test_ship_fx.py`. 223 tests.

## 0.18.1 — 2026-12-05: A sail gives before the mast

### Playing

- **A sail gives before the mast:** below a gale, an overpressed rig splits a sail however hard she's pressed, and the crew bends on a close-reefed spare at once. A light ship like the balinger, at full sail in a strong breeze, used to lose her mast, and with sail made again, lose it again. Only a gale or a storm takes the mast now.

### Under the hood

- **`sailing.py`:** `strain_rig` takes the sail in to close-reefed when a sail splits, as it did when the mast went; `breaking_press` is gone from `data/weather.toml`.
- **Tests:** a light ship keeps her mast below a gale; a split sail comes in at once. 205 tests.

## 0.18 — 2026-12-04: The captain's ledger

### Playing

- **The ledger:** press L to open the captain's ledger, and L or Esc to close it. Time runs on, and steering waits until it is shut.
- **Assets:** the purse, the cargo ware by ware, the stores, what a yard allows for your ship, the deposit and your shares, less your debt, summed into your net worth.
- **Reckoned as well as you can:** with a bookkeeper aboard, cargo is valued at what the last market you traded in would pay for it now, beside its cost. Without one, it is counted at cost.
- **Worth day by day:** each dawn writes your net worth, and the ledger draws it as a line.
- **Marks on the line:**
  - a ship bought;
  - a bookkeeper signed on, or gone ashore unpaid;
  - a sale that made or lost 300 coins or more on its cost (a day's sales of one ware in one port add up);
  - a venture you hold shares in that miscarried.

  Hover over a mark, or choose it with Up and Down, to read it in the strip under the line.
- **What a day costs:** wages, the bookkeeper and the loan's interest, less the deposit's, and how many days your purse keeps the ship without a sale. Interest too small to come to a coin a day is left out.
- **Investments:** Tab, Left or Right turns to the ledger's second page. It lists every ship you hold shares in, in any sea, with her sea, news and share price, in two columns when there are many; beside it, the counting house's books and your shares sea by sea.
- **Six merchant ships in every sea:** three more each, from the sea's own trades:
  - the Red Sea: the Salama, Fayruz and Yaqut;
  - the Narrow Seas: the Margaret, Saint-Jacques and Sankt Marien;
  - the Baltic: the Sankt Georg, Sankt Nikolaus and Sankt Erik;
  - Biscay: the Sainte-Marie, Santa María and Santiago;
  - Iberia: the al-Zahra, Santa Eulàlia and San Ginés.

  They set out from the sea's ports in turn. A save from before them sets them sailing fresh.
- **A crowded page fits:** with many wares and shares, the Assets page sums the smaller wares into one line, then the smaller shares, so the net worth always stays on the page.
- **The footer fits:** when the keys along the bottom crowd, the longest words shorten first (Full screen to Full, Whole chart to Chart), then the spare keys go.

### Under the hood

- **New `ledger.py`:** `reckon()` values what you own and owe; `fetch()` prices a ware at a market without setting up a buyer; `daily_costs()`, `record_day()`, `mark()` and `mark_sale()`.
- **New `ledger_ui.py`:** `LedgerPanel` draws the book with its tabs, the Assets page, the worth line with its marks and readout, the day's costs, and the Investments page.
- **`ledger.py`** also gives `holdings()` (every venture held, sea by sea) and `by_sea()`.
- **`seas.py`:** six merchants a sea; `PortTraffic` sets them out from the ports in turn, so the Red Sea's five ports take six ships.
- **The voyage** keeps `worth_days`, `ledger_marks` and `last_market`, and they are saved. Older saves start the ledger empty.
- **`ui.py`:** `fit_footer()`; new `ledger` and `wreck` icons.
- **New data:** `[ledger]` in `data/economy.toml`: `mark_sale_at` and `most_marks`.
- **Tests:** new `tests/test_ledger.py`; 203 tests.

## 0.17 — 2026-12-04: Prices, trades and the bookkeeper

### Playing

- **Every price compounds five things:**
  - the good's base price in the port;
  - its rarity there, as a multiplier;
  - its price level;
  - what the port's faith makes of it;
  - scarcity or glut on the shelf.

  The merchant's markup or cut and customs come after.
- **Rarity:**
  - Rarity has five tiers: plentiful ×0.85, common ×1, scarce ×1.15, rare ×1.2 and exotic ×1.4.
  - A good is plentiful where the port makes it (its special good, or a stock well over demand), scarce where few ports of the sea list it, and common elsewhere.
  - A market that doesn't list a ware buys it as rare, or as exotic when no port of its sea lists it. Wares carried from another sea now fetch a premium.
- **Trades:**
  - Every good belongs to a trade: provisions, foodstuffs, textiles, raw materials or luxuries.
  - Every port keeps a price level for each trade and for each good. A trade's move carries half of itself to each of its goods there, and a good's move carries a quarter of itself to its trade. Every level settles back day by day.
- **What moves them:**
  - booms and slumps, told in your own sea;
  - famine (food dearer), fire (timber and cloth dearer) and plague (every trade cheaper);
  - a town's prosperity, for its luxuries;
  - a realm's strangling customs, which rest its trades lower;
  - your own bulk trade in a good.
- **The bookkeeper:**
  - An untrained captain reads only a market's mood. Hire a bookkeeper at the inn (80 coins, then 12 a day) to read its books: the market rate, the chosen good's base price, rarity, buy and sell levels, and its trade's level.
  - He takes an officer's berth. The raft has none, and ships have one or two.
  - He leaves if he isn't paid at dawn.
  - Learning the skill yourself is on the roadmap.
- **A new voyage no longer erases your saved one:**
  - With a voyage saved, choosing a sea in the opening menu asks first: Enter again sets out, Esc goes back.
  - The saved voyage, and the save before it, move into an `Earlier voyages` folder, named for when they were set aside. Setting out afresh after a wreck does the same.
  - If the save can't be moved, the new voyage isn't saved at all, so it can never write over the old one.
- **Large sums fit the sidebar:** the lumber, purse and bank row now lays itself out by the figures' widths. Sums stay in full while they fit; when crowded, the lumber's label goes first, then the widest sums shorten to K, M or B (12.3K, 1.23M). The purse's label no longer runs into the bank's coin.

### Under the hood

- **`ui.py`:** `short_coins()` and `fit_row()` for the sidebar's money row.
- **`save.py`:** `set_aside()` moves the saved voyage into Earlier voyages, and `earlier()` lists them; `main.py` calls it whenever a fresh voyage begins, and the menu asks before a new voyage when one is saved.
- **New `trades.py`:** trade levels per port, moves between trades and goods, where each level rests, settling, and booms.
- **The price model in `market.py`:**
  - `Listing` gains `base`, `rarity` and `level`.
  - `rarity()` works out a good's tier in a port.
  - `base_price()` reads a port's own price.
  - Goods' old `rarity` share is renamed `abroad`.
- **New data:**
  - `data/economy.toml`: `[rarity]` and `[trades]` sections. Each disaster gains `trades`, and `[skills]` gains `bookkeeper`.
  - `data/ships.toml`: `officers` for each ship.
  - `data/goods.toml`: a port's market entry may set its own `price` and `rarity`.
- **The voyage:**
  - It keeps every port's trades, which start where they rest, and its officers.
  - `reading()` gives what the books say.
  - `fortunes.new_day` now returns the disaster with its news.
- **Saves:** goods' price levels, trades and officers are saved. Base price and rarity are worked out afresh on loading, so saves follow `goods.toml`. Older saves load at ordinary levels.
- **Rare markets** are now 2 lots against a demand of 3, so the rarity tier carries the premium.
- **Tests:** new `tests/test_trades.py`; 168 tests.

## 0.16 — 2026-12-04: Nations, treasuries and towns' fortunes

### Playing

- **Every port belongs to a realm of its sea's era**, and flies its flag:
  - on its label on the chart;
  - beside its name in the port screen;
  - from its chancery's tower in the close view.

  In the Red Sea, c. 1300, these are the Mamluks, the Rasulids, Dahlak and Suakin. The European seas, c. 1350, have 12 realms:
  - England, which holds Calais and Gascony too;
  - France, Flanders and Brittany;
  - the Hanse towns, Denmark, Sweden and the Teutonic Order;
  - Castile, Portugal, Granada and the Marinids.
- **Customs:**
  - Each nation takes a share of every sale and purchase in its markets. It runs from the Hanse's 2% through England's 4% and a tenth in Iberia and Morocco to Mamluk Jeddah's 15%.
  - The prices on the board, the quote under it and the hold's sale values all include customs, and the trade notice says how much went to the crown.
  - A foreign or stateless ship pays half as much again, as aliens did under England's Carta Mercatoria.
- **Fly a flag.** Once you own a ship, the shipwright's new Registry row registers her under the flag of the port's nation, for 4% of her price. That nation's ports then charge you its own rate, and your trade's profits lift that port. You start stateless on the raft.
- **Treasuries rise and fall.** Every realm keeps a treasury from the first day, reached or not.
  - **Income:** each dawn it takes a head tax on its people and customs on its towns' trade.
  - **Costs:** it pays its ports' upkeep.
  - **Outlays and windfalls:** now and then it meets an outlay (war galleys, a ransom, grain in a hungry year) or a windfall (a rich harvest, an indemnity).
  - **Reviews:** every ten days the crown raises its customs if the treasury runs short, or lowers them if it overflows.

  In a three-year run, realms fall into debt, raise their customs, recover and cut them again.
- **Heavy taxes wear on trade:**
  - A nation's burden follows its customs rate over about a month. Above 6%, its markets restock more slowly and its towns trade less, down to a third of the usual pace at 16% and above.
  - Merchant ships weigh the customs at both ends before loading, so heavy duties leave them sailing light.
- **The chancery** is a new building in most ports (the dīwān in the Red Sea), and a new port tab. Its clerks sell a dated report on every realm in the world for 40 coins:
  - treasury, and last month's change;
  - customs;
  - trade;
  - purse;
  - the latest news.
- **Towns' fortunes:**
  - Every port has a population (rough estimates for the era, after the Black Death in Europe) and a prosperity level: ruined, poor, steady, thriving or rich.
  - A merchant ship's profits and losses build up in her home town's ledger, a point of prosperity for every 1,000 coins either way, and a lost cargo costs two points more.
  - Thriving towns bring their special good to market for anyone.
  - Rich towns grow, and ruined ones dwindle.
  - Plague, famine and fire strike poor towns three times as often as steady ones, and ruined towns six times. The plague can kill two fifths of a town.
  - You hear of disasters in your own sea, and the chancery reports them all.
- **Pennants:** merchant ships fly their home port's colours, and your ship flies your flag's.

### Under the hood

- **New data:**
  - `data/nations.toml`: each realm's name, customs, starting treasury (about two months' upkeep) and flag, drawn as ten-by-six rows of colour letters.
  - `data/ports.toml`: each port gains `nation` and `population`, and `"chancery"` joins the amenities.
  - `data/economy.toml`: `[nations]` holds the customs, head tax, commerce, upkeep, reviews, burden, outlays, windfalls and report price. `[towns]` holds the profit per point of prosperity, the levels, growth and the disasters.
- **New `nations.py`:**
  - `Nation` holds the fixed data.
  - `Crown` is a nation's state on a voyage: rate, treasury, burden, recent history, news, and its daily budget and reviews.
  - Also each nation's people and upkeep, the flags and the pennant colours.
- **New `fortunes.py`:** prosperity levels and bounds, voyages' profits into town ledgers, and the daily growth, settling and disasters of every town in the world.
- **The voyage:**
  - It keeps every realm's crown, every town's people and ledger, your flag and home port, and the last report. All are saved.
  - Saves from before nations load with whatever they lack.
- **Trade and traffic:**
  - `Hold.trade` and `Hold.quote` take a customs rate.
  - `best_ware` weighs the customs at each end.
  - The merchant traffic pays customs, and books each voyage to her home town.
- **Art:** `ShipArt` recolours the pennant's three exact shades to a nation's colours. `town.py` gains a chancery painter with the realm's flag on its tower.
- **New tests:** 30 in all.
  - `tests/test_nations.py` covers:
    - the realms and their flags;
    - customs;
    - budgets, reviews, outlays and years of rise and fall;
    - burden and slow markets;
    - registering;
    - saving;
    - merchant ships paying customs;
    - pennants.
  - `tests/test_fortunes.py` covers:
    - levels and bounds;
    - specials opening in thriving towns;
    - growth;
    - plague;
    - poor towns' greater risk;
    - voyages lifting and sinking their towns, yours too;
    - the chancery's report.

## 0.15 — 2026-12-04: Sound in the game

### Playing

The 0.12 sound library now plays, following what happens on the voyage.

- **Beds that rise and fall:**
  - the sea, always;
  - the shore lapping as you close the coast;
  - a port's market murmur as you approach, filling the air once you're docked at its stall;
  - the inn's crowd at the inn;
  - a breeze as the wind freshens (a dry desert air in the Red Sea), and storm wind from a fresh breeze up;
  - rain in a northern gale, and a downpour in any storm.

  In port, the sea and shore step back to a faint wash under the market (fainter still indoors at the inn and the counting house), and the town breaks the wind.
- **Cues for what the crew does:**
  - paddle strokes while you paddle;
  - the mooring line when you make fast or cast off, and the cable at the anchor;
  - canvas flapping when you reef or shake out, and sails flogging head to wind;
  - the rig groaning while it strains;
  - a sail tearing when it splits, and tearing, timbers and rig together when the mast goes;
  - the timbers jarring on a shore strike.
- **Cues for trade and the world:**
  - coins on each purchase or sale, and crates as cargo comes or goes;
  - occasional creaks from a working ship, more as it blows;
  - gulls near land and piers, and footsteps on the pier in port;
  - gusts on sharp rises in the wind, and distant thunder in a storm.
- **V sets the volume:** full, half or off. The choice is remembered between sessions, beside the saved voyage.

### Charts

- **Two Baltic gaps opened.** Off south Langeland, an islet sat a tile's corner from the next island. The gap looked open, but the raft couldn't pass it. The islet is gone now, and so are two tiles at a similar pinch a few leagues east.
- **The chart tool catches these gaps now.** `tools/europe.py` already opened gaps between water the raft couldn't otherwise reach. Now it also opens a gap where the water on either side joins only the long way round, more than four tiles off. Biscay and Iberia came out unchanged, and the Narrow Seas and Red Sea pass the stricter check as they are.
- **New tests** in `tests/test_ships.py` cover such a gap and sail the raft through the Langeland one.

### Under the hood

- **New `audio.py`:**
  - A `Soundscape` decides the beds' levels and the cues from the voyage's state, frame by frame. It plays nothing itself, so it can be tested.
  - A `Soundboard` plays that through pygame's mixer: each bed on a reserved channel, easing toward its level, and the cues taking turns through their recordings.
  - A voyage taken up from a save, a fresh start, a new sea or a new ship isn't heard as a change, so loading doesn't ring coins.
- **Costs:** the whole library loads in about 0.35 s, and sound costs about 0.04 ms a frame. `Soundboard.update` is now one of the benchmark's timed parts.
- **Silent where it should be:** the Soundboard stays silent without a sound card, and the tests use SDL's dummy audio driver, so they make no noise.
- **New tests** in `tests/test_audio.py` (13 in all):
  - every recording named is in the library;
  - docking, the anchor, trading, reefing, a split, strain, the mast and a shore strike each cue their sounds;
  - the paddle strokes in time;
  - a loaded voyage makes no false cues;
  - storms howl, pour and thunder;
  - the Red Sea's breeze is dry air;
  - the market and inn beds, and the shore by distance;
  - the Soundboard runs without a sound card and remembers its volume.

## 0.14 — 2026-12-03: Comparing benchmark runs between machines

### For testers

- **Compare two runs.** `tools/benchmark_charts.py --compare A.csv B.csv --names A B --out <folder>` draws two runs side by side. It reads each run's refresh rate, and so its frame budget, from the `.txt` report beside the `.csv`.
  - `compare-tail.svg` shows draw time from the median frame to the worst. The axis spreads the tail out, so each step right is ten times rarer (p90, p99, p99.9).
  - `compare-timeline.svg` shows each run frame by frame on a shared scale, with the close-view and whole-chart stretches shaded.
- **The first comparison** is in [docs/benchmarks/machines](docs/benchmarks/machines). It sets Roger's machine (0.12, 60 Hz) against Antler's (0.13, 144 Hz), with both runs' reports and CSVs.

![Draw time from the median frame to the worst, on each machine](docs/benchmarks/machines/compare-tail.svg)

![Draw time frame by frame on each machine](docs/benchmarks/machines/compare-timeline.svg)

| Draw time | Roger (i9-12900KF, Python 3.14, 60 Hz) | Antler (i9-12900K, Python 3.12, 144 Hz) |
| --- | ---: | ---: |
| Median | 5.0 ms | 4.6 ms |
| p99 | 37.2 ms | 12.4 ms |
| Worst | 65.8 ms | 35.0 ms |
| Frames over 16.7 ms | 30 (1.8%) | 1 (0.1%) |

**Roger's slow frames came almost exactly once a second, and the cause was the machine, not the game.** The comparison ran on nearly the same CPU, with the same median, but the slow frames differed:

- Roger's slow frames came 1.00 s apart, in windowed and headless runs of 0.11 and 0.12 alike. Antler's had no such rhythm.
- **It wasn't the game.** A compiled C loop with no game code slowed down 6.5 times on the same beat, as did Python 3.12. Probes on two P-cores and an E-core all stalled at the same instant, so the whole CPU was stopping at once.
- **The cause was netdata,** a system monitor running on that machine. Its `debugfs.plugin` reads every hardware sensor through libsensors once a second. On Dell and Alienware machines, the fan and temperature sensors go through the `dell_smm` driver, which asks the BIOS for each reading. While the BIOS answers (a system management interrupt), every core is frozen. Each Dell sensor read took 3–21 ms, and the plugin's sweep froze the machine for 45–60 ms each second. The plugin's busy moments (x.29–x.34 s) lined up exactly with the stalls (x.29 s). Reading the sensors by hand at other moments caused new stalls at exactly those moments.
- **The fix** was to turn off netdata's debugfs plugin: set `debugfs = no` under `[plugins]` in `/opt/netdata/etc/netdata/netdata.conf`, then restart netdata. Alternatively, keep it and set `update every = 10s` under `[plugin:debugfs]`, for one stall every ten seconds instead of every second.

The same headless benchmark on Roger's machine, before and after turning off the plugin (`roger-0.14-netdata-fixed` in [docs/benchmarks/machines](docs/benchmarks/machines)):

| Headless | Before (0.11) | After the fix (0.14) |
| --- | ---: | ---: |
| Visible hitches | 38 (2.3%) | 1 (0.1%) |
| Frames over 16.7 ms | 42 (2.5%) | 3 (0.2%) |
| p99 | 45.9 ms | 14.9 ms |
| Worst | 68.5 ms | 40.6 ms |
| Median | 7.6 ms | 7.5 ms |

The few slow frames left are the close view painting new terrain, as on Antler's machine.

## 0.13 — 2026-12-03: Saving and continuing a voyage

### Playing

- **Your voyage is saved.** It's saved each time you dock, when you press F5, and when you quit.
- **Continue** heads the opening menu when there's a saved voyage. Click it, or press Down and Enter.
- **F9 goes back to the last save.** A wreck is never saved, so after one, F9 returns you to your last port of call. Enter still sets out afresh.
- Everything comes back as it was: the ship, crew, hold, coins and counting-house books, the weather, every port's market, inn and prosperity, the merchant ships of every sea you've reached, and the ship's log.

### Under the hood

- **New `save.py`.** Each Voyage field has a codec. A test fails if a new field is added without one, so new game state can't be silently left out of saves.
- **Save files.** Saves are versioned JSON (`format` 1), kept in the platform's application-data folder, or in `AGAINST_THE_CURRENT_SAVES` when that is set. Each save is written to a temporary file and then swapped in, so a crash never leaves half a save. The save before the last is kept as `voyage.previous.json`.
- **Bad saves are refused.** A save from a newer game, or one that is spoiled, is refused with a notice rather than misread.
- **Traffic moved out of `SeaView` in `main.py`.** Merchant traffic now lives in a dictionary of its own, keyed by sea, so it can be saved, restored and kept sailing before a sea's chart has been painted.
- **Saving is off for the benchmark.** It passes `saving=False`, and the tests write to a temporary folder, so neither ever touches the player's save.
- New tests in `tests/test_save.py`:
  - a full voyage round-trips exactly through JSON;
  - a loaded voyage sails on exactly as the original would have;
  - shares stay tied to the merchants' own ventures;
  - the save before the last is kept, and bad saves are refused;
  - docking, quitting and Continue work in the real loop;
  - F9 works after a wreck;
  - the benchmark leaves the save alone.

## 0.12 — 2026-12-03: Sound library for sea, weather, and harbor

- Added 31 sound effects and ambience recordings. The library covers open water, shoreline, gulls, markets, taverns, oars, and trades.
- Added gentle breeze, storm wind, gusts, light and heavy rain, and distant thunder, plus cues for rigging strain, sail damage, mooring, pier footsteps, and cargo handling.
- The [audio cue sheets](assets/audio/README.txt) list durations, intended uses, and credits. In-game playback and music are future work.

## 0.11 — 2026-12-03: Smoother frames, and a benchmark anyone can run

### Playing

- **Fewer stutters.** Frames that took too long to draw happen half as often, and the worst stalls are about half as long (see the benchmarks below).
- **Scaling to the window moved to the graphics card.** The game still draws on a 2560 × 1440 canvas. That canvas used to be shrunk on the processor every frame. SDL now scales it on the GPU when the frame is shown, so this costs nothing at any window size.
- **Vsync.** Frames are paced to the screen's refresh rate, read from the display (60 Hz if it can't be read), so there's no tearing and no busy-waiting.
- **The window starts sized to fit the desktop.** It can be shrunk to a quarter of the canvas. F11 still toggles full screen.

### Under the hood

- **Text is rendered once.** Each typeface keeps its recently rendered lines, up to 4,000 per face. The sidebar, port panels and chart labels no longer re-render the same words every frame.
- **Ship images have a budget.** Each frame renders at most one new ship image, which takes about 6.5 ms. Any other ship that needs a new heading or wind borrows the nearest image already drawn (within three steps of each) until its turn comes. A fleet turning together no longer costs a stall.
- **The close view paints in stages.** One chunk of close-view terrain takes 20–35 ms to paint. That used to land on a single frame. Now it is painted a stage at a time (land, depths, shoals, texture, beaches, shading, props, buildings), with about 4 ms of painting per frame. The finished chunk is identical, byte for byte.
- **Water culling.** Wave crests and surf are kept in a 240 px grid. Only the cells on screen are drawn, in one batched blit.

### For testers: `python main.py --benchmark`

The game can benchmark itself. It sails a scripted voyage for about 30 seconds: a cog under way in the Narrow Seas, turning steadily, with the close view on for a stretch and the whole chart for a moment. Then it prints a report.

```sh
python main.py --benchmark                     # in a window, as a player sees it
python main.py --benchmark --headless          # no window: for comparing code changes on one machine
python main.py --benchmark --window 1920x1080  # a window of this size, whatever the desktop
python main.py --benchmark --frames 3000       # a longer run
```

The report covers:

- the machine: OS, CPU, Python, pygame and SDL versions, video driver, desktop and window size, refresh rate;
- the median, p90, p99 and worst times;
- the visible hitches and the frames over budget;
- where the time goes, by part of the game;
- the eight slowest frames.

It is saved beside the game as `benchmark-<version>-<time>.txt`, with every frame's times in a `.csv` of the same name. Nothing personal is recorded. Run it on another machine and send both files back to compare.

`tools/benchmark_charts.py <folder>` draws the graphs below from a folder of `before-*.csv` and `after-*.csv` files.

### Benchmarks: 0.10 → 0.11

Both versions ran the same scripted voyage on one machine:

- i9-12900KF, Linux 6.8, X11;
- a 60 Hz screen, so the budget is 16.7 ms a frame;
- pygame-ce 2.5.8, SDL 2.32.10, Python 3.14.

There were 1,670 frames per run, and the first 30 were left out while the game settled. The raw per-frame data and the 0.11 reports are in [docs/benchmarks/0.11](docs/benchmarks/0.11).

![The slowest tenth of frames, 0.10 against 0.11, for each setup](docs/benchmarks/0.11/draw-tail.svg)

![Share of frames over budget and the slowest frame, 0.10 against 0.11](docs/benchmarks/0.11/over-budget.svg)

**Draw time**: how long the game took to draw a frame, before showing it. This is the fairest comparison across the two versions.

| Setup | Version | Median | p99 | Worst | Frames over 16.7 ms |
| --- | --- | ---: | ---: | ---: | ---: |
| Headless | 0.10 | 5.8 ms | 36.7 ms | 84.0 ms | 67 (4.0%) |
| Headless | 0.11 | 6.2 ms | 39.8 ms | 67.0 ms | 42 (2.5%) |
| Window 2560 × 1440 | 0.10 | 5.9 ms | 41.0 ms | 93.1 ms | 77 (4.6%) |
| Window 2560 × 1440 | 0.11 | 5.0 ms | 35.1 ms | 53.5 ms | 30 (1.8%) |
| Window 1920 × 1080 | 0.10 | 5.4 ms | 40.3 ms | 109.1 ms | 65 (3.9%) |
| Window 1920 × 1080 | 0.11 | 5.2 ms | 41.6 ms | 51.9 ms | 33 (2.0%) |

**Showing the frame** (the median of `present`, in ms):

| Setup | 0.10 | 0.11 |
| --- | ---: | ---: |
| Window 2560 × 1440 | 1.9 | 10.7 |
| Window 1920 × 1080 | 3.3 | 10.4 |

0.10 shrank the canvas on the CPU for 2–3.5 ms a frame. 0.11 hands the canvas to the GPU, and with vsync the present call then waits for the screen. The 10 ms is idle waiting, not work, and it is also why the windowed "work" median is now 16.6 ms: exactly one refresh.

**Visible hitches** (frame-to-frame interval over 25 ms):

| Setup | 0.10 | 0.11 |
| --- | ---: | ---: |
| Headless | 67 (4.0%) | 38 (2.3%) |
| Window 2560 × 1440 | 71 (4.3%) | 50 (3.0%) |
| Window 1920 × 1080 | 68 (4.1%) | 56 (3.4%) |

Caveats when reading these numbers:

- **Vsync is stricter.** With vsync, a frame that misses one refresh waits for the next, so its interval is 33 ms. That means 0.11's hitch count in a window catches frames with about 17 ms of work, where 0.10 needed about 25 ms. Compare draw time and the worst frames, not hitches alone.
- **Runs vary.** Repeat runs of 0.11 in a window measured between 1.9% and 3.4% hitches.
- **Most of the remaining slow frames are the CPU, not the game.** The test machine runs the `powersave` governor, and the same fixed work sometimes takes 3–6 times longer. A performance power profile should tighten the tail. Comparing other machines will tell.
- **The median draw time hardly moved, by design.** The work was aimed at the slow tail: the frames you see as stutters.

### Files

- New: `benchmark.py`, `tools/benchmark_charts.py`, `tests/test_performance.py`, `docs/benchmarks/0.11/`.
- Changed: `main.py` (window, vsync, `--benchmark`), `ui.py` (text cache), `ships.py` (render budget), `close.py` (staged painting), `terrain.py` (water culling).

## Earlier versions

- **0.10 — 2026-12-03:** European seas, data files, regional goods, the hold, and weather: spells, gusts, storms, reefing, overpressed sail and dismasting.
- **0.09 — 2026-12-02:** Northern port scenes for the Narrow Seas.
- **0.08 — 2026-12-02:** Narrow Seas, the sea menu, the close view with towns and industry, and reefing sails.
- **0.07 — 2026-12-02:** Ships to buy, sailing by the wind, the inn, the counting house, and a wider world.
- **0.06 — 2026-12-02:** A period shipyard, living ships, the market stall and bulk trading.
- **0.05 — 2026-12-01:** Pixel-art ships, the terrain chart and the navigator's desk.
- **0.04 — 2026-12-01:** A Red Sea voyage with trade, currents and survival.
- **0.01–0.03 — 2024-12-31:** First prototype: lumber, repair and hitpoints.
