"""The hand-edited data files in data/ hang together: every name they share points at something real."""
import tomllib
import unittest
from random import Random

import pygame

from gamedata import ECONOMY, load
from market import (GOODS, with_customs, MOST_WARES, SALT, SPECIALS, SPICES, SUPPLIES, WARES, WHERE_SOLD, Listing,
                    best_ware, new_markets)
from port_ui import rare_word, special_hint
from seas import AMENITIES, SEAS
import ui
from vessels import POLARS, RAFT, VESSELS

PORT_NAMES = [port.name for sea in SEAS for port in sea.ports]
with open("data/ports.toml", "rb") as _file:  # every port on any chart, the 4x charts' own harbours too
    PORT_NAMES += [port["name"] for ports in tomllib.load(_file).values() if isinstance(ports, list)
                   for port in ports if port["name"] not in PORT_NAMES]


class Goods(unittest.TestCase):
    def test_each_good_is_complete(self):
        import goods_art
        import town
        from ui import ICON_ROWS
        for key, good in GOODS.items():
            self.assertIn(good.kind, ("provision", "ware"), key)
            self.assertGreater(good.base_price, 0, key)
            painted = any((goods_art.ART / f"{name}.png").is_file() for name in (key, good.icon))  # a painting will do
            self.assertTrue(good.icon in ICON_ROWS or painted, f"{key}: no icon called {good.icon!r} in ui.py")
            for industry in good.requires:
                self.assertIn(industry, town.INDUSTRY, f"{key} requires an unknown industry, {industry!r}")
            if good.provision:
                self.assertGreater(good.lasts, 0, f"{key}: a provision must say how long it lasts")

    def test_markets_name_real_ports_with_sensible_stocks(self):
        for key, places in WHERE_SOLD.items():
            for port, (stock, demand) in places.items():
                self.assertIn(port, PORT_NAMES, f"{key} is sold at {port!r}, which is in no sea of ports.toml")
                self.assertGreaterEqual(stock, 0, f"{key} at {port}")
                self.assertGreater(demand, 0, f"{key} at {port}: demand must be above 0")

    def test_every_port_sells_every_provision_and_some_ware(self):
        for port in PORT_NAMES:
            for good in SUPPLIES:
                self.assertIn(port, WHERE_SOLD[good.key], f"{port} must sell {good.called}, or a ship could starve")
            self.assertTrue(any(port in WHERE_SOLD[good.key] for good in WARES), f"{port} sells no ware")


class Ports(unittest.TestCase):
    def test_every_sea_has_its_ports_and_names_are_unique(self):
        listed = {key for key in load("ports") if not key.endswith("_4x")} - {"palettes"}
        self.assertEqual(listed, {sea.key for sea in SEAS})
        self.assertEqual(len(PORT_NAMES), len(set(PORT_NAMES)), "a port name is used twice")

    def test_ports_are_marked_on_their_charts_and_offer_known_things(self):
        for sea in SEAS:
            chart = sea.chart_file.read_text()
            markers = [port.marker for port in sea.ports]
            self.assertEqual(len(markers), len(set(markers)), f"{sea.key}: two ports share a marker")
            for port in sea.ports:
                self.assertIn(port.marker, chart, f"{port.name}'s marker {port.marker!r} is not on its chart")
                self.assertLessEqual(set(port.amenities), set(AMENITIES), port.name)
                self.assertEqual(bool(port.shipwright), "shipwright" in port.amenities, port.name)
                self.assertIn(port.town.houses, ("flat", "gabled"), port.name)


