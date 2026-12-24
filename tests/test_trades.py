"""Trades and prices: every good's compound price in every port (base price, rarity, price level, scarcity),
the trades that pull on their goods and the goods on their trades, what moves them, and the bookkeeper
whose skill opens a market's books."""
import unittest
from unittest import mock
from random import Random

import fortunes
import save
import trades
from market import GOODS, RARITY, SPECIAL_KEYS, TERMS, WHERE_SOLD, Listing, base_price, rarity, sea_ports
from officers import standard
from sailing import Voyage, load_chart
from tests.test_data import docked_at
from tests.test_nations import Quiet
from trades import RULES
from vessels import JALBA, RAFT

SALT, SILK, SPICES = GOODS["salt"], GOODS["silk"], GOODS["spices"]


class ComparePrices(unittest.TestCase):
    def test_a_price_compounds_base_rarity_level_and_scarcity(self):
        listing = Listing(120, 120, base=100, rarity="scarce", level=1.2)
        self.assertAlmostEqual(listing.standard(SALT), 100 * RARITY["scarce"])
        self.assertAlmostEqual(listing.price_for_stock(SALT, 120), 100 * RARITY["scarce"] * 1.2)
        short = listing.price_for_stock(SALT, 60)  # half the demand on the shelf: dearer still
        self.assertGreater(short, 100 * RARITY["scarce"] * 1.2)

    def test_rarities_climb_from_plentiful_to_unique(self):
        self.assertEqual(list(RARITY), ["plentiful", "common", "scarce", "rare", "exotic", "precious", "unique"])
        self.assertEqual(list(RARITY.values()), sorted(RARITY.values()))
        self.assertEqual(RARITY["common"], 1.0)

    def test_a_port_can_set_its_own_base_price(self):
        self.assertEqual(base_price(SALT, "Jeddah"), SALT.base_price)
        TERMS["salt", "Jeddah"] = {"price": 99}
        try:
            self.assertEqual(base_price(SALT, "Jeddah"), 99)
        finally:
            del TERMS["salt", "Jeddah"]


class Rarity(unittest.TestCase):
    def test_a_port_s_special_good_is_plentiful_there(self):
        for port, (key, _) in SPECIAL_KEYS.items():
            if (key, port) not in TERMS:
                self.assertEqual(rarity(GOODS[key], port), "plentiful", port)

    def test_a_ware_no_port_of_the_sea_lists_is_exotic_and_one_listed_nearby_is_rare(self):
        for port in sea_ports("Jeddah"):
            for good in GOODS.values():
                if good.provision or port in WHERE_SOLD[good.key]:
                    continue
                nearby = any(name in WHERE_SOLD[good.key] for name in sea_ports(port))
                expected = ("unique" if good.tier == "unique" else "rare" if nearby else
                            "precious" if good.tier == "precious" else "exotic")
                self.assertEqual(rarity(good, port, listed=False), expected, (good.key, port))

    def test_every_rarity_the_data_names_is_known(self):
        for (key, port), said in TERMS.items():
            self.assertIn(said.get("rarity", "common"), RARITY, (key, port))

    def test_new_markets_carry_their_base_and_rarity(self):
        voyage = docked_at("Aden")
        for product, listing in voyage.markets["Aden"].items():
            self.assertEqual(listing.rarity, rarity(product, "Aden"))
            self.assertEqual(listing.base, base_price(product, "Aden"))


