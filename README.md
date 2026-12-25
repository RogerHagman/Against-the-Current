# Against the Current

The game opens on a choice of waters: the Red Sea around 1300, or one of eight European seas around 1350: the Narrow Seas (the English Channel, the southern North Sea and the Irish Sea), the Baltic, the Bay of Biscay, Iberia and the Strait, the North Sea, Ireland, the Gulf of Finland and the Western Mediterranean. Pick one with the arrow keys and Enter, or click it. The Red Sea is a voyage of its own. The European seas are one chart cut into sections: sail off the edge of one and you come out on the next, at the same longitude and latitude, with the notice "You sail on into the Baltic." The Narrow Seas join the Baltic round the Skaw, Biscay off Brittany, the North Sea off the Firth of Forth and Ireland west of Wales; the Baltic joins the North Sea in the Skagerrak and the Gulf of Finland off Reval; Biscay joins Iberia off Portugal, and Iberia joins the Western Mediterranean east of Cartagena. An edge with no sea beyond it holds like a shore.

In the Narrow Seas you start on a raft off the North Foreland and trade between London, Brugge, Southampton, Calais, Harfleur, Bremen, Bristol, Newcastle, Dublin and Chester in wool, wine, salt and Baltic goods, among tides, sandbanks and grey water. Not every port has everything: Calais, the wool Staple, has no shipyard, and Bristol has no counting house. The ships are the north's: the færing, a Norse four-oared boat with a small square sail that is the first step up from the raft, then the balinger, the cog and the hulk.

The other European seas:

- **The Baltic.** Start in the Bay of Lübeck and trade grain, herring, furs and wax between Lübeck, Copenhagen, Visby, Danzig, Riga, Stockholm, Kalmar and Hamburg up the Elbe. Kalmar has no counting house. Its yards build the north's ships.
- **The Bay of Biscay.** Start off Belle-Île and trade Gascon wine and bay salt between Nantes, La Rochelle, Bordeaux, Bayonne, Bilbao, A Coruña and Porto. Bilbao has no counting house. Every yard builds the fishing caravel, a small one-lateen boat that is the first step up from the raft. The northern yards also build cogs and balingers; Porto and the Spanish ports build caravels and naves.
- **Iberia and the Strait.** Start off the Algarve and trade between Lisbon, Lagos, Seville, Ceuta, Málaga, Cartagena and Salé. Lagos and Cartagena have no counting house. Ceuta, Málaga and Salé are Muslim towns, with minarets and the Red Sea's port scenes; the Christian ports are whitewashed under terracotta. The Strait's current runs east into the Mediterranean, so sailing west through it is slow work. Its yards build fishing caravels, caravels and naves.
- **The North Sea.** Start off the Firth of Forth and trade between Leith, Aberdeen, Kirkwall in Orkney and Bergen, the Hanse's Norwegian staple: stockfish, train oil, whetstones and hides. Scotland holds the first two, Norway the others. Aberdeen and Kirkwall have no counting house.
- **Ireland.** Start off Cork and trade salmon, hides and frieze between Waterford, Cork, Limerick up the Shannon and Galway, under the English crown. Cork and Limerick have no counting house.
- **The Gulf of Finland.** Start in the open gulf east of Reval and trade flax, potash, furs, walrus ivory and caviar between Reval and Narva (the Teutonic Order's), Viborg (Sweden's) and Novgorod, the great Russian republic at the Neva's mouth, whose furs and wax feed the whole Baltic.
- **The Western Mediterranean.** Start off the Gulf of Lion and trade between Barcelona, Marseille, Genoa, Pisa, Tunis, Bougie and Valencia: coral, paper, soap and Saharan gold dust. Genoa and Barcelona keep chart houses; Tunis and Bougie are the Hafsid sultan's, Muslim towns with the Red Sea's port scenes, and the four Christian ports from Barcelona to Pisa hang Roger's Mediterranean paintings in every building.

Each sea you reach keeps its own markets, inns and towns, and the merchant ships of every sea you have visited keep sailing while you are elsewhere.

The first Red Sea voyage starts at anchor on a raft. Press Space to get underway, read the wind and current, and trade between five ports: Quseir in the north, Jeddah, Suakin, Massawa, and Aden beyond the strait of Bab al-Mandab. Trade your way up from the raft to a sewn ship of your own, sign on a crew, and put your savings with the Karimi merchants' counting house or into shares in the merchant ships that ply the same sea.