class Ships(unittest.TestCase):
    def test_ships_have_rigs_art_and_sensible_crews(self):
        import shipyard
        self.assertIs(next(iter(VESSELS.values())), RAFT, "the raft must come first in ships.toml")
        for key, ship in VESSELS.items():
            self.assertIn(key, shipyard.SHIPYARD, f"{key}: no shipyard art draws it")
            self.assertTrue(ship.rig == "paddle" or ship.rig in POLARS, f"{key}: unknown rig {ship.rig!r}")
            self.assertLessEqual(ship.crew_min, ship.crew_max, key)

    def test_rigs_run_from_dead_downwind_to_dead_upwind(self):
        for rig, points in POLARS.items():
            angles = [angle for angle, _ in points]
            self.assertEqual((angles[0], angles[-1]), (0, 180), rig)
            self.assertEqual(angles, sorted(angles), rig)


class Economy(unittest.TestCase):
    def test_market_rules_point_the_right_way(self):
        market = ECONOMY["market"]
        self.assertLess(market["cheapest"], 1)
        self.assertGreater(market["dearest"], 1)
        self.assertGreaterEqual(market["buy_markup"], 1)
        self.assertLessEqual(market["sell_markdown"], 1)
        self.assertLess(market["wanted_below"], 1)
        self.assertGreater(market["glutted_above"], 1)
        self.assertTrue(0 <= market["drift"] <= 1)

    def test_a_day_lasts_a_minute_and_the_game_speed_follows(self):
        from sailing import DAY_SECONDS, GAME_SPEED, HOURS_PER_DAY
        day = ECONOMY["time"]["day_seconds"]
        self.assertTrue(DAY_SECONDS[0] <= day <= DAY_SECONDS[1])
        self.assertAlmostEqual(GAME_SPEED * day, HOURS_PER_DAY)

    def test_a_faster_game_takes_more_steps_none_too_long(self):
        from sailing import STEP_HOURS, game_steps
        self.assertEqual(game_steps(0.0), [])
        self.assertEqual(game_steps(0.02, 1.0), [0.02])
        steps = game_steps(0.05, 4.0)  # a slow frame at the fastest speed
        self.assertAlmostEqual(sum(steps), 0.2)
        self.assertTrue(all(step <= STEP_HOURS + 1e-12 for step in steps))
        self.assertEqual(len(steps), 4)
        self.assertAlmostEqual(sum(game_steps(0.05, 0.25)), 0.0125)

    def test_a_new_voyage_starts_with_provisions_the_raft_can_carry(self):
        for key, units in ECONOMY["start"]["supplies"].items():
            self.assertIn(GOODS[key], SUPPLIES, key)
            self.assertLessEqual(units, RAFT.stores, key)

    def test_hazards_are_chances(self):
        for hazard in ECONOMY["ventures"]["hazards"]:
            self.assertTrue(0 <= hazard["chance"] <= 1 and 0 <= hazard["loss"] <= 1, hazard["what"])


class RegionalGoods(unittest.TestCase):
    """Each port trades its own wares, at most nine of them, and may keep one special good back."""

    def test_markets_list_at_most_nine_wares_and_one_special(self):
        for port in PORT_NAMES:
            wares = [good for good in WARES if port in WHERE_SOLD[good.key]]
            self.assertLessEqual(len(wares), MOST_WARES, f"{port} lists {len(wares)} wares")
        for port, (good, conditions) in SPECIALS.items():
            self.assertIn(port, WHERE_SOLD[good.key], port)
            self.assertTrue(conditions, f"{port}'s special good needs a condition")

    def test_each_regional_good_can_be_bought_cheap_somewhere_and_sold_dear_elsewhere(self):
        for good in WARES:
            ratios = [stock / demand for stock, demand in WHERE_SOLD[good.key].values()]
            self.assertTrue(ratios, good.key)
            if good.tier == "unique":  # made in one port, wanted as a rarity everywhere else
                continue
            self.assertGreater(max(ratios), 1, f"nowhere has a surplus of {good.key}")
            self.assertLess(min(ratios), 1, f"nowhere wants {good.key}")

    def test_goods_have_categories(self):
        for good in GOODS.values():
            self.assertIn(good.category, ("provisions", "foodstuffs", "textiles", "raw materials", "luxuries", "arms"),
                          good.key)

    def test_best_ware_only_weighs_wares_both_markets_trade(self):
        here = {SALT: Listing(40, 10), SPICES: Listing(40, 10)}
        there = {SALT: Listing(5, 10)}
        self.assertEqual(best_ware(here, there)[0], SALT)
        self.assertEqual(best_ware(here, {}), (None, 0))

    def test_a_ware_a_port_does_not_trade_cannot_be_bought_there(self):
        voyage = docked_at("Jeddah")
        voyage.trade(GOODS["silk"], True)
        self.assertIn("No one in Jeddah deals in silk", voyage.notice)
        self.assertEqual(voyage.hold.owned(GOODS["silk"]), 0)