class TradesAndGoods(unittest.TestCase):
    def test_a_trade_s_move_carries_a_share_to_each_of_its_goods(self):
        voyage = docked_at("Jeddah")
        levels, listings = voyage.trades["Jeddah"], voyage.listings("Jeddah")
        before = {product: listing.level for product, listing in listings}
        trade_before = levels["foodstuffs"]
        trades.move_trade(levels, listings, "foodstuffs", 0.2)
        self.assertAlmostEqual(levels["foodstuffs"], trade_before + 0.2)
        for product, listing in listings:
            moved = listing.level - before[product]
            self.assertAlmostEqual(moved, RULES["spread"] * 0.2 if product.category == "foodstuffs" else 0.0)

    def test_a_run_on_a_good_pulls_its_trade_a_little(self):
        voyage = docked_at("Jeddah")
        voyage.hold.wares[SALT] = 100
        levels = dict(voyage.trades["Jeddah"])
        level = voyage.markets["Jeddah"][SALT].level
        voyage.trade(SALT, False, 100)
        sold = 100 - voyage.hold.wares[SALT]
        drop = RULES["per_unit"] * sold
        self.assertAlmostEqual(voyage.markets["Jeddah"][SALT].level, level - drop)
        self.assertAlmostEqual(voyage.trades["Jeddah"]["foodstuffs"], levels["foodstuffs"] - RULES["pull"] * drop)
        self.assertEqual(voyage.trades["Jeddah"]["textiles"], levels["textiles"])

    def test_levels_settle_back_and_goods_follow_their_trade_by_a_share(self):
        levels = trades.fresh()
        listing = Listing(10, 10)
        listings = [(SALT, listing)]
        trades.move_trade(levels, listings, "foodstuffs", 0.4)
        for _ in range(3):
            trades.settle(levels, listings)
        self.assertGreater(levels["foodstuffs"], 1.0)
        # While its trade stays up, a good rests at a share of the trade's rise.
        self.assertAlmostEqual(trades.good_resting(levels["foodstuffs"]),
                               1 + RULES["spread"] * (levels["foodstuffs"] - 1))
        for _ in range(400):
            trades.settle(levels, listings)
        self.assertAlmostEqual(levels["foodstuffs"], 1.0, places=3)
        self.assertAlmostEqual(listing.level, 1.0, places=3)

    def test_levels_stay_within_bounds(self):
        levels, listing = trades.fresh(), Listing(10, 10)
        trades.move_trade(levels, [(SALT, listing)], "foodstuffs", 50)
        self.assertEqual(levels["foodstuffs"], RULES["highest"])
        trades.move_good(levels, SALT, listing, -50)
        self.assertEqual(listing.level, RULES["lowest"])


class WhatMovesTrades(unittest.TestCase):
    def test_a_voyage_begins_with_every_port_s_trades_at_rest(self):
        voyage = Voyage(load_chart(), Random(1))
        jeddah = voyage.trades["Jeddah"]  # Mamluk customs have long weighed on its trade
        self.assertAlmostEqual(jeddah["textiles"], trades.resting("textiles", "steady", voyage.crown("Jeddah").squeeze))
        self.assertLess(jeddah["textiles"], voyage.trades["Lübeck"]["textiles"])  # the Hanse's few pennies don't
        for product, listing in voyage.markets["Jeddah"].items():
            self.assertAlmostEqual(listing.level, trades.good_resting(jeddah[product.category]))

    def test_a_famine_raises_food_prices_in_its_town(self):
        voyage = docked_at("Jeddah")
        famine = next(disaster for disaster in fortunes.DISASTERS if disaster["what"] == "famine")
        levels = voyage.trades["Jeddah"]
        trades.move_trade(levels, voyage.listings("Jeddah"), "foodstuffs", famine["trades"]["foodstuffs"])
        self.assertGreater(levels["foodstuffs"], 1.0)
        self.assertGreater(voyage.markets["Jeddah"][SALT].level, 1.0)

    def test_a_plague_lowers_every_trade_of_its_town(self):
        voyage = docked_at("Jeddah")
        before = dict(voyage.trades["Aden"])
        voyage.random = Quiet(roll=0.0)
        with mock.patch("wars.new_day", return_value=[]):  # no war breaks out to lift its trades
            voyage.new_day()
        self.assertTrue(any("plague" in words for _, words, _ in voyage.unheard))
        # The plague's fall in every trade, then a boom (every roll strikes) lifts the first trade back.
        levels = voyage.trades["Aden"]
        for trade in list(trades.TRADES)[1:]:
            self.assertLess(levels[trade], before[trade], trade)

    def test_booms_and_slumps_come_and_wait_to_be_told_in_this_sea(self):
        voyage = docked_at("Jeddah")
        voyage.random = Random(5)
        told = 0
        for _ in range(400):
            voyage.new_day()
            told += any(" boom in " in words or " slumps in " in words for _, words, _ in voyage.unheard[:3])
        self.assertGreater(told, 0)
        moved = [level for levels in voyage.trades.values() for level in levels.values() if abs(level - 1) > 0.02]
        self.assertTrue(moved)

    def test_heavy_customs_rest_a_realm_s_trades_lower(self):
        self.assertAlmostEqual(trades.resting("textiles", squeeze=1.0), 1 - RULES["burden_sag"])
        self.assertEqual(trades.resting("textiles", squeeze=0.0), 1.0)

    def test_rich_towns_pay_more_for_luxuries_and_ruined_ones_less(self):
        self.assertGreater(trades.resting("luxuries", "rich"), 1.0)
        self.assertLess(trades.resting("luxuries", "ruined"), 1.0)
        self.assertEqual(trades.resting("textiles", "rich"), 1.0)

    def test_a_sea_reached_later_opens_where_its_trades_stand(self):
        voyage = Voyage(load_chart(), Random(1))
        far = "Lübeck"
        self.assertNotIn(far, voyage.markets)
        voyage.trades[far]["foodstuffs"] = 1.4
        from seas import SEAS
        voyage.meet(next(sea for sea in SEAS if sea.key == "baltic"))
        self.assertAlmostEqual(voyage.markets[far][SALT].level, trades.good_resting(1.4))