The game world is grounded in real geography and real ports. The chart is north-up, drawn from a [Natural Earth coastline](https://www.naturalearthdata.com/downloads/10m-physical-vectors/) with compressed distances, a widened east–west scale, and piers placed in navigable water. It is larger than the window: the view follows your ship, and M shows the whole chart.

## Ship viewer

Press **V** at the opening menu or click **Ship viewer**. All 14 ships share their designs with the sailing game. The viewer adds finer fittings, animated crew drills and longer hull proportions for close inspection. The viewer leaves your voyage and saves untouched.

- Click a thumbnail or use Left and Right to switch ships. Drag to rotate and tilt, right-drag to pan and use the wheel to zoom. **J** opens the Helm close-up. Press **K** there to watch the steering crew put the helm over. **C** focuses on the deck, **F** fits the ship and **T** toggles automatic rotation.
- Select the wind and set sail with **0** for furled or **1–4** from close-reefed to full sail. **W** replays hauling the bowlines and **D** repeats the reefing drill. Each 14-second sail change gives the crew time to climb, work along the yard, and return to deck. Press **Y** for the Aloft close-up or **C** to watch the lines being hauled on deck. The raft keeps its mat sail.
- **Q** calls all hands to reef. The captain signals from aft, then the watch rushes on deck. Some climb the rigging while others haul the lines. The default is close-reefed. Choose a smaller sail than the one currently set with **1–3** during the call to change the order. If already close-reefed or furled, the crew work on deck only. Drag to take over the camera. **L** shows the crew reading the water and **H** shows repairs.
- **K** starts a three-second tack in the current view. The crew are already on the lines and the helm goes over as the captain calls. **J** stays with the helm, **C** stays on deck and **F** shows the full turn. Press **K** again after the turn to tack back.
- **Space** pauses motion while you look around. **R** resets the view and **Esc** returns to the menu.

## Food, water, and trade

You start with 1,000 coins, five food, and six water. A day on the voyage clock lasts a real minute, so an hour is two and a half seconds; to play faster or slower, set `day_seconds` under `[time]` in `data/economy.toml` (30 plays twice as fast, 120 half as fast, from 6 to 96), and everything keeps pace together. Every time below is in game hours. After getting underway, you alone use one food every 15 hours and one water every 10 hours at sea, including while anchored; a crew eats more (see below). Running out of either drains health.

**Rations.** Press P for the rations: how much of a full ration the crew is given of food and water, from half to half again, and of the stores the chandler sells (below). Short rations make the stores last longer, but the crew's health wears a little while they're on them, and more the shorter they go: the toll grows with the square of the shortfall, so nine-tenths rations are barely felt, four-fifths wear a little, and half rations wear the crew down fast. The menu says which in words. It is far better to go on 80% rations early than to run out in the last days of a voyage. Generous rations rest the crew while they last. Ale, wine and aqua vitae are given only while the cold bites, and vinegar (for posca, water cut with vinegar, which quenches longer) only in the heat, each at its own ration, none at all up to half again: each spares the crew a share of the bite (ale 30%, wine 45%, aqua vitae 70% at a full ration), and several together each spare their share of what's left. Remedies dress the crew's hurts when their health falls below 60, restoring 25 each. The menu shows what is aboard, how long it lasts at sea, and what each ration costs or gives. The numbers are under `[rations]` and `[stores]` in `data/economy.toml`.

Docking opens the port: up to seven places along the quay, as tabs (click them, or use Left and Right). Each has a painted scene and a word from whoever keeps it.

- **Market.** Every port sells food and water, and up to seven wares of its own: salt, cloth and spices nearly everywhere, and the goods of its region. Grain is cheap at Quseir, Danzig and Salé and dear in the Hijaz, the wine country and the garrison towns; wool goes from England and Castile to the looms of Brugge; herring from the Scania market; furs and wax from Riga and Visby; Swedish and Biscayan iron; Gascon wine; English and Hanseatic ale; aqua vitae from Bordeaux, La Rochelle and Lisbon; Andalusian oil and fruit; Moroccan leather; Nasrid silk; and in the Red Sea, dates, frankincense and Ethiopian ivory. Prices follow each port's stock against its demand, move with every unit you trade, and drift back toward the port's usual level a little each day as caravans and other ships come and go. The board tells you each good's mood, Wanted, Steady or Glutted, and the merchant names what he is short of and what is piling up.
- **Rare wares.** Every ware in your hold has a value in every port, even where the market doesn't list it: the port buys it as a rarity. Luxuries such as silk and furs fetch a premium for the first bales; bulk goods such as timber and grain fetch little far from home; and few buyers want either, so the price falls fast as you sell. A port's faith matters too: no Muslim port will buy wine. Sell rare wares from the hold; the merchant mentions the ones he would take.
- **Special goods.** Some ports keep their best ware back for merchants they know: Aden's frankincense, Massawa's ivory, London's wool, Bordeaux's wine, Bilbao's and Stockholm's iron, Visby's furs, Riga's wax and Málaga's silk. Sell enough there and the merchant brings it out; until then he hints at what it would take.
- **Chandler.** The ship's stores: ale, wine and aqua vitae against the cold, vinegar against the heat, and remedies for the crew's hurts, each up to your ship's stores of a provision. A Muslim port's chandler sells no drink. They are kept in the ship's stores, not the hold, and the rations (P) set how they're given.
- **Shipwright.** Buy a bigger ship, with your old one taken in part exchange at a price that falls with the state of her hull. Beside the shipwright's words, a picture shows the ship under the cursor or chosen in the list under full sail, or your own as she lies. Buy lumber or cannonballs, or pay the yard to make the hull good. Cannonballs cost 5 coins each and use the standard lot sizes. The count starts at zero and is saved with the voyage. Rig an awning over her deck (40 coins and 2% of her price) and the crew is spared 30% of the heat's bite; it goes with her when you trade her in, and a raft has no deck for one. Each port builds what its yards know. Register your ship here to fly the flag of the nation that holds the port (see Nations below).
- **Inn** (the funduq, the merchants' inn of the period's ports). Sign on sailors from the day's pool for a fee, or pay them off. Buy a round to hear what another port is paying, and the freshest word of the towns you haven't heard yet, in this sea or another; the innkeeper's box shows what you heard while you stay in port, and the ledger's News keeps it. Three officers seek a berth at each inn, a different job each, changing every week: sign one on for his fee into an officer's berth (see Officers and skills below).
- **Counting house.** The Karimi house keeps your account in every port. It deals at the rates of the flag you fly, which the nation sets and moves (see Nations); a raft, flying none, gets the house's own: deposits earn 0.6% a day, and loans cost 1.5%. The title bar shows both rates in brackets beside the account and the loan. It lends up to a limit set by your ship and your shares; let a debt run far past the limit and the house takes your deposits and then your shares. You can also buy shares in the ventures of the sea's six merchant ships, which set out from its ports in turn. Click any of them on the chart or in the close view to read her card: her picture, name and flag, who owns her and her home port, where she lies or is bound and with what, what she lifts, her shares' prices and yours, and her latest news. Tab or Right steps to the next ship of the sea, Left to the one before, and Esc or a click outside closes it. Within three tiles of her, Hail (or Enter) speaks her: her master calls across what she carries and what he reckons it fetches where she's bound, and her crew passes on any word of the towns you haven't heard; her card shows what they called across. A master has nothing new to tell for half a day after. When a ship comes in, she sells her cargo in the real market, and 70% of the profit is paid to the shareholders' accounts; a reef, pirates or spoiled bales cut the value of her shares. The house pays you in at once, but you hear of it only as merchants did: the house's factor in that port writes to you, and his letter waits at the next counting house you put in at, shown under the keeper's words. Lie in the port as she comes in and you watch her unload. Bad news runs ahead of the letter: a loss is waterfront talk at once, for a sailor at the inn or a ship you hail to tell you, so a captain who listens can sell her shares before the letter comes.

- **Guildhall** (the wakala in the Red Sea). Every port with a market has one, where its merchants, guilds, crown and harbour master post jobs: freight to carry, guild orders to fill, envoys to carry and rescues at sea (see Jobs at the guildhall below).

Medieval Islamic law frowned on interest, so the period's houses usually framed their returns as a share of the profit of a partnership (a *qirad*). The game simply pays it daily.

### Nations

Every port belongs to a realm of its sea's era, and flies its flag on the chart and over the port screen.

- **The realms.** In the Red Sea, c. 1300, these are the Mamluk Sultanate (Jeddah, Quseir), the Rasulids of Yemen (Aden), Dahlak (Massawa) and Suakin. In the European seas, c. 1350, there are 12 realms:
  - England, which holds Calais and Gascony as well as its own ports;
  - France, Flanders and Brittany;
  - the Hanse towns, Denmark, Sweden and the Teutonic Order;
  - Castile, Portugal, Granada and the Marinids.
- **Customs.** Each nation's customs take a share of every sale and purchase in its markets, already counted in the prices on the board:
  - the Hanse's 2%;
  - England's 4%;
  - a tenth in Castile, Portugal, Granada and Morocco;
  - Mamluk Jeddah's 15%.

  A foreign ship, or one flying no flag, pays half as much again. You start stateless on the raft.
- **Your flag.** Once you own a ship, register her at any shipyard for 4% of her price. She then flies that nation's flag, and its ports charge you its own rate. You can register elsewhere later, but you fly one flag at a time.
- **Treasuries rise and fall.** Every realm in the world keeps a treasury from the first day, whether or not you have reached its sea.
  - **Income:** each dawn it takes a head tax on its people (a hundredth of a coin each) and customs on its towns' own trade. Customs paid by you and by the merchant ships come on top.
  - **Costs:** it pays its ports' upkeep (garrisons, harbours, officials), sized so an ordinary year about pays its way.
  - **Outlays and windfalls:** now and then it fits out war galleys, pays a ransom or buys grain in a hungry year. Less often it has a rich harvest or is paid an indemnity.
  - **Reviews:** every ten days the crown looks at its treasury. When the treasury runs short and isn't recovering, it raises its customs a step; when it overflows and isn't falling, it lowers them.
  - **What money costs:** each realm has its own usual rates for a loan and a deposit at the counting house, cheapest in Brugge's Flanders (1.0% a day on a loan) and dearest in France at war and under the Mamluks (2.0%). Moving them is a separate action, which a crown takes at most once in 30 days. Short of coin, it borrows from the houses and money grows dear: both rates rise 0.1% a day. Flush, they fall 0.1%. In ordinary times it eases them a step back toward its usual. A loan never runs below 0.5% or above 4% a day.
- **Heavy taxes wear on trade.** A nation's burden follows its tax rate over about a month. Above 6% it slows that nation's markets, so stock comes back more slowly once bought out. It also shrinks its towns' trade, and with it what the customs bring in. At 16% and above, both run at a third of their usual pace. Merchant ships weigh the customs at both ends before they load, so heavy duties leave them sailing light, and the goods stay where they are.
- **Merchant ships** fly their home port's flag, and pay its own rate there and a foreigner's rate elsewhere.
- **The chancery** (the dīwān in the Red Sea) is a new building in most ports, with the port's flag on its tower. For 40 coins its clerks sell a report on every realm:
  - its treasury, and how it moved over the last month;
  - its customs;
  - whether its trade is brisk, slowed or strangled;
  - its power: for now a point for every 100 soldiers in its garrisons (its warships will count too, in a later version);
  - how its purse stands: flush, sound, straitened or in debt, or at war, or troubled by a crisis;
  - its latest news, and its wars and crisis, shown when you point at the realm.

  The report is dated: it shows the world as it stood when you bought it. For 30 days after you buy one, the header of every port screen, under the tabs, shows the port's garrison and its population as the report has them.

### Wars and crises

Realms that fought each other in the game's centuries go to war now and then: England and France, France and Flanders, France and Brittany, England and Castile, Denmark and the Hanse, Denmark and Sweden, Castile and Portugal, Castile and Granada, Castile or Portugal and the Marinids, and in the Red Sea the Mamluks against the Rasulids or Suakin. A war lasts two to five months. Any realm may also meet a crisis for one to three months: a failed harvest, a disputed succession, or its great lords in revolt.

- **Customs:** a realm at war adds 2% to its customs while it lasts, on top of what its treasury sets; a disputed succession adds 3%, a revolt 2%.
- **Its treasury:** a war costs a realm 80% of its upkeep again every day, more than the levy brings in, so a long war empties the treasury and the crown raises its customs further. A crisis costs a one-off outlay.
- **Prices:** at the outbreak of a war the realm's ports pay more for raw materials and provisions (timber, iron and victuals for the fleets) and less for luxuries, and while it lasts their trades rest there. A failed harvest raises foodstuffs and provisions; a disputed succession lowers luxuries; a revolt raises raw materials.
- **Enemy flags:** while two realms are at war, a ship flying one's flag can't trade in the other's markets or take jobs at its guildhalls. Fly another flag, or wait for the peace.
- **News:** a war or crisis that touches your flag or the sea you're in is the dawn's news at once; word of the rest waits to be told at the inn or by a ship you hail. The chancery's report always has it.

- **Garrisons and power:** every port has a garrison, kept by its realm: one man for every 67 or so of its people (never fewer than 40), more in a martial realm such as the Mamluks, the Teutonic Order, France or Denmark. A realm's power is a point for every 100 soldiers in its garrisons; once warships come, it will count them too. At war a crown musters its garrisons to half again their size, a little each day, and loses men to the fighting, more the stronger its enemy stands against it. A crown short of coin can't pay them all and they dwindle to three quarters; in a crisis a fifth are wanted elsewhere.
- **Peace terms:** when a war ends, the realm with less power pays the stronger fifteen days of its own upkeep, as far as its treasury runs.

The rules are under `[wars]` and `[garrisons]` in `data/economy.toml`.

### Investing in industry

The counting house is split into three sections, chosen with the tabs under its title or with [ and ]: Account (deposit and loan), Industry, and Shares (each ship's venture). Industry lists the town's projects, then each new industry the town's ground can take on a site still free, making a good its market deals in: a windmill for grain, a sheepfold for wool, a vineyard, a cloth yard, a timber camp, a mine for iron, salt pans, a date grove, a fishery, or in the Red Sea an incense grove. Each costs 1,000 to 3,500 coins to raise, and a port takes at most three projects, under way or standing.

An industry belongs to the realm, not to you. You fund its creation, and it is slow work:

- **Begin it** with a lot of your coins (Begin, with 100, 500 or 1,000, or All to pay the whole of it). The port's merchants put in their own share every day too, a little under 1% of its price on an ordinary day and more in a prosperous town, so a project the merchants carry alone takes about four months to fund. Add more whenever you put in (Add) to hurry it along.
- **Then it is built:** once paid for, it takes 20 days and 6 more for every 1,000 coins of its price, so 26 to 41 days. The news tells you when building begins and when it stands.
- **Your name:** every 1,000 coins you put in raises your name with the realm half a point, as you pay it.
- **Your discount:** once it stands, the port's market sells you its good for less, for good: up to 20% off, by your share of its price. Pay half of it and you get 10%.
- **It stands round the town** in the close view, and counts toward the town's and the realm's industries, so it can open a port's special good that wants one.
- **Its good:** the market's ordinary stock of it grows by a quarter, so it comes cheaper there and comes back sooner when bought out.
- **The town** gains two points of ordinary prosperity for good, and so the realm gains the trade and customs that brings.
- **In the ledger,** the Investments page shows what you have put toward industries and in how many towns. They aren't yours, so they add nothing to your worth.

The rules are under `[industry]` in `data/economy.toml`.

### Towns' fortunes

Every port has a prosperity and a population, and both move.

- **Ships make their towns.** Each merchant ship's profits and losses go into her home town's ledger, and every 1,000 coins, either way, moves its prosperity a point. A wreck, pirates or spoiled bales cost two points more. With your ship registered in a port, your profits count for that port too.
- **Levels.** A town is ruined, poor, steady, thriving or rich, by its prosperity against the ordinary.
  - A thriving or rich town brings its special good to market for anyone, without waiting for you to earn it.
  - Rich towns grow, and ruined ones dwindle.
  - Each town drifts a point back toward the ordinary every 20 days.
  - Prosperity also sets how many industries stand round a town, and how much trade, and so customs, it brings its nation.
- **Disasters.** Plague, famine and fire can strike any town, and poor towns are three times as likely to be hit as steady ones (ruined towns six times). The plague kills from a sixth to two fifths of a town. Fewer people pay less head tax, and every disaster costs the town prosperity. You hear of disasters in the sea you're in, and the chancery hears of all of them.

### Prices and trades

A good's price in a port compounds five things:

| Part | What it is |
|---|---|
| **Base price** | The good's price in that port: its own, unless `data/goods.toml` gives the port another. |
| **Rarity** | A multiplier, by how rare the good is there. It is *plentiful* (×0.85) where the port makes it, *common* (×1) in most places, *scarce* (×1.15) where few ports of the sea list it, and *rare* (×1.2) or *exotic* (×1.4) where the market doesn't list it at all and you sell it as a rarity. Exotic means no port of that sea lists it. |
| **Price level** | A share of the ordinary, moved by the good's trade (below). |
| **Faith** | What the port's faith makes of the good. No Muslim port buys wine. |
| **Stock** | Scarcity or glut on the shelf, moved by every unit traded. |

Then come the merchant's markup or cut, and customs.

Every good belongs to a **trade**: provisions, foodstuffs, textiles, raw materials or luxuries. Every port keeps a price level for each trade, and each good keeps its own. They pull on each other by a share:
- When a trade moves, each of its goods in that port moves half as far.
- When a good moves, its trade moves a quarter as far.

These move the trades and goods:
- **Booms and slumps:** now and then a port's trade booms or slumps, and you hear of it in your own sea.
- **Towns' fortunes:**
  - Famine raises foodstuffs and provisions, fire raises raw materials and textiles, and plague lowers every trade.
  - A rich town's luxury trade rests higher, and a ruined town's lower.
- **Your trade:** selling a good in bulk lowers its price level in that port beyond the shelf, and buying in bulk raises it. Each pulls its trade a little.
- **Customs:** a realm whose customs strangle trade sees its trades rest lower.

Every level settles back day by day: a trade toward its rest, and a good toward half of its trade's rise or fall.

**The market's layout.** The market lists its goods in a table (ware, demand, buy and sell prices) beside a panel on the chosen one: its painting, its trade, how much is in store and aboard, the lot chips, and Buy and Sell buttons that say what they'd do ("Buy 5 · 130"), with a word from the merchant about the good. B and S, 1 to 4 and Shift work as before.

**Reading the books.** The market's third section, **Market Rates**, lists every ware you have come across (in the markets of the ports you have visited, your hold and your warehouses), by trade and name (a Category chip steps through the trades), twelve to a page with arrows beside the chip, with each one's market rate. A ware this market doesn't trade has no buy price, only what a rare buyer here would pay for it, and the ledger card says whether the good is traded in this port. The section also keeps the **Bookkeeper's ledger** of the chosen good: its base price, its local supply (the rarity multiplier), its price level, its trade's level, the customs, the market rate, and what it buys and sells for. "See the breakdown in Market Rates" in the Wares panel opens it on the same good. A captain with no skill in trade sees only the market's mood (Wanted, Steady or Glutted), the prices and the customs; the rest stays blank. From level 1 in trade, yours or a **bookkeeper's** signed on at the inn (see Officers and skills below), the figures fill in.

Trading teaches you the skill yourself, and a bookkeeper aboard teaches you a quarter of what he does.

**Sections.** Each port tab with more than one kind of row splits them into sections, chosen with the tabs under its title or with [ and ]: the market's **Wares**, **Provisions** and **Market Rates**, the shipwright's **Ships** and **The yard** (lumber, repairs, registry, the awning and cannonballs), the inn's **Crew** and **Officers**, the counting house's **Account**, **Industry** and **Shares**, and the guildhall's **Posted** jobs and **Yours**. The Lot chips show only where a lot applies, and the foot of the screen keeps one quiet line: the town's standing and the flag you fly (your purse and account are in the title bar).

**Painted scenes.** The market, the chandler, the shipwright's yard and the guildhall are paintings in every sea, one for each sea style at three standings: poor (ruined and poor towns), steady, and prosperous (thriving and rich), each busier than the last; so is the northern counting house. The northern inn is a living painting (`scene_life.py`): its fire flickers, the candle and the passage lantern stir, steam rises, snow falls past the window and a black and white cat leaves its place on the hearth to curl up on the beam over the fire. Other tabs are drawn. Paintings go in `assets/scenes`, made with `tools/paint_scene.py` (it needs Pillow, which the game itself does not):

    python tools/paint_scene.py painting.png assets/scenes/shipyard-north.png 140 192

and are named for their tab and sea style in `port_ui.PAINTED`, with the town's prosperity level as a third part of the key for a painting made for towns of that standing.

In the close view (Z), click a building or an industry to open its card: a painting of it close to (`assets/closeups`), the port and the realm it belongs to, and what it is for.

Trade in lots of 1, 5, 10, or All (in the counting house, 100, 500, or 1,000 coins, or 1, 5, or 10 shares). Pick a lot with the chips or keys 1 to 4, then press B or S for a row's two actions, or click them. Hold Shift for All. Holding B or S keeps going. Below the table is a quote for your lot, or what the chosen row means.


## The 4x test (`--test-4x`)

`python main.py --test-4x` plays the Red Sea on tiles a quarter the size (maps/red_sea_4x.txt, traced from Natural Earth's coastlines, islands and reefs by tools/trace_red_sea.py), so voyages take about four times as long. ʿAydhab, Yanbuʿ, al-Ṭūr and Zaylaʿ are ports on this chart only. It saves in a "4x test" folder inside the usual saves folder and paints into its own cache, so your own voyage is never read or written. Ship speeds, stores and deadlines are as in the normal game.

Every chart is painted in blocks of 64 x 64 tiles (chart_blocks.py), kept on disk and held in memory only around the view; noise, terrain borders and props are placed by their place in the world, not by a seed. Saves keep places in degrees of longitude and latitude (save format 2), so a voyage survives a change of grid. The game needs numpy (`pip install numpy`).

**Tracing the world.** `python tools/trace_sea.py <sea>` traces a sea from Natural Earth's coastlines onto its 4x chart. Seas are entries in data/traces.toml; `--list` shows them. `tools/check_traced.py`, `tools/bench_sea.py` and `tools/port_shots.py` check, benchmark and photograph a traced sea, and `archon workflow run trace-sea <sea>` runs the whole round with a review gate, then versions it, opens the PR and merges it into `next`. The tools need `pip install -r requirements-tools.txt` and `python tools/fetch_natural_earth.py` once.

**Archon KPIs for every project.** `tools/archon/install.sh` puts the `kpi-prs` workflow and its cards in `~/.archon/workflows`, so Archon's Metrics page (All projects too) shows PRs merged, merge rate, cost per merged PR and the share of lines that are tests. A PR counts when its body has an `Archon-Run: <run id>` line, which trace-sea writes. Run `archon workflow run kpi-prs 30d` in a project to record them. `archon workflow run feature "<what you want>"` builds one feature or fix the same way: plan, Codex check, your approval, build with tests, Codex review, fixes, your keep or drop, then PR and `next`. Its fixed steps (branch, test check, version number, PR, `next`), and trace-sea's, are bash, using `.archon/scripts/`. Option ids on a gate must be kebab-case (`build-codex`, not `build_codex`). When two runs claim the same version, `archon workflow run renumber <PR number>` fixes the later PR with no model: it merges main in, gives it the next number (a feature's middle number or a fix's last, read from the PR's own bump), renumbers its changelog entry, runs the tests, pushes, retitles the PR and puts it on `next`. Any other conflict or a failing test stops it before it pushes. feature and trace-sea do this themselves: `catchup` before their PR opens, and `sweep` at the end for any older open PR that has started clashing since. Each step uses the smallest model that does it well: Opus plans, reviews features and researches the 1350 coasts; Sonnet looks at the port shots and reviews trace edits; Haiku writes the briefs; Codex's big model builds features, Terra checks plans and makes trace edits, and Luna writes the trace's changelog entry. The PR bodies are written by `.archon/scripts/pr_body.py`, with no model at all. A step that resumes another's session must use the same model, or the session starts fresh.

**The Baltic is traced** (maps/baltic_4x.txt, 680 × 320 tiles): on the 4x test it sails on its traced chart, with Lübeck, Copenhagen, Visby, Danzig, Riga, Stockholm, Kalmar and Hamburg.

Hals is the only way into the Limfjord, whose western end is closed by the sandbar at Thyborøn. Off North Frisia you can sail around Strand, the fen island of Rungholt. On the approach to Danzig, round the tip of the Hel sand spit to enter Puck Bay.

**The North Sea is traced** at 4x (`maps/north_sea_4x.txt`, 480 × 280 tiles), with ports at Leith, Aberdeen, Kirkwall and Bergen.

**The Narrow Seas are traced** on the 4x chart (`maps/narrow_seas_4x.txt`, 584 × 320 tiles).

**The Bay of Biscay is traced** at 4x on a 416 × 320 tile chart (`maps/biscay_4x.txt`).

**Iberia and the Strait are traced** at 4x on a 584 × 320 tile chart (`maps/iberia_4x.txt`).

**Ireland is traced at 4x.** Its 360 × 280 chart includes Waterford, Cork, Limerick, Galway, New Ross and Clonmines.

**The Gulf of Finland is traced** at 4x (`maps/gulf_4x.txt`, 384 × 224 tiles), with Reval, Narva, Novgorod, Viborg, Borgå and the Koporye landing.

**The Western Mediterranean is traced** at 4x (`maps/western_med_4x.txt`, 456 × 360 tiles).

**Your 1x voyage at 4x.** `.venv/bin/python tools/import_1x_save.py` copies your 1x autosave into the first empty 4x slot (`--slot N` to choose, `--from FILE` for another save); F9 on the 4x test takes it up. The 1x save is left as it is, and a full slot is never written over.

**Save slots.** On the 4x test, F5 opens five save slots beside the autosave, and F9 or Continue lets you take any of them up. R or a right-click renames a slot. `--benchmark --headless` with `--test-4x` measures the 4x Red Sea.

**Earlier voyages.** Continue and F9 show the voyages you’ve set aside below the slots, newest first. Even if the shelf is all you have left, Continue lets you take one up. Scroll with the wheel or arrow keys, then click a voyage or press Enter. Press R or right-click to rename it.

**Map (M).** Press M or click Map on the bottom rail to open the whole chart with both hands free. You can look around without changing your course. Press **1** or **2** to pick up an instrument. Press its number again or click its place on the tray to put it down. M or Esc returns to the deck or port. In port, the helm takes up your planned route when you cast off.

**Captain’s cabin (I).** Press I or click Cabin on the bottom rail or the cabin picture in the sidebar. On open boats and the raft, the button reads Boat. Point at an object to see what it does. The chart opens the map, the book opens the ledger, the quill opens the log and the window returns you to the deck or port. Three objects preview future features. The bunk shows whether you have a first mate for time compression. Hire one as an officer at the inn. The chest previews swords and other personal items, and the hanging coat or cabinet previews personal attire. These previews leave the voyage unchanged. Where a provisions jug or food basket is visible, click it to change rations. Backspace takes you from the map to the cabin or boat.

**Chart instruments.** The chart table shows the whole sea on vellum with a wind rose and its 32 rhumb lines. Press 1 for the straightedge and click to lay marks: a leg near a rhumb line is laid along it and named (NE, NbE...), and each leg shows its miles and hours. A leg into the wind shows the boards the marteloio works out for it, in red. Press 2 for the dividers, click a point and they read the miles and hours to wherever you point. The ship's track is pricked each hour, and a dotted ring shows how far your reckoning may be out, widening the longer you are away from a port. With the straightedge, right-click takes up the last mark. With dividers, it clears the measurement. The mouse wheel zooms the chart in, up to four times, around the spot under the cursor, and holding the middle button drags it about; it opens on the whole sea each time. The vellum is seamless: the seas you've reached lie round the one you're in, at their true places, and zooming out or dragging carries on across them. A route can run on into the next sea, and the helm follows it over the seam. Waters you haven't reached stay blank, and no mark can be laid there. Click on a port, or near it, to make it the route's end: the mark goes on the water by its pier, a gold ring and pennant show the port you're bound for (on the chart at sea too), and she docks by herself when she arrives. The book on the desk opens the ledger (L). Only ports on your charts show here (see Port fog below). Sail a route laid here in no more than a quarter over the hours reckoned, and the crew takes heart and your navigator learns from it. The cabins, tables and instruments are Roger's paintings.

Once out of sight of port, click the sandglass or press **3**. The ship's boy keeps it until your next fix, pricking a cross between each pair of hourly dots. Your dead-reckoning ring widens half as fast while he keeps time. Turning the glass leaves the straightedge or dividers in your hand and preserves the dividers’ first point. Every vessel except the raft carries a glass. With the Narrow Seas rutter aboard, dashed rings mark the races and stippled patches mark six named shoals wherever those waters appear on your table.

## The captain's ledger

**Chart house preview.** Click a title or use Up and Down to see its cover and read *From the first leaf*. Each page holds up to three books. Use the arrows or Page Up and Page Down to browse longer lists. Click the cover or press [ or ] to preview another binding. Press Enter or click the action below the book to buy or use the selected edition.

**Bindings.** Visit the chandler’s Ledgers section to change the buckled ledger for saddle stitch, marine blue or oxblood. Press B or click the price. Once you own the Meteorologica or the pilot’s rutter, a chart house can rebind it in a deluxe edition with S. B restores its working binding. Each purchase is permanent for the voyage. Switching back is free and keeps your entries and study progress.

Press L to open the ledger, and L or Esc to close it. Time runs on while it is open, and the ship holds her course. Its first page, Assets, reckons what you own and owe:
- the purse;
- the cargo, ware by ware, and the stores aboard (with how many days they last at sea);
- what a shipyard would allow for your ship;
- the counting house's deposit and your shares in merchant ventures;
- less what you owe the counting house.

What the cargo is worth depends on what you can read. With skill in trade aboard, yours or a bookkeeper's, each ware is valued at what the last market you traded in would pay for it now, beside what it cost you. Without it, the ledger can only count cargo at cost, and says so.

The right-hand page draws your net worth day by day, written each dawn. Marks on the line show what moved it: a ship bought, an officer signed on or gone ashore, a sale that made or lost 300 coins or more on what the ware cost (one ware's sales in one port on one day count together), and a venture you hold shares in that miscarried. Hover over a mark, or step through the marks with Up and Down, to read it in the strip under the line. Below that is what a day at sea costs (the sailors' wages as a day's share of the week, each officer's, the loan's interest, less the deposit's) and how many days your purse keeps the ship without a sale. The rules are under `[ledger]` in `data/economy.toml`.

Tab, Left or Right, or a click on its tab, turns to the Investments page. Its left page has the counting house's books (deposit, loan and the value of your shares) and, for each sea you have reached, how many of its ships you hold shares in and what they're worth. The right page lists every ship you hold shares in, in any sea, with your shares, her sea, her latest news and her share price. A crowded Assets page sums the rest of your shares in one line; the Investments page always lists each one. After it comes the Crew page: your skills and your officers (see Officers and skills below). Then the Jobs page: the jobs in hand, and your name with each realm (see Jobs at the guildhall below).

The Log page keeps the ship's log across both pages, newest first, under a heading for each day: what befell your own ship, the last 400 entries, saved with the voyage. The sidebar shows its newest entry in full and the ones before it a line each.

The News page keeps everything else that reaches you, each line tagged: **News** of towns and trades (a plague, a fire, a boom or a slump), **Ventures** (the house's letters on the ships you hold shares in, or watching one come in), **Rumours** (what a sailor tells you over a round at the inn, or a master you hail at sea), and **Trade secrets** (a port's merchants bringing out their special good to you). The keys 1 to 5, or a click on its name, show one tag or all. News of the towns reaches you only when someone brings it: a sailor at the inn, the crew of a ship you hail, or your own eyes on the quay when you put in at the town itself, which the port screen shows under the keeper's words. On both pages Up and Down step back and forward an entry at a time, Page Up and Page Down a spread, and Home goes back to the latest.

Click a News entry or press **Enter** on the highlighted one to read it in full. **Left / Right** move between notes in the same filter. **Page Up / Page Down** turn the pages of a long note. **Esc** returns to the list. The date and time show when you heard the news. Merchant tips show the two prices as reported then and the difference per bale in green, before customs and voyage costs.

## Jobs at the guildhall

Every port with a market has a guildhall, the last tab in port (in the Red Sea it is the wakala, the merchants' agency house). Up close it stands on the quay: a timbered hall with a bell turret in the north, the wakala's great arched gate in the Levant, a whitewashed arcade in Iberia, each with a board of notices by the door. Its board posts jobs, drawn afresh every week, each with where it ends, the days it allows from the day you take it, and its fee:

| Job | Posted by | What you do |
|---|---|---|
| Freight | a merchant of the port | carry bales of a ware his port sells to another port. They take room in your hold but aren't yours to sell, and you land them when you put in there. The hold lists them under your wares, marked as freight. |
| Guild order | the town's guild (in a Muslim port, the Karimi merchants) | bring bales of a ware the town doesn't make, bought wherever you can. Once you hold them, that many are kept back from sale; you hand them over when you put in, or with Hand over. It pays the ware's price there and a margin on top. |
| Envoy | the realm's crown | carry an envoy to another port. Needs a ship; he eats like one of the crew. |
| Rescue | the harbour master | sail to a ship wrecked at sea, marked on the chart with a red ring, anchor by the wreck while the boats bring her people off (an hour, plus about 20 minutes a head; no boat goes over in a gale), and land them back at the port. Needs a ship; once aboard they eat like crew. |

- **The pay.** Fees grow with the distance along the sea route, the value of the goods, and how tight the days are (a tight job pays 40% more). No job pays less than 50 coins and 1.2 a tile. Each level of trade aboard adds 4%. A captain new to the guildhalls is paid a quarter more for his first job, less with each one kept, and nothing extra after eight: the first jobs pay a little over their worth, but a bigger ship and a good name soon bring better work, since the bales a merchant or guild asks you to carry follow the size of your hold.
- **Taking a job** pays a quarter of its fee at once; the rest comes when it's done. You hold at most five at a time. A raft can't carry envoys or rescue anyone, so the guildhall shows a raft's captain the work a raft can do first.
- **Late,** a job loses a quarter of its fee for each day past its due day. Four days late, or lost with the ship to mutiny, it is broken. So is a rescue whose days run out before you reach the wreck: no one is left on her. You can also give a job up in any port.
- **Broken,** you owe the advance back and a forfeit of half the fee; for freight, the goods' worth besides, and whatever bales are still aboard are yours, at that worth. What the purse can't pay, the counting house lends you.
- **Your name.** Each realm keeps a name for you, from shunned to honoured. A job kept for one of its ports raises it a point (half a point if late), and a broken one lowers it two; it eases back toward nothing each dawn. Each point shows you half a job more at its guildhalls and moves every fee 6%. A stranger is shown three jobs, and one more from level 2 in trade. A realm that shuns you posts you nothing.
- **In the ledger,** the Jobs page lists each job in hand, with who it's for, the days left, what it pays now and what breaking it would cost. Facing it are the realms you've worked for, with the jobs kept and broken and your name with each. Each job done or broken is a mark on the Assets page's line.

The rules are under `[contracts]` in `data/economy.toml`.

## Port fog

You begin knowing the ports of your home sea: all of them are on your charts from the first day. The ports of other seas come onto your charts only when you discover them, by sailing within about 15 miles (the chart's miles) of one, docking there, or taking a job bound there. Until then a port has no label on the chart, in the close view or at the chart table, and no route can be hooked onto it. Talk at the inn or a passing master may name a port you don't know yet: then you've heard of it, but you still don't know where it lies. Rumours that give a port's whereabouts, and charts bought at the chart house, will come later.

## Officers and skills

You and every officer have the same nine skills, each from level 0 to 5. A person's level is one more than the sum of their skills'. Skills grow by doing, and whoever aboard knows a skill best does that work, so an officer covers what you lack. You learn a quarter of what an officer does in your sight, and a cadet learns half of all the work aboard, in every skill. A skill that reaches a new level is told in the log.

| Skill | Learned by | Each level of the best hand aboard |
|---|---|---|
| Trade | buying and selling | from level 1, every market's books open; a big order walks the price a fifth less |
| Seamanship | hours under sail, twice as fast from a gale up, more close-hauled with the bowlines taut, and each smart tack | sail handled 6% quicker, 12% less tiring aloft; the water read 1.2 hours longer, with less strain; the bowlines (W) point her 2° higher and hold 0.8 hours longer; ready about (K) turns 0.2 faster |
| Navigation | hours under way, each port made for the first time, and hours plotting a beat | the weather read in the sky two hours ahead; plotting the beat (B), 2° nearer the layline and half a tile further lookout for the coast |
| Command | hours at sea with a crew, and calling all hands | the crew works 5% better; hard work tires 8% less; all hands (Q) work her 3% harder for 0.4 hours longer |
| Medicine | health restored | health returns and remedies heal 20% better; short rations wear 8% less |
| Carpentry | mending the hull, stepping a mast | 6% less harm from the shore; repairs at sea take 10% less lumber, at least one |
| Arms | drilling the crew at sea | boarding, when fights come; for now, discontented hands desert at a landfall 15% less often |
| Marksmanship | drilling the crew at sea | bows and crossbows, for the fights to come |
| Tactics | drilling the crew at sea | closing or running in a fight, for the fights to come |

**Leadership.** Once you have level 5 in one skill and 15 levels in all, you lead the ship: every station aboard works 1% better for each of your skill levels, 15% at fifteen levels and 45% with every skill at the top. Whoever does a skill's work, you or an officer, does it as if his level were that much higher: an officer at navigation 2 under a leader of fifteen levels reads the sky as if at 2.3. It lifts only those who know a skill, and what a skill must reach before it does anything at all (trade's market books, knowing enough to give an order) still wants the level itself. The log tells you when you become a leader and as it grows, and the Crew page's heading shows it (`leadership` under `[officers]` in `data/economy.toml`).

**Signing on officers.** Each inn has three officers seeking a berth, each in a different job, named in the tongue of the port's realm and changing every week. The inn lists them under the sailors, each with his level, his fee and his wage, and the line under the table gives his skills. Your own officers are listed above them, to pay off. An officer takes an officer's berth: small boats have none, the sunbuq one, the jalba, balinger and cog two, the markab and caravel three, and the hulk and nef four (`officers` in `data/ships.toml`). You keep one officer of each job, apart from cadets. An officer asks 20 coins to sign on and 30 more for each level of his skills, and 4 a day and 4 more a level, paid at dawn: as he learns, his wage rises. Unpaid, he stays aboard, but his wages count against the crew's morale (below).

| Job | Hired for | Brings some |
|---|---|---|
| First mate | command | seamanship, navigation, tactics |
| Sailing master | seamanship | navigation |
| Chief navigator | navigation | seamanship |
| Boatswain | seamanship | command, carpentry |
| Bookkeeper | trade | |
| Barber-surgeon | medicine | |
| Carpenter | carpentry | seamanship |
| Master at arms | arms | marksmanship, tactics, command |
| Cadet | nothing yet: a learner, for 10 coins and 2 a day | |

**The Crew page** of the ledger (L, then Tab) shows your level in each skill as five squares, the next filling as you learn, who aboard knows each best, and what it does. Facing it are your officers, each with his job, level, wage and skills, and the berths still free. The rules are under `[officers]` in `data/economy.toml`, and the names in `data/people.toml`.

## Ships and crew

| Vessel | Price | Hold | Stores | Crew | Rig |
| --- | --- | --- | --- | --- | --- |
| Castaway's raft | — | 16 | 18 | you alone | paddle and mat sail |
| Sunbuq | 3,000 | 32 | 30 | 3–8 | lateen |
| Jalba | 9,000 | 60 | 48 | 8–20 | two square mat sails |
| Markab | 20,000 | 120 | 80 | 18–40 | two square mat sails |
| Færing | 1,500 | 22 | 22 | 2–4 | one small square sail, and oars |
| Fishing caravel | 1,600 | 22 | 22 | 2–4 | one lateen |
| Balinger | 3,000 | 32 | 30 | 3–8 | one square sail, and sweeps |
| Cog | 9,000 | 64 | 48 | 8–20 | one square sail |
| Hulk | 20,000 | 130 | 80 | 18–40 | one great square sail |
| Caravel | 4,500 | 40 | 34 | 4–10 | two lateens |
| Nave | 15,000 | 100 | 70 | 14–34 | two great lateens |
| Ocean junk | 16,500 | 96 | 76 | 12–28 | three battened lugs |
| Carrack | 40,000 | 180 | 130 | 22–46 | square sails and a lateen mizzen |
| Galea sottile | 11,000 | 48 | 58 | 16–36 | one great lateen |

The Red Sea yards offer the sunbuq, jalba and markab. The færing and the fishing caravel are the small boats between the raft and a ship: a run or two of trade buys one, she sails nearly as fast as the ship she leads to but needs a reef sooner, and two hands work her. The færing is built in every yard of the Narrow Seas and the Baltic, the fishing caravel in every yard of Biscay and Iberia. The balinger, cog and hulk are built in the Narrow Seas, the Baltic and northern Biscay. The caravel and nave are built in Iberia, Porto and the Spanish Biscay ports; their lateens point high, which helps against the Strait's current.

Aden also sells the **Ocean junk**, an imported trader whose battened lugs point higher than square sails. **Carracks** carry the most cargo and turn slowly. Look for them in Lisbon, Seville and Genoa. Barcelona and Tunis sell the **Galea sottile**, a fast lateen galley that needs a large crew and loses speed in moderate seas.

On a **Galea sottile**, hold **O** to row even in a dead calm. Hold **Shift+O** to sprint with at least 16 sailors. A fresh crew can sprint for about six seconds at normal game speed before dropping to steady strokes at 75% fatigue. At exhaustion the crew stop until they recover to 90%. Release O to rest under sail. Short crews pull less strongly, and rough water reduces the benefit of rowing.

Only the raft has a throttle: you paddle with Up and brake with Down. A ship is worked by her sails. Up shakes out a reef and Down takes one in, through full sail, one reef, two reefs and close-reefed. The crew needs time to do it, more when the ship is short-handed, and the sidebar shows the reefing under way. No sail setting stops a ship: to stop, drop the anchor. A ship steers by the water flowing past her rudder, so with little way on she barely answers the helm; the raft turns on the spot. How hard the sails draw depends on the angle between your heading and the wind: square sails drive hardest with the wind behind and can only claw slowly to windward close-hauled, about 68 degrees off the wind, with heavy leeway; the lateen points highest; the raft simply paddles. The sidebar shows how much of her sail is drawing. A keel stops a ship sliding sideways, so a ship crabs far less than the raft. Below her minimum crew a ship is slow, and working more canvas than a close reef tires you; a full crew adds a little speed. With no crew at all you can handle her only close-reefed: whatever else is set, you take in yourself over several tiring hours, and then she creeps, slowly, but she answers the helm, beats slowly to windward, and you rest as you go, enough to bring her into port and sign on hands. Every four sailors eat and drink as much as you, and each is paid 35 coins a week, at dawn on Sunday (the voyage begins on a Monday, and the clock shows the weekday). Signing a sailor on costs a week's pay and 5 more for each day left until payday: 65 on a Monday, down to 40 on a Saturday, and 70 on Sunday once the pay is out. If you cannot pay, they lose heart (Morale, below), and what you couldn't pay is owed: while it is, no dawn brings their heart back. "Make amends" at the inn pays it all with 25% interest to lift that freeze, or with 50% to lift it and win back 6 points at once. You set their pay in the rations menu (P), from 2 to 8 coins a day (5 is the going rate): while paid, a better-paid crew loses heart slower and deserts less, a worse-paid one the reverse; paid 2 or 3 a day, deserters always rob you, and paid 7 or 8 never. Bigger ships turn slower, shrug off harder shore strikes, and take more lumber to repair at sea.

### Morale

The crew has a morale, from 0 to 100%, shown under the ship in the sidebar and at the foot of the ledger's Crew page. A new crew starts at 75%, and hands newly signed on bring that much heart with them.

- **What wears it down.** Wages the purse can't pay (the officers' at dawn, the sailors' on Sunday), by the share left unpaid: nothing paid at all costs 25 points. Short rations, once the crew has gone short for a whole day: a point an hour on half rations, less the nearer a full ration, and two an hour once the food or water has run out. A good commander aboard (command) slows the loss by 8% a level.
- **What brings it back.** A dawn when everyone was paid (and no wages are owed) and nobody went short the day before: 4 points. Generous rations at sea: 0.4 an hour for each full ration's worth above a full ration. A tot of drink at dawn: the best of the ale, wine and aqua vitae aboard is poured at its ration, for 3, 5 or 8 points; stop its ration on the menu (P) to keep it for the cold. Shore leave: a quarter of a point an hour in port. A night at the inn: from nothing in a ruined town to 16 points in a rich one, where the entertainment is best.
- **At half or below,** hands may desert at your next landfall: a 25% chance at half, rising to certain at nothing, less with a master at arms aboard (arms). The lower their heart, the more go. They join the port's inn.
- **At a quarter or below,** deserters help themselves on the way out: two bales of cargo and 18 coins each.
- **At nothing, they mutiny.** The crew takes the ship, with her cargo, stores and officers, and leaves you the raft with a few days' food and water. Your purse stays with you.

The plate warns as morale falls: "Crew discontent" at half, "Crew sullen" at a quarter, and "Mutiny brewing" in red at 10%. The numbers are under `[morale]` in `data/economy.toml`, with each drink's `cheer` under `[stores]`.

### Time in port

While you lie in port the clock stands still: looking about, switching tabs and reading cost nothing. Business moves the day on, and the world (wages, prices, other ships, the weather) runs on by those hours: a deal at the market a quarter hour, plus a quarter hour times the square root of the bales you load or land (one bale a quarter hour, a hundred two and a half hours); the chandler a quarter hour; the shipwright three hours; hands or an officer hired or let go half an hour; the counting house a quarter hour; the chancery's report an hour; a guildhall job half an hour.

At the inn, "A night's rest" takes rooms for you and hammocks for your hands, and you sleep till six the next morning. The town's prosperity decides what you get:

| Town | Lodging | Price | Weariness slept off | Morale |
|---|---|---|---|---|
| Ruined | straw in the loft, a cold hearth | ×0.5 | 60% | +0 |
| Poor | a shared room, thin ale | ×0.75 | 80% | +2 |
| Steady | a clean room, a fiddler | 4 coins + 1 a hand | all | +5 |
| Thriving | a good room, music and supper | ×1.6 | all | +10 |
| Rich | a fine chamber, a feast and minstrels | ×2.5 | all | +16 |

The numbers are under `[port_time]` in `data/economy.toml`.

### Steering with the mouse

Click anywhere on the sea and a brass mark appears there, with a dotted line out to it from your ship: the helm steers for it. When the mark lies up into the wind, she sails as near the wind as makes the most ground toward it, close-hauled on the tack she's on, and the helmsman tacks for it once it lies 6 degrees past the other tack's heading. A navigator plotting the beat (B, below) does better. Shift-click to lay more marks beyond it, up to twelve in all: the dotted line runs on through each, numbered, and she steers for each in turn as she reaches the one before. She lets the marks go when she reaches the last, when you put into port, when you steer yourself with Left or Right, or when you right-click. A plain click starts a new route. The raft paddles for it. The plate reads "For your mark" while she steers for one. The mouse wheel reefs and shakes out sail. In the close view (Z) the mark works the same.

### The officers' orders

Three officers' skills are orders you give with a key. Each needs someone aboard, an officer or you, with at least a level in its skill, and the best hand at it does it better. The rail shows the ones you can give on one key plate, "Orders", which shines while one is working, and badges on the ship's portrait show what's in hand. The sidebar's row of active skills answers a click just as its keys do: click a picture to give that order, drop anchor or start a repair. A click on the reef picture takes in a reef and a right-click shakes one out. Each skill is one of Roger's paintings on a square tile, dark oak while idle and navy while at work, named underneath, with the hours left (or Active) under those at work.

- **Plot the beat (B), navigation.** With a mark set up into the wind, the navigator works her up to it. He tacks nearer the layline than a helmsman does (10 degrees past it at level 0, none at level 5, where the helmsman holds on 6), and he tacks her off the coast before she runs onto it, watching 1.5 tiles ahead and half a tile more a level. If someone aboard knows seamanship, his tacks are smart ones (Ready about). Press B again to take the beat back; it ends when the mark does. With a level-2 navigator who knows some seamanship, a cog reaches a mark twenty tiles dead to windward in about 29 hours, against the helmsman's 55. Hours plotting teach navigation.
- **All hands (Q), command.** The watch below is called on deck: for 2 hours, 0.4 more a level, she's handled 15% better, 3% more a level, so sail is set quicker, she carries more before she's overpressed, and she drives harder. In a moderate breeze she runs about a fifth further; at full sail in a fresh breeze, where she'd be overpressed, much further. It costs 3 morale to call them and tires the crew while they're up. It needs a crew.
- **Ready about (K), seamanship.** She's put about onto the other tack, the same angle off the wind: the helm turns 1.6 times as fast, 0.2 more a level, she answers it even with little way on, and she carries most of her way round with her, so she makes about half as much ground again to windward in the hours after as a tack steered by hand. It tires the crew a little, and teaches seamanship. Steering yourself ends it.

**What they cost.** Every skill you call on with a key tires the crew: reading the water (C) 1.5, hauling the bowlines (W) 4 (8 alone) and 1 an hour close-hauled while they're taut, plotting the beat 1 and half a point an hour working up to the mark, all hands 4 to turn them out and 4 an hour while they're up, a smart tack 2. Each level of the best hand aboard at the skill takes 15% off, down to a quarter at level 5, so a skilled officer saves the crew a good deal. The notice says what it cost.

The numbers are under `[officers.orders]` in `data/economy.toml`.

### Hauling the bowlines

Press W to haul the bowlines taut. The crew hauls the weather edge of each sail toward the bow and braces the yards hard round, so close-hauled she draws as if she were 6 degrees further off the wind, and her keel holds 25% better against leeway. The bowlines hold for 4 hours, then slacken, and the log says so; press W again to haul them taut. Hauling them tires the crew (4 points, 8 alone), and working her that hard close-hauled tires them 1 more an hour, each less with a good seaman aboard (The officers' orders, above). Off the wind they change nothing. The best seaman aboard does it better: each level of seamanship points her 2 degrees higher still and keeps them taut 0.8 hours longer, so a level-5 sailing master points her 16 degrees higher for 8 hours, and she makes about twice the ground to windward. You alone, with no crew, haul them half as well. While they're taut, a badge in the corner of the ship's portrait in the sidebar shows a sail with its bowline hauled to the bow and the hours they still hold, and the W key on the rail shines. Hours close-hauled with them taut teach seamanship. The numbers are `bowline_*` under `[sail]` in `data/weather.toml`, and seamanship's under `[officers.effects]` in `data/economy.toml`.

### Weather and sail handling

**The seasons.** The voyage begins on Monday 1 April, and the title bar shows the weekday and the date. Each sea's weather turns with the year, easing from one season's height to the next. Winter (at its height in mid-January) is colder and far stormier: in the Narrow Seas and the Baltic about twice as many gales and storms as in spring, in Biscay three times as many storms, and the Baltic some 17 °C colder than in spring and autumn, so the cold bites the crew (stock ale, wine or aqua vitae at the chandler) and their food goes faster. Summer (mid-July) is the sailing season: a few degrees warmer, lighter winds and half the gales. The Red Sea's winter is mild and its summer a furnace. In freezing air (1 °C or colder) a cold sea's weather falls as snow: light snow under an overcast sky, snow squalls in a gale, a blizzard in a storm, drifting across the chart with the wind. The dawn a new season comes, the log and the News say so.

**Each year's winter.** Every 1 October the Atlantic draws its temper for the winter ahead (the North Atlantic Oscillation). A mild year gives the north a wet, wild winter of westerly gales and the south a dry, calm one; a hard year gives the north a bitter, still winter with spells of east wind and snow, and drives the storms south into Biscay and Iberia. Prices follow: a hard northern winter makes grain, furs, timber, drink, wax and herring dear, a mild one cheap. You never see it as a number: the winter's notice names it, word comes from the other seas, and an old sailor at the inn reads the autumn's signs, right about three times in four. To read them truly, find the one copy of Aristotle's *Meteorologica* for sale that year (at one of the eight chart houses; the inn's talk may say which), and have a level 5 navigator study it for 14 days. Once it is aboard, anyone can read it in the ledger (L), on the Books page: eight pages on the winds, the seasons, snow and the winters, each with a navigator's plain note on how the weather works. The numbers are under `[nao]`, and the book's pages in `data/meteorologica.toml`.

**The chart house.** Eight ports (London, Brugge, Lübeck, Bordeaux, Lisbon, Seville, Jeddah and Aden) keep a chart house, where books and charts are sold: the casa de cartas in Iberia, the warrāq by the Red Sea. Its shelves hold the Meteorologica in the year it is there, and in the north and Iberia the pilot's rutter (250 coins, below); charts and word of distant lands will follow. A port keeps one with `chart_house = true` in `data/ports.toml`.

**Long-term fatigue.** Driving the crew at 100% fatigue wears them down for longer: a purple band builds from the base of the fatigue bar, and rest won't lift their fatigue below it. It eases only slowly, hardly at sea, a little at anchor, faster in port and most with a night at the inn. The numbers are under `[worn]` in `data/weather.toml`.

**The sea state.** The wind raises waves over the open water upwind of her: under a weather shore the sea stays slight, far out it runs moderate, rough or very rough, and past the ocean edges of the North Sea, Biscay, Iberia, Ireland and the Narrow Seas the ocean's swell comes in on top. Each ship rides a sea of her own (`seas` in `data/ships.toml`, from the raft's calm to the hulk's and nave's very rough). In a bigger sea she is slower and her crew tire faster, and two states above her own the waves wear her hull, though never past a leak's edge by themselves. Small boats are a little quicker in calm or slight water, close under the land. The sidebar names the sea under the wind, in red when it's too big for her. The numbers are under `[sea_state]` in `data/weather.toml`.

**Reading the waves on the retraced 4× charts.** Pale water and fine contours trace the coast and reefs, fading into darker open water. Each region has its own colours, and port approaches can have a local tint. These contours suggest depth. Use the chart’s reef and bank markings to avoid hazards. See [Building water for a retraced sea](docs/water.md) to tune a region or port.

Watch for whitecaps beyond the shelter of a point or an island. The waves travel downwind and grow with the steady wind, the stretch of open water upwind and any swell coming in from the ocean. Press Z to see the shorter ripples and the spray on the crests. In a storm more of the sea breaks white than in a gale, even when the sidebar says “Very rough” in both. The ships rise and pitch with the waves. You still choose when to reef.

**Fog.** In light airs a bank of fog may lie over the sea: most often in spring and early summer in the Channel and the Baltic, rarer in Biscay and off Iberia, never in the Red Sea. A bank lies over one of the weather's zones, so it stands still where it lies and you can sail out of it; it is thickest at dawn, burns off in the afternoon, and lifts as the wind rises. The sky is named Mist, or Fog when it is thick. The chart closes in round your ship: clear water as far as you can see (a mile or two in thick fog), a pale wall beyond, and other ships hidden until they come within it. In thick fog your navigator cannot read the wind ahead. The numbers are under `[fog]` in `data/weather.toml`.

**Reading the water (C) pays.** While you read it, the water tells you three things. *The tide:* in the tidal seas (the Narrow Seas, the North Sea, the Irish Sea, Biscay and the Atlantic coast of Iberia) the flood and ebb set along the coasts in open water. The notice says which way the stream sets, whether it is fair or foul for her, and when it turns. A fair stream is ridden for extra speed, and a foul one is kept out of, so it never costs you (`[tides]` in `data/weather.toml`). *The shoals:* the sandbanks and reefs within sight (the Goodwins, the Haisborough Sand, Falsterbo Reef, the Kish Bank, the Skerki Bank and more, in `data/shoals.toml`, plus the rutter's and every reef or flats tile) are stippled on the chart, and the helmsman keeps her off them. Sailing blind over one, she may take the ground, likelier at low water. That does her hull no harm: she lies there until the rising tide lifts her off (in a sea without tides, a few hours), or press Space to kedge her off in half an hour of hard work. A port's pilots bring her in clear of any shoal. A raft draws too little to ground. *Signs of land:* muddy river water, gulls or weed tell of a harbour not yet on your charts, up to two and a half times sight away. The water says roughly where, not its name, and a query marks the chart there until you sight the port.

**Tidal races.** Where the tide is squeezed past a cape it runs in a race: the Alderney Race, the Portland Race and the Raz de Sein. The tide turns every six hours and a quarter, and runs hardest at springs, every fifteen days or so; a race runs only around the strongest stream near springs, an hour or two either side of mid-flood and mid-ebb. Caught in one, a ship is swept along the stream's way, spun round, and in a fresh wind her hull is strained by the overfalls. Read the water (C) and you see a race churning ahead, or brewing as the stream builds. The pilot's rutter, sold at the chart houses of the north and Iberia, marks every race on your chart with a dotted ring, and reads in the ledger's Books page: the tides, the races, and fog. The numbers are under `[races]` in `data/weather.toml`, the rutter's pages in `data/rutter.toml`.

**Goods.** Seventy wares and two provisions are traded, in six trades: provisions, foodstuffs, textiles, raw materials, luxuries and arms (dear in wartime), each painted (`assets/goods`; any other icon with a painting of its own name there uses it too, so the coins, ledger, skies and ship's marks are painted as well), and a market lists up to ten wares besides its provisions. Rarity runs plentiful, common, scarce, rare, exotic, then **precious** (the rarest luxuries, far from any source) and **unique** (a good made in one port of the world, only while its circumstances hold: its `season`, the town's `level`, an industry, bales sold). 0.40 added stockfish, honey, cheese and butter, rice, linen, cotton, copper, tin, lead, alum, woad, tar and pitch, hemp and rope, cork, sugar, saffron, amber, indigo, pearls and myrrh. 0.41 added each new sea's goods: sea coal, hopped beer, train oil, whetstones, salted salmon, frieze, hides, slate, flax, potash, walrus ivory, caviar, red coral, paper, soap and Saharan gold dust, and four more uniques (gyrfalcons, wolfhounds, sables and Carrara statuary).

**The warehouse.** The counting house's fourth section keeps your wares in its port: store them from the hold and take them back later, with what they cost you kept beside them. Up to 200 bales a port, at 0.2 coins a bale a day, paid when you next take anything out (`[warehouse]` in `data/economy.toml`). Its painting shows the house's store filling up: low-stock under a third full, well-stocked under two thirds, fully-stocked beyond, in each sea's own style (Roger's paintings, `assets/scenes/warehouse-<look>-<stock>.png`).

**The back room.** The inn's second section (or a click on the northern inn's arch, and back through the back room's arch) is a quiet room with a table near you. Merchants and sailors come and go there from 8 in the morning to 2 at night, each staying an hour or more; now and then the table stands empty; and every evening one of two old seadogs comes in for an hour or two. A round is bought for whoever sits there: a merchant's word on prices elsewhere, a sailor's word on the sea round here, or an old seadog's tale (true, and useful; each once a voyage; it takes him two or three hours, and then he leaves for the day). Wait sits an hour. The officers seeking a berth sit at the back table, and you sign them on here. The schedule is `[table]` in `data/lore.toml`, with the lines and tales; the paintings are `assets/scenes/backroom-north-<who>.png`.

Select the near table and press **B** or click the price to stand a round. **Enter**, **Space** or **1** moves the conversation along and **2** goes back. One round covers every item the guest shares. **L** opens the current entry and you can browse the rest of the round with **Left / Right**. **Esc** returns to the conversation. A long tale has pauses for the teller but stays together in the ledger. Leave the table early with **Esc** and the whole round is still filed under News.

The seasons' numbers are under `[calendar]` and `[seasons]` in `data/weather.toml`; a sea without its own `[seasons]` keeps its weather all year.

The wind comes in spells, each a few hours to a day or more of game time. Each sea has its own climate: the Red Sea's steady northerly, the Narrow Seas' and the Baltic's fickle westerlies, Biscay's Atlantic north-westerlies and gales, and the Portuguese northerly down Iberia's coast. Within a spell the wind veers or backs and freshens or eases gradually toward the spell's wind, and gusts around it. The wind is not one wind for the whole sea: the world is cut into zones about three degrees of longitude by two of latitude (some 200 km across), and each keeps its own spells, drawn from the climate of the sea it lies in and leaning a little toward its neighbours' winds. A headwind in the Channel can be a fair wind off Brittany, so a captain held up by one can work along the coast to where it blows otherwise, or wait for it to change. Between zones the wind is blended, so it shifts gradually as you sail from one into the next. A navigator aboard (yours from level 1 in navigation, or a chief navigator's) reads the wind ahead on your heading, and the compass shows it as a pale dotted arrow beside the wind's own, with "ahead" in the wind's line. Level 1 reads one zone on, and further with every level, up to three. A spell of ordinary weather lasts 4 to 12 hours. Plotting the beat (B), a navigator tacks her off the coast when she has way enough to come through the wind, and otherwise bears away onto a reach to gather way and sea room before working up again. A fair wind drives a ship up to 30% harder running dead before it, and she carries the way it gives her: she slows gently when the wind drives her less, and swings most of her way round with her when she turns with her sails full, so a run buys ground into a side or head wind. The helm names the wind from calm to storm and says when it is rising or easing. On the painted compass a window on the dial sits at the bearing the wind blows from, filled by its strength: pale white near calm, light blue in a light to moderate breeze, deep blue in a fresh or strong breeze, light purple in a gale and dark purple in a storm. While the wind is on its way into another of those bands, the window's border blinks slowly in that band's colour. When a spell brings a markedly different wind, the log says so early enough to act: a fresh or strong breeze making up, a gale, or a storm.

**Reading the sky.** Each spell is settled ten hours before it comes. The best navigator aboard reads it two hours ahead for each level of navigation, so a chief navigator, or you once you've learned it, hears of the coming weather hours early: the log tells you that a gale will make up, or the wind will freshen or ease, and the plate under the compass warns in yellow of a coming gale or storm until she's ready for it ("Gale foreseen from the NW · Close-reef in good time"; in port, "Bide in port"). With no navigation aboard, the weather comes unheralded. The best seaman aboard reads the water longer and with less strain (see Officers and skills below).

**The sky and the air.** The sky follows the wind: fair (clear, under the moon, at night), some cloud as it freshens, overcast in a strong breeze, squalls of rain in a northern gale and blowing dust in a Red Sea one, and a storm. The title bar shows it beside the sea's name with the temperature in °C. Each sea has its own warmth in the sailing season (the Red Sea about 31°C, the Narrow Seas 16°C), warmest at three in the afternoon and coolest in the small hours; a strong wind cools the air, and rain cools it more. Between 10 and 25°C the air changes nothing. Past either end it weighs on the crew, and each degree more than the last: in heat they drink more and the water goes faster, in cold they eat more and the food goes faster, and either way they tire faster at sea and rest more slowly. A cool 8°C off Southampton barely shows (stores 5% faster, a tenth of a point of fatigue an hour); freezing makes them go 40% faster; -10°C more than twice as fast; and -30°C, five times as fast, with the crew tiring faster than easy sailing lets them rest. Heat runs the same way: a 35°C Red Sea afternoon takes water 40% faster. In port they shelter. The title bar shows the figure in orange in heat and blue in cold, and the provisions' ration times show what it costs. A Red Sea afternoon runs to about 35°C; the northern seas stay mostly comfortable. On the chart, the light dims in a gale's squalls and darker in a storm, rain streaks across it slanting with the wind, dust blows across a warm sea under a sandy haze, and lightning flashes in a storm. The numbers are under `[sky]` and `[warmth]`, and each sea's `temperature` and `swing`, in `data/weather.toml`.

What sail to carry depends on the wind. Each ship carries so much wind at full sail before she is overpressed; the sidebar shows the press on her rig beside how hard her sails draw. Over 100% she heels and sags to leeward and goes slower than she would reefed, and fighting her tires the crew. The press is greatest close-hauled or on a beam reach, and about half that running before the wind. A short-handed or weary crew carries less sail. With a full crew, a cog carries full sail close-hauled up to a moderate breeze. She wants one reef in a fresh breeze, two in a strong breeze, and close-reefed in a gale.

Well overpressed (past a press of 140%), the rig strains: the log warns that the yard is bending, and if you don't shorten sail something gives. A cog at full sail in a fresh breeze holds for most of a day, in a strong breeze about five hours. Strain eases again whenever she drops back below that press, so a gust past it now and then does no lasting harm. Below a gale, however hard she's pressed, a sail splits and the crew bends on a spare, close-reefed. In a gale or worse, the mast goes by the board. That damages the hull and leaves a scrap of sail on the stump. Press R with lumber to step a new mast (twice the ship's repair lumber, after the hull is repaired), or any shipwright fits one as part of the yard repair.

Close to a port the land, the moles and the harbour's boats take the worst off the wind. At the pier the wind presses her rig 30% less and shoves her bodily 70% less, fading to nothing six tiles out, while her sails drive her as hard as ever. So a ship can work her way out against an onshore wind that would pin her in open water. The numbers are under `[harbour]` in `data/weather.toml`.

Your ship shows all of this, on the chart and in a larger picture of her at the head of the sidebar's ship section. Her sails shorten as the crew takes in each reef, and are furled on the yards at anchor and in port. She heels to leeward as the wind presses her, further the harder it does. Overpressed and straining, her sail bellies hard and she shudders; pointed too close to the wind, her sails shiver. When a sail splits, the torn cloth whirls away downwind. When the mast goes, the rig hangs a moment, topples to leeward and strikes the water with a splash, leaving wreckage astern and a stump with a scrap of sail. Pressed hard and moving well, she throws spray over her bow. A shore strike jolts her and throws splinters, and the anchor goes down with a splash.

Storms are rare. No ship can sail against one: the wind and seas knock her bodily to leeward whatever sail she sets. Run before it close-reefed, or anchor and ride it out. The anchor holds in any weather, though the crew gets no rest while it blows a gale. Carry full sail in a storm and the mast will go within seconds. The raft is blown back however hard you paddle.

Beating to windward is hard work and tires the crew. A day of it in a moderate breeze tires a full crew by about a quarter. So does going aloft to reef or shake out, more the harder it blows. A weary crew reefs slower, drives the ship less hard and carries less sail. Running free, at anchor and in port the crew rests.

Supplies have their own storage, and the cargo hold carries trade wares; both grow with a bigger ship (18 stores and 16 bales on the raft). The sidebar shows how full the hold is and what kinds are aboard; press H, or click it, to open the hold: every ware aboard, what it cost you on average, and, when you are docked at a market, what it sells for here and the gain on each. Sell from it with the Sell buttons, or choose a ware with Up and Down and press S for one or Shift+S for all.

Paddling into strong headwinds, working a ship to windward or under too much sail, handling sail in a blow, and repeatedly using Read the Water build fatigue, which weakens paddling and slows a ship's crew. At 40% hull or below, bailing a leak adds fatigue at sea, even at anchor. Use lumber to repair the hull. Coasting, anchoring with a sound hull, and resting in port reduce fatigue. Health recovers in port when you have both food and water.

## Tuning the game: `data/`

The numbers a designer tunes live in six commented TOML files, read when the game starts. Edit one, restart, and run the tests: `tests/test_data.py` checks that every name the files share points at something real, such as a port that exists, a ship with art, or an industry `town.py` knows.

- `data/goods.toml` lists every good: its base price, whether it is a provision or a ware, its category (foodstuffs, textiles, raw materials or luxuries), how a merchant names it, its icon, the town industries that make it, how long a provision lasts, its rarity (what a port that doesn't list it pays) and what ports of each faith make of it. Under each good, `markets` lists where it can be found: each port's ordinary stock and the demand its buyers absorb. A port that is not listed does not trade the good. A market lists at most seven wares. One of them may be its special good, with the conditions that bring it out: units you have sold there, the town's prosperity, or an industry standing in the town.
- `data/ports.toml` lists every port, sea by sea: its chart marker, faith, nation, population, idle sailors (which also set its starting prosperity), the ships its yards build, what it offers, its landmarks, and how its town is drawn.
- `data/nations.toml` lists the realms that hold the ports: each one's name, its customs rate, the coins in its treasury when a voyage begins, its usual loan and deposit rates, and its flag, drawn as ten-by-six rows of colour letters.
- `data/ships.toml` gives each rig's drive by the angle off the wind, and every ship's price, hold, stores, crew, rig, drive, the wind she carries at full sail, turning, strength and repair needs.
- `data/weather.toml` holds the weather: the names of the wind's strengths, how long spells last and how fast the wind follows them, each sea's climate (prevailing wind, how fickle, how strong, how gusty, how often gales and storms come, how warm), the sky, and what the wind asks of a ship under sail: press and overpressing, strain, split sails and broken masts, the storm's shove, and the fatigue of beating, reefing and fighting too much sail.
- `data/economy.toml` holds the world economy: the starting purse, the price formula and its limits, the merchants' markup and cut, how fast markets recover, how ports value rare wares, the shipyard's lumber, trade-in and repair costs, wages and the inn, the counting house's rates and credit, the merchant ventures' shares, freight and hazards, how prosperity grows industry, what nations charge foreigners and for registering a ship, the head tax, and how a heavy tax burden slows markets, the officers and the skills they and you learn, and the guildhall's jobs and your name with each realm (`[contracts]`). Each number is explained where it is set.

- `data/people.toml` holds the names the inns' officers bear, by tongue, and the tongue each realm speaks.

Skill in trade opens the markets' books: from the level `[skills]` sets, the market shows a good's rate (its value at today's stock, before the merchant's markup) beside its mood, and each level lets a big order walk the price less, so a skilled merchant negotiates a large lot nearer the first unit's price. The officers, their jobs and the nine skills are under `[officers]`.

`gamedata.py` reads the files. A typo in one stops the game with the file and line.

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

The chart and interface are designed at 2560 × 1440. The game always draws at that size, and the graphics card scales it to the window, with vsync. Resize the window to fit your desktop or press F11 for full screen.

### The Windows version

GitHub builds the Windows version for every pull request and every change to `main` (`.github/workflows/windows.yml`). It runs the tests on Windows, packages the game, and sails the finished program on a scripted voyage, first without a window and then in one. To try it on a Windows machine:

1. Open the run under **Actions > Windows** on GitHub, signed in, and download **Against-the-Current-windows** under Artifacts. It is kept for 30 days.
2. Unpack the zip and open `Against the Current.exe`. The program isn't signed, so Windows may warn you the first time: choose **More info**, then **Run anyway**.

Saves are in `%APPDATA%\Against the Current`, and painted charts in `%LOCALAPPDATA%\against-the-current`. If the game stops with an error, `crash.txt` beside the saves says why. For the 4x charts, run `"Against the Current.exe" --test-4x`.

To package the game for the system you are on, into `dist/Against the Current`:

```sh
.venv/bin/python -m pip install -r requirements-package.txt
.venv/bin/python tools/package_game.py --check
```

### Benchmark

To measure how smoothly the game runs on a machine, install it as above and run:

```sh
.venv/bin/python main.py --benchmark
```

The game sails a scripted voyage for about half a minute, then prints a report:

- the machine: system, CPU, Python, pygame and SDL versions, display and refresh rate;
- frame times: median, p90, p99 and worst;
- visible hitches;
- where the time went, by part of the game.

It saves the report as `benchmark-<version>-<time>.txt` beside the game, and every frame's times to a `.csv` of the same name. Nothing personal is recorded, so the two files can be sent back to compare machines.

The benchmark has four options:

- `--headless` runs without a window, which is best for comparing code changes on one machine;
- `--window 1920x1080` fixes the window size;
- `--frames 3000` makes the run longer;
- `--report FOLDER` writes the report there instead of beside the game.

`tools/benchmark_charts.py docs/benchmarks/<version>` draws before-and-after graphs from a folder of `before-*.csv` and `after-*.csv` files. Each version's results are in [CHANGELOG.md](CHANGELOG.md).

To compare two runs, such as your machine and a friend's, keep each `.txt` report beside its `.csv` (the report gives the screen's refresh rate) and run:

```sh
.venv/bin/python tools/benchmark_charts.py --compare mine.csv friends.csv --names Me Friend --out docs/benchmarks/machines
```

This writes `compare-tail.svg` (the slow frames, median to worst) and `compare-timeline.svg` (every frame through the run). [docs/benchmarks/machines](docs/benchmarks/machines) holds the first comparison.

If a run shows slow frames at a steady beat, for instance once a second whatever the game is doing, look outside the game first: something on the machine is interrupting it. A common cause is a system monitor polling hardware sensors that the BIOS answers, which freezes every core while it does. Dell and Alienware machines read their fans and temperatures that way, through the `dell_smm` driver. On one tester's machine, netdata's sensor plugin did this once a second; [CHANGELOG.md](CHANGELOG.md) (0.14) has the details and the fix.

| Key | Action |
| --- | --- |
| Up | Raft: paddle forward. Ship: shake out a reef |
| Down | Raft: brake. Ship: take in a reef. Only the anchor stops a ship |
| R | Repair the hull with lumber; on a sound hull, step a new mast if she is dismasted |
| Left / Right | Steer |
| Left click on the sea | Steer for that point: the helm takes her there, as near the wind as she sails (a ship's card opens if you click a ship) |
| Shift + left click | Lay the route's next mark beyond the last: she sails them in turn |
| Right click | Let go of the marks and take the helm |
| Mouse wheel | Ship: shake out a reef (up) or take one in (down). On the open chart: zoom in or out |
| Middle-drag | On the open chart, zoomed in: pan it |
| Space or A | Drop or raise anchor |
| C | Read the water around you |
| W | Haul the bowlines: for a few hours she points higher and makes less leeway |
| B | Your navigator plots the beat for your mark: tacks at the laylines and off the coast (press again to stop) |
| Q | All hands on deck: for a few hours she's worked harder, at a cost in fatigue and morale |
| K | Ready about: put her about smartly onto the other tack |
| E | Dock when close to a pier, or cast off (she is turned about at the quay, bow to the sea). The footer offers E to dock only when there is a clear approach within pier range. |
| T | Open or close the port while docked |
| Z | The close view: the water round the ship four times nearer, with towns drawn in full |
| N | In close view, hide or show building labels. Port and industry names stay visible. |
| M | The whole chart, with every port and ship |
| Click a ship | A merchant ship's card: her owner, course, cargo, shares and news. Tab / Left / Right step through the sea's ships |
| L | The captain's ledger: what you own and owe, and your worth day by day. Up / Down steps through its marks; Tab turns to the Investments, Crew, Log and News pages |
| P | The rations: Up / Down choose, Left / Right give less or more |
| Left / Right or Tab in port | Market, chandler, shipwright, inn, counting house, chancery, chart house, guildhall |
| [ / ] in port | The open tab's sections (its pills): Wares and Provisions, Ships and The yard, Crew and Officers, Account, Industry and Shares, Posted and Yours |
| Up / Down in port | Choose a row |
| 1–4 in port | Lot size |
| B / S in port | A row's first or second action (buy / sell, hire / pay off, deposit / draw, borrow / repay), or click it. Hold to repeat |
| Shift + B / S or click | As much as you can |
| V | Sound: full, half, or off (remembered between sessions) |
| F5 | Save the voyage (it also saves each time you dock, and when you quit) |
| F9 | Go back to the saved voyage, after a wreck or any time |
| F11 | Toggle full screen |
| Enter | Restart after the ship breaks or you collapse |
| Esc | Close the port or quit |

In the opening menu, Left and Right choose a sea, Enter sets out, and Esc quits. When there's a saved voyage, Continue is offered first.

### Saving

One voyage is played at a time. It's saved each time you dock, when you press F5, and when you quit. A wreck is never saved, so after one, F9 takes you back to your last save; Enter sets out afresh instead. Continue in the opening menu takes the voyage up again, exactly where you left it: the ship, crew, hold, books, weather, every port's market and inn, and the merchant ships of every sea you've reached.

Setting out on a new voyage never erases the saved one. In the opening menu, choosing a sea while a voyage is saved asks first: Enter again sets out, Esc goes back. The saved voyage is then moved into an `Earlier voyages` folder, named for when it was set aside, and setting out afresh after a wreck does the same. On the 4x test, choose an earlier voyage from Continue or F9. Your current autosave is set aside, the selected archive stays on the shelf, and the resumed voyage becomes the autosave when you dock or quit. In normal play, you can still restore an earlier voyage manually by copying its file back as `voyage.json`.

Saves are JSON files in your own data folder, with the save before the last kept beside it:

| System | Folder |
| --- | --- |
| Linux | `~/.local/share/Against the Current/` (or `$XDG_DATA_HOME`) |
| macOS | `~/Library/Application Support/Against the Current/` |
| Windows | `%APPDATA%\Against the Current\` |

**Safeguards.** Before any save file is written over, a copy goes into a `Backups` folder beside it, stamped with the time: the newest 12 are kept, then one a day for 30 days. Each voyage carries an id, and the autosave never replaces a different voyage (or an older save that is a day or more further along): that one is moved into `Earlier voyages` first, whatever asked to save. A save that can't be read is set aside the same way rather than written over. When you take up a save written by another version of the game, a copy named `voyage before <version>.json` is kept in `Backups`, so an update can always be undone. To go back to any of them, copy it into the saves folder as `voyage.json`.

Set `AGAINST_THE_CURRENT_SAVES` to use another folder. The tests use a folder of their own, and the benchmark never touches your save.

### Sound

The sea is always there, and the rest comes and goes with the voyage:

- **Coast and port:** the shore laps louder as you close the coast. A port's market murmurs as you come in, and fills the air once you're docked at its stall. The inn has its own crowd, and you hear footsteps on the pier while you're in port. Gulls call near land and piers. Docked, the sea and shore step back to a faint wash under the town, and fade almost away indoors.
- **Weather:** a breeze rises as the wind freshens. In the Red Sea it's a dry desert air instead. Storm wind blends in from a fresh breeze up, and gusts sound on sharp rises. A gale in the northern seas brings rain, and a storm brings a downpour and distant thunder. In port, the town breaks the wind.
- **The ship and crew:** the paddle strokes while you paddle. A wooden ship creaks, more often as it blows. Canvas flaps when you reef or shake out, and the sails flog when she's head to wind. The rig groans while it strains, a sail splitting tears, and the mast going takes all of those at once. A shore strike jars the timbers. The mooring line goes when you make fast or cast off, and the cable when you drop or raise the anchor.
- **Trade:** coins ring on each purchase or sale, and crates thump down as cargo comes aboard or goes ashore.

`audio.py` holds both halves. A `Soundscape` decides from the voyage what should be heard, with no audio device involved, so `tests/test_audio.py` can check it. A `Soundboard` plays that through pygame's mixer, easing each bed toward its level. It loads the whole library in about a third of a second, costs about 0.04 ms a frame, and stays silent without a sound card. The recordings, their sources and their CC0 licences are listed in `assets/audio`.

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

A town supports one industry, and another for every ten points of prosperity. Industries funded at the counting house stand beside them.

The wind shifts with the weather (see above), and local currents move the raft through stretches of the Red Sea. Press C to watch the water for six hours (longer with a good seaman aboard), either underway or at anchor. Local foam shows how the water is moving, and the helm reports the flow at your position. On the helm dial, the gilt needle shows your heading, the blue arrow shows which way the wind blows, and a teal arrow shows the current while you read the water. Under the dial, a plate says how she sails: her point of sail and canvas, at anchor, or alongside the quay. At anchor it carries an anchor, and in port a mooring post with her line made fast. When something is coming or wearing on her it turns yellow: a gale or storm read in the sky, stores for under a day, a purse that can't pay dawn's or Sunday's wages, a damaged hull, a rig working hard (ready to reef), or a tiring crew. When something is wrong it turns red and says what to do: a gale or storm making up or blowing while she's unready for it (close-reef or anchor for a gale; anchor, or run before a storm close-reefed), luffing (bear away), straining or overpressed (take in a reef), leaking or dismasted (repair with R, or make port for lumber), out of food or water, no crew (creep to port close-reefed), short-handed, or a weary crew. Every vessel flies a red pennant that streams downwind and flutters, rides the swell, and leaves a wake when under way. The speed readout is speed over ground in knots on the compressed game scale. Glancing off the shore at low speed is safe, but a fast strike damages the hull. The chart's frame carries a degree scale for whatever part of the sea is in view.

## Art and the chart

The look takes its cue from 16-bit seafaring games: a dense pixel-art chart, ships that read at a glance, and a navigator's desk of wood, brass, and parchment around it. Everything is drawn by code, apart from the painted port scenes in `assets/scenes`. The chart and its props are painted at one third of screen resolution and enlarged 3×, so every pixel is a 3 × 3 block.

- `ship_fittings.py` builds the galleries, cargo, awnings, railings and rigging shared by the voyage and the ship viewer.
- `ships.py` is the ship kit: materials, hull, rig and fitting builders, and the renderer. Hulls take bands of planking and seam styles (sewn stitching, clinker laps), pointed or transom ends, and posts, castles, rudders or steering oars. Rigs cover square sails, lateens and Chinese battened lugs. On the chart each model is drawn at two art pixels a unit, one art pixel to each screen pixel, so ships stay small on the map but carry dense detail. Hulls are laid strake by strake, each plank in its own shade, with staggered butt joints: clinker laps catch the light above a dark lap line and are riveted, carvel seams are caulked, sewn seams are stitched, and decks are laid in boards. Linen sails are sewn from cloths, with a bonnet laced to the foot at full sail; matting and junk sails keep their strips. Shading is dithered between tones, with hemmed sails, a glint along the rail and a curl of spray at the bow, and the outline takes a darker shade of the colour it borders instead of one black line. `ShipArt.portrait()` draws a ship larger and finer, up to five art pixels a unit, as fine as she fits the room: the sidebar's picture of your ship and the yard's of a ship for sale. A new portrait shares the frame's one new ship image with the chart, so the last one stands in for a frame when the chart has just drawn one. The camera sits low and each ship is drawn at her true heading, so one sailing north shows her stern and one sailing south her bow, and each rig turns as one piece toward the viewer so a sail never shows edge-on. Crew are hand-pixelled figures, drawn on a grid twice as fine as the hull's units, that stand, haul, steer, row or sit, and the ones on the near side stand in front of the sails. Each model is also built as its rig is set (a `Trim`): reefed or furled, heeling, a sail bellying under strain or shivering head to wind, or dismasted with a stump and a jury sail; the rig builders read the trim being drawn, so every vessel shows it without a recipe of its own. The renderer can also draw the rig alone, laid over about the deck, for a mast going by the board. Images are cached by heading, wind, pennant frame and trim, with at most 400 images in trims other than full sail. At draw time each vessel bobs on the swell by whole pixels and, under way, trails a foamy V wake on the chart's own grid.
- `shipyard.py` holds the vessel types, each a short recipe built from the kit with a note on the evidence behind it. The original Red Sea fleet includes the castaway's raft; the sunbuq, a small sewn coaster with one raked yard (Ibn Battuta sailed in them; the rig is inferred from later craft); the jalba, the sewn-plank pilgrim and cargo ship with a black oiled hull limed below the waterline, coir stitching, square palm-mat sails on two masts and a stern rudder; and the markab, the Karimi merchants' great sewn ship with a roofed deckhouse aft. The European seas add the færing, the Norse four-oared boat of the Gokstad find and the Norwegian coast, and the caravela pescareza, the small fishing caravel of 13th-century Portuguese charters, the two small boats a castaway can trade up to. Other playable designs include
  - a Hanseatic cog (13th–14th century);
  - a Mediterranean nave with two lateens and quarter steering oars (13th century);
  - a Song ocean junk with battened sails (13th century);
  - a Portuguese caravela latina with the Order of Christ's cross on its sails (15th century);
  - a carrack with a high forecastle, a main topsail over a fighting top, and a lateen mizzen (late 15th–16th century);
  - a Venetian galea sottile with oar banks, a spur, and a stern awning (14th–16th century).

  Add a type with `@ship_type`.
- `market_art.py` paints the merchant's stall beside each market: an awning in the port's colours, the harbour behind, the merchant at his counter, and goods piled in front. It also writes his greeting from the day's prices. `port_art.py` paints the other three scenes in the same style: a sewn hull on the stocks with the shipwright's adze raised, the funduq's arcaded courtyard at dusk, and the money-changer on his carpet with his balance, coin, ledgers and strongbox. `north_art.py` paints the Narrow Seas' own four under a grey sky: a market stall under a shingled pentice with woolpacks, wine casks, a herring barrel and a steelyard; a clinker cog on the stocks beside a pit-saw and a pitch pot; an alehouse with a hearth, ale casks and a trestle table; and the Italian bankers' room with its chequered counting cloth, jettons and leaded window. Iberia's Christian ports use the same four under a hot sky: whitewashed houses, a blue sea, dry hills, and a lateener in the harbour; their yard builds a caravel the southern way, frame first, her ribs standing whole above three flush, caulked strakes and a curved stem. `chandler_art.py` paints the chandler's shop in each of the three looks: rope and tackle blocks hung from the beam, lanterns and flasks on the shelves, the chandler at his counter, and tar, casks and an anchor on the floor, with the quay through a leaded window, open shutters or a pointed arch. The port screen picks the set by the port's look: each sea has a style ("levant", "north" or "south"), and a port can override it, as Ceuta, Málaga and Salé do.
- `seas.py` holds each sea as data: its chart, bounds, ports (read from `data/ports.toml`), currents, merchant ships, chart names, water colours, and the style its towns are built in. A new sea is a new `Sea` and a chart.
- `ship_fx.py` draws your ship in motion: `trim_of()` reads her trim from the voyage, and `ShipFx` watches the voyage frame by frame, as the sound does, for a sail splitting, the mast going, a shore strike and the anchor, playing each with flying cloth, a toppling rig, splinters, splashes, wreckage and spray. The chart and the close view draw your ship through it; every other ship sails at full sail.
- `terrain.py` paints the chart from its tiles, and keeps each sea's painting in a cache on disk, so a sea painted once comes up in a few hundredths of a second on later runs instead of one to two seconds. The cache lives in the user's cache folder (`~/.cache/against-the-current` on Linux, `%LOCALAPPDATA%` on Windows, `~/Library/Caches` on a Mac), or wherever `AGAINST_THE_CURRENT_CACHE` points. A painting is used only while the chart, its sea's colours and towns, and the painter's code are the same as when it was made. It paints coasts, banded depths, fringing reefs in warm seas and sand flats in cold ones, field strips and hedgerows, relief shading lit from the north-west, peaks, trees, and port towns with minarets or spires. Its `Camera` picks the part of the chart in view, easing after the ship and snapping to the 3× pixel grid.
- `close.py` is the close view. It repaints the chart's tiles at 28 art pixels a tile, in chunks of 8 × 8 tiles, a few per frame; until a chunk is ready, the chart's own painting stands in for it. Each chunk is built with whole-surface pygame operations: smoothscaled tile fields, noise, threshold masks and shifted blends. No pixel loop runs in Python. Every chunk is painted with a margin and sampled so that neighbours meet without a seam.
- `town.py` lays out each port for the close view and paints its buildings. `BUILDINGS` maps each building type to a painter. `INDUSTRIES` lists what each kind of ground can be put to, and `lay_out` places them by the town's prosperity and any investments. A new special building is a painter and a placement rule.
- `menu.py` draws the opening choice of sea.
- `ui.py` draws the desk everything is set in: dark oak planks, a title bar across the top naming the sea (and, when docked, the port under its flag), with the coin in your purse, what your account at the counting house holds and what you owe on its loan (each with its daily rate in brackets), and the day and hour, and a brass rail along the foot where the keys sit on brass plates. On it go the chart frame with its degree scale, the helm dial and the plate under it, and the ledger sidebar with your ship's portrait and the ship's log. `port_ui.py` draws the port's four tabs, `hold_ui.py` the hold, and `ship_card.py` a merchant ship's card.
- `vessels.py` reads the ships and rigs from `data/ships.toml` and works out drive and crew; `weather.py` reads `data/weather.toml`, picks each sea's spells of wind, gusts it, works out the press on a ship's rig and the storm's shove, and reads the sky and the temperature from the wind; `sky.py` draws the sky's rain, dust, gloom and lightning over the chart; `market.py` reads the goods and runs the markets and the hold; `bank.py` holds the counting house's account and the merchant ventures. Their numbers are in `data/`.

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
| `1` to `9`, `0` | Port piers, on water, numbered as in the sea's port list (`0` is the tenth) |

The chart labels use medieval Arabic names: Baḥr al-Qulzum for the Red Sea, al-Ḥijāz, Tihāma, Madyan, Najd, al-Yaman, Ṭūr Sīnāʾ, al-Ṣaʿīd (Upper Egypt), Bilād al-Bujja, al-Ḥabasha, and Bilād al-Barbar for the Somali coast.

### Growing the world

`tools/extend_map.py` grows the chart region by region. It keeps the existing tiles as they are and classifies the new ones from real coastlines: a tile is water where its centre falls inside one of the region's sea polygons, given in longitude and latitude, and land of a kind chosen by simple regional rules (the granite of southern Sinai, the Red Sea Hills behind a sand plain, the Nile's fertile strip). The Red Sea block was grown north to Suez and Aqaba and east into the Gulf of Aden this way. To add the next region, add its sea polygons and land rules, grow the bounds, and update the sea's `bounds` in `seas.py`.

`tools/narrow_seas.py` draws `maps/narrow_seas.txt` from scratch in the same way: landmass polygons in longitude and latitude, tidal flats such as the Wadden Sea and the Goodwin Sands, carved river mouths (Thames, Solent, Severn, Zwin, Seine, Weser, Tyne, Dee, Humber, Ems, Elbe), and regional rules for the ground, whose edges wander with smooth noise. Its labels are the period's Latin: Mare Germanicum, Mare Britannicum, Anglia, Flandria, Normannia.

`tools/europe.py` draws the other European sections on the Narrow Seas' grid. Each tile is 0.11° of longitude by 0.10° of latitude, counted from 6.5 W, 55.6 N. A section is a window on that grid: `tools/baltic.py`, `tools/biscay.py`, `tools/iberia.py`, `tools/north_sea.py`, `tools/ireland.py`, `tools/gulf.py` and `tools/western_med.py` each give its corner and size, coastlines, flats, channels kept open (1.4 to 1.8 tiles either side of their line) so the river ports, firths and fjords such as the Oslofjord, the Little Belt and the Firth of Tay can be sailed into, port markers and ground rules. Where two sections overlap, as the Baltic and the Narrow Seas do over Jutland and the German Bight, both trace the same coast. A ship needs water two tiles wide to pass, so a one-tile gap between islets looks open on the painted chart but is shut; the tool finds every such narrow and wears away the islet or headland tip beside it until it is open. When a channel is added later, it is carved into the existing map (land under it becomes water) rather than redrawing the whole section, so the ground elsewhere keeps its roll; a test checks that each inlet joins the open sea. A sea's `world` and `bounds` in `seas.py` say which sections join. Run it from the repository root:

```bash
python tools/europe.py baltic maps/baltic.txt
```

## Credits

Sounds are edits of CC0 and public-domain recordings from Freesound, Wikimedia Commons and OpenGameArt. `assets/audio` lists each source and its author.

The interface is set in [EB Garamond](https://github.com/georgd/EB-Garamond) by Georg Duffner, bundled in `assets/fonts` under the SIL Open Font License 1.1 (`assets/fonts/OFL.txt`). The bundled bold cut has no accented letters, so `ui.Face` borrows them from the regular cut and draws them a pixel heavier.