def docked_at(name, coins=20000):
    from sailing import Voyage, load_chart
    chart = load_chart()
    voyage = Voyage(chart, Random(3))
    voyage.hold.coins = coins
    voyage.position = next(port for port in chart.ports if port.name == name).position
    voyage.toggle_dock()
    return voyage


class SpecialGoods(unittest.TestCase):
    def test_aden_keeps_its_frankincense_back_until_you_have_sold_enough_there(self):
        frankincense = GOODS["frankincense"]
        voyage = docked_at("Aden")
        self.assertNotIn(frankincense, voyage.on_offer("Aden"))
        self.assertIn(frankincense, voyage.markets["Aden"])  # it is there; the merchant only keeps it back
        voyage.trade(frankincense, True)
        self.assertEqual(voyage.hold.owned(frankincense), 0)
        wanted = SPECIALS["Aden"][1]["sold"]
        self.assertIn(f"Sell me {wanted} more bales", " ".join(special_hint(voyage, "Aden")))

        voyage.hold.cargo_limit = 999
        voyage.hold.wares[SALT] = wanted - 1
        voyage.trade(SALT, False, None)
        self.assertEqual(voyage.sold["Aden"], wanted - 1)
        self.assertIn("Sell me 1 more bale and", " ".join(special_hint(voyage, "Aden")))
        self.assertNotIn(frankincense, voyage.on_offer("Aden"))
        voyage.hold.wares[SALT] = 1
        voyage.trade(SALT, False)
        self.assertIn("now offer you their frankincense", voyage.notice)
        self.assertIn(frankincense, voyage.on_offer("Aden"))
        self.assertEqual(special_hint(voyage, "Aden"), [])
        voyage.trade(frankincense, True)
        self.assertEqual(voyage.hold.owned(frankincense), 1)

    def test_prosperity_and_industry_can_be_conditions_too(self):
        voyage = docked_at("Jeddah")
        jeddah = voyage.markets["Jeddah"]
        dates = GOODS["dates"]
        stands = voyage.industries("Jeddah")
        self.assertTrue(stands)
        saved = dict(SPECIALS)
        try:
            SPECIALS["Jeddah"] = (dates, {"prosperity": voyage.prosperity["Jeddah"] + 5})
            self.assertNotIn(dates, voyage.on_offer("Jeddah"))
            self.assertIn("richer town", " ".join(special_hint(voyage, "Jeddah")))
            voyage.prosperity["Jeddah"] += 5
            voyage.offer_special("Jeddah")
            self.assertIn(dates, voyage.on_offer("Jeddah"))

            SPECIALS["Suakin"] = (dates, {"industry": "windmill"})  # windmills are northern: never here
            self.assertEqual(voyage.unmet("Suakin"), [("industry", "windmill", None)])
            SPECIALS["Suakin"] = (dates, {"industry": next(iter(stands))})
            voyage.position = voyage.chart.ports[1].position  # the condition is the port's own town
            self.assertEqual(len(voyage.unmet("Suakin")) <= 1, True)
        finally:
            SPECIALS.clear()
            SPECIALS.update(saved)
        self.assertIs(jeddah, voyage.markets["Jeddah"])