class TheBookkeeper(unittest.TestCase):
    def test_an_untrained_captain_reads_only_the_market_s_mood(self):
        voyage = docked_at("Jeddah")
        self.assertIsNone(voyage.reading("Jeddah", SALT, voyage.markets["Jeddah"][SALT]))

    def test_a_raft_has_no_berth_for_one(self):
        voyage = docked_at("Jeddah")
        self.assertIs(voyage.vessel, RAFT)
        voyage.hire_bookkeeper()
        self.assertEqual(voyage.officers, [])
        self.assertIn("raft has none", voyage.notice)

    def test_a_bookkeeper_opens_every_market_s_books(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        coins = voyage.hold.coins
        voyage.hire_bookkeeper()
        self.assertEqual([officer.job for officer in voyage.officers], ["bookkeeper"])
        self.assertEqual(coins - voyage.hold.coins, standard("bookkeeper").fee)
        listing = voyage.markets["Jeddah"][SALT]
        book = voyage.reading("Jeddah", SALT, listing)
        self.assertEqual(book["base"], SALT.base_price)
        self.assertEqual(book["rarity"], listing.rarity)
        buy, sell = voyage.prices("Jeddah", SALT, listing)
        self.assertAlmostEqual(book["buy"], buy / listing.standard(SALT))
        self.assertAlmostEqual(book["sell"], sell / listing.standard(SALT))
        self.assertGreater(book["buy"], book["sell"])
        self.assertIsNone(voyage.reading("Jeddah", GOODS["food"], voyage.markets["Jeddah"][GOODS["food"]])["sell"])
        voyage.hire_bookkeeper()
        self.assertEqual([officer.job for officer in voyage.officers], ["bookkeeper"])  # one is enough

    def test_he_is_paid_at_dawn_and_stays_unpaid(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        voyage.hire_bookkeeper()
        voyage.random = Quiet()
        coins = voyage.hold.coins
        voyage.new_day()
        self.assertEqual(coins - voyage.hold.coins, standard("bookkeeper").wage)
        voyage.hold.coins = 0
        voyage.new_day()
        self.assertEqual(len(voyage.officers), 1)
        self.assertIn("lose heart", voyage.notice)

    def test_he_can_be_paid_off(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        voyage.hire_bookkeeper()
        voyage.dismiss_bookkeeper()
        self.assertEqual(voyage.officers, [])


class Saved(unittest.TestCase):
    def test_levels_trades_and_officers_are_saved_and_terms_rederived(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        voyage.hire_bookkeeper()
        trades.move_trade(voyage.trades["Jeddah"], voyage.listings("Jeddah"), "foodstuffs", 0.3)
        voyage.buyer("Jeddah", SILK)  # a rare buyer
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.officers, voyage.officers)
        self.assertEqual(restored.trades, voyage.trades)
        for product, listing in voyage.markets["Jeddah"].items():
            again = restored.markets["Jeddah"][product]
            self.assertAlmostEqual(again.level, listing.level)
            self.assertEqual((again.base, again.rarity), (listing.base, listing.rarity))
        self.assertEqual(restored.rare["Jeddah"][SILK].rarity, voyage.rare["Jeddah"][SILK].rarity)

    def test_an_old_save_without_trades_loads_ordinary(self):
        voyage = docked_at("Jeddah")
        data = save.voyage(voyage)
        del data["trades"], data["officers"]
        for goods in data["markets"].values():
            for value in goods.values():
                del value["level"]
        restored = save.to_voyage(data)
        self.assertEqual(set(restored.trades["Jeddah"]), set(trades.TRADES))
        self.assertEqual(restored.markets["Jeddah"][SALT].level, 1.0)


if __name__ == "__main__":
    unittest.main()


class PreciousAndUnique(unittest.TestCase):
    def test_a_precious_luxury_is_dearer_than_an_exotic_and_a_unique_good_dearest(self):
        from market import GOODS, rarity
        self.assertEqual(rarity(GOODS["pearls"], "London", listed=False), "precious")
        self.assertEqual(rarity(GOODS["herring"], "Jeddah", listed=False), "exotic")
        self.assertEqual(rarity(GOODS["ambergris"], "Jeddah", listed=False), "unique")
        self.assertEqual(rarity(GOODS["ambergris"], "Bordeaux", listed=False), "unique")  # even in its own sea
        self.assertEqual(rarity(GOODS["ambergris"], "Bayonne"), "scarce")  # at home
        self.assertGreater(RARITY["unique"], RARITY["precious"])
        self.assertGreater(RARITY["precious"], RARITY["exotic"])

    def test_each_unique_good_is_made_in_one_port_only(self):
        from market import GOODS, SPECIALS, WHERE_SOLD
        uniques = [good for good in GOODS.values() if good.tier == "unique"]
        self.assertEqual(len(uniques), 9)
        for good in uniques:
            self.assertEqual(len(WHERE_SOLD[good.key]), 1, good.key)
            port = next(iter(WHERE_SOLD[good.key]))
            self.assertIs(SPECIALS[port][0], good)

    def test_a_unique_good_is_on_offer_only_while_its_circumstances_hold(self):
        from market import GOODS
        from tests.test_economy import docked
        voyage = docked("Bayonne")
        ambergris = GOODS["ambergris"]
        with mock.patch.object(type(voyage), "industries", lambda self, port: {"fishery"}):
            voyage.day = 290  # the height of winter (the voyage starts on 1 April)
            self.assertIn(ambergris, voyage.on_offer("Bayonne"))
            voyage.offer_special("Bayonne")
            voyage.day = 106  # summer: the whalers are home, and a flourishing town changes nothing
            voyage.prosperity["Bayonne"] = 1000
            self.assertNotIn(ambergris, voyage.on_offer("Bayonne"))
            self.assertEqual(voyage.unmet("Bayonne")[0][0], "season")
            voyage.offer_special("Bayonne")
            self.assertNotIn("Bayonne", voyage.opened)


class WarGoods(unittest.TestCase):
    def test_five_war_goods_and_the_new_seas_make_seventy_wares(self):
        from market import WARES
        self.assertEqual(len([good for good in WARES if good.category == "arms"]), 5)
        self.assertEqual(len(WARES), 70)

    def test_a_war_lifts_the_arms_trade(self):
        import tomllib
        from pathlib import Path
        rules = tomllib.loads((Path(__file__).resolve().parent.parent / "data" / "economy.toml").read_text(encoding="utf-8"))["wars"]
        self.assertGreater(rules["trades"]["arms"], 0)
        self.assertGreater(rules["rest"]["arms"], 0)
        self.assertIn("arms", trades.TRADES)
