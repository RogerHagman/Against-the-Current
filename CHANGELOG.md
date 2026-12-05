# Changelog

Every version of Against the Current, newest first. Each versioned commit adds its entry here.

A new feature or mechanic raises the middle number (0.18, 0.19); a fix to a released version raises the last (0.18.1, 0.18.2).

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