class SkillPlumbing(unittest.TestCase):
    """The market answers to the best skill in trade aboard: yours, or a bookkeeper's."""

    def test_a_new_voyage_reads_only_the_markets_mood(self):
        voyage = docked_at("Jeddah")
        self.assertFalse(any(voyage.reads_rates(good) for good in GOODS.values()))
        self.assertEqual(voyage.price_walk(SALT), 1.0)
        voyage.captain.set_level("trade", ECONOMY["skills"]["see_rates_at"])
        self.assertTrue(voyage.reads_rates(SALT))
        self.assertTrue(voyage.reads_rates(SPICES))  # one skill serves every trade

    def test_the_market_rate_is_the_value_before_the_merchants_markup(self):
        listing = Listing(5, 10)
        buy, sell = listing.prices(SALT)
        self.assertLess(sell, listing.rate(SALT))
        self.assertLess(listing.rate(SALT), buy)

    def test_bulk_skill_keeps_a_big_order_nearer_the_first_units_price(self):
        from market import Hold
        costs = []
        for walk in (1.0, 0.5, 0.0):
            hold = Hold(coins=100000, cargo_limit=999)
            costs.append(hold.quote(SALT, Listing(120, 120), 60, True, walk)[1])
        first = Listing(120, 120).prices(SALT)[0]
        self.assertGreater(costs[0], costs[1])
        self.assertGreater(costs[1], costs[2])
        self.assertEqual(costs[2], 60 * first)
        voyage = docked_at("Jeddah")
        voyage.captain.set_level("trade", 5)
        self.assertEqual(voyage.price_walk(SALT), 0.0)


class HoldCosts(unittest.TestCase):
    def test_the_hold_remembers_what_its_wares_cost(self):
        from hold_ui import HoldPanel
        voyage = docked_at("Jeddah")
        jeddah = voyage.markets["Jeddah"]
        first = jeddah[SALT].prices(SALT)[0]
        voyage.trade(SALT, True, 5)
        paid = voyage.hold.paid[SALT]
        self.assertEqual(round(paid / 5), voyage.hold.average_cost(SALT))
        self.assertGreaterEqual(voyage.hold.average_cost(SALT), first)
        voyage.trade(SALT, False, 2)
        self.assertAlmostEqual(voyage.hold.paid[SALT], paid * 3 / 5)
        line, = HoldPanel.lines(voyage)
        self.assertEqual((line.product, line.units, line.sell - line.cost), (SALT, 3, line.gain))
        self.assertFalse(line.rare or line.refused)
        voyage.toggle_dock()
        self.assertIsNone(HoldPanel.lines(voyage)[0].sell)  # at sea there is no market to quote


class RareWares(unittest.TestCase):
    """Every ware aboard has a value in every market, if only a thin one, unless the port's faith forbids it."""

    def test_a_port_buys_a_ware_its_market_does_not_list_at_a_thin_premium(self):
        silk = GOODS["silk"]
        voyage = docked_at("Jeddah")
        self.assertTrue(voyage.is_rare("Jeddah", silk))
        voyage.hold.wares[silk] = 40
        coins = voyage.hold.coins
        first = voyage.buyer("Jeddah", silk).prices(silk)[1]
        self.assertIn(voyage.buyer("Jeddah", silk).rarity, ("rare", "exotic", "precious"))
        self.assertGreater(first, silk.base_price * silk.abroad * ECONOMY["market"]["sell_markdown"])
        voyage.trade(silk, False)
        paid = with_customs((0, first), voyage.customs("Jeddah"))[1]  # less the customs
        self.assertEqual(voyage.hold.coins - coins, paid)
        self.assertEqual(voyage.sold["Jeddah"], 1)
        voyage.trade(silk, False, 30)
        self.assertLess(voyage.buyer("Jeddah", silk).prices(silk)[1], first * 0.6)  # few buyers: soon glutted
        voyage.trade(silk, True)
        self.assertIn("No one in Jeddah deals in silk", voyage.notice)  # it buys rarities, but doesn't sell them
        self.assertNotIn(silk, voyage.markets["Jeddah"])
        from tests.test_nations import Quiet
        voyage.random = Quiet()  # no boom, slump or plague to move the silk trade meanwhile
        for _ in range(30):
            voyage.new_day()
        self.assertAlmostEqual(voyage.buyer("Jeddah", silk).prices(silk)[1], first, delta=2)

    def test_bulk_goods_fetch_less_far_from_home_than_luxuries(self):
        voyage = docked_at("Jeddah")
        timber, furs = GOODS["timber"], GOODS["furs"]
        self.assertLess(voyage.buyer("Jeddah", timber).prices(timber)[1] / timber.base_price,
                        voyage.buyer("Jeddah", furs).prices(furs)[1] / furs.base_price)

    def test_muslim_ports_will_not_buy_wine(self):
        from hold_ui import HoldPanel
        wine = GOODS["wine"]
        voyage = docked_at("Jeddah")
        voyage.hold.wares[wine] = 5
        coins = voyage.hold.coins
        voyage.trade(wine, False, None)
        self.assertIn("No one in Jeddah will touch your wine", voyage.notice)
        self.assertEqual((voyage.hold.coins, voyage.hold.owned(wine)), (coins, 5))
        line, = HoldPanel.lines(voyage)
        self.assertTrue(line.refused)
        self.assertIsNone(line.sell)
        self.assertIn("No one here will touch it", " ".join(rare_word(voyage, "Jeddah")))

    def test_ports_have_a_faith_and_goods_name_only_known_faiths(self):
        faiths = {port.faith for sea in SEAS for port in sea.ports}
        self.assertEqual(faiths, {"islam", "christian"})
        for good in GOODS.values():
            self.assertLessEqual({faith for faith, _ in good.by_faith}, faiths, good.key)
            if not good.provision:
                self.assertTrue(0 < good.abroad <= 1, good.key)


class ShortCoins(unittest.TestCase):
    """The sidebar shortens a sum to K, M or B only when the full figure won't fit its place."""

    def test_short_forms_keep_three_figures(self):
        cases = {999: "999", 1000: "1K", 1234: "1.23K", 12345: "12.3K", 123456: "123K", 999999: "1M",
                 1234567: "1.23M", 45678901: "45.7M", 2_500_000_000: "2.5B", -2081: "-2.08K"}
        for value, short in cases.items():
            self.assertEqual(ui.short_coins(value), short, value)

    def test_a_row_writes_figures_in_full_until_they_crowd_it(self):
        pygame.font.init()
        font = ui.load_fonts()["bold"]
        self.assertEqual(ui.fit_row(font, [2, 2310, 2709], [100, 100, 100], 500), ["2", "2,310", "2,709"])
        crowded = ui.fit_row(font, [2, 1234567, -45210], [100, 100, 100], 480)
        self.assertEqual(crowded[0], "2")
        self.assertIn("1.23M", crowded)  # the widest goes short first
        self.assertLessEqual(sum(font.size(figure)[0] for figure in crowded) + 300, 480)


if __name__ == "__main__":
    unittest.main()


class ShipPortraits(unittest.TestCase):
    def test_every_merchant_has_its_painted_card_portrait(self):
        import pygame
        import ship_card
        pygame.display.init()
        pygame.display.set_mode((1, 1))
        # Only merchants have cards. Also check the paintings supplied for smaller player boats.
        merchants = {ship.key for sea in SEAS for _, _, ship, _, _ in sea.merchants}
        for key in merchants | {"raft", "faering", "pescareza"}:
            painting = ship_card.painted(key)
            self.assertIsNotNone(painting, key)
            self.assertEqual(painting.get_size(), ship_card.PORTRAIT, key)
