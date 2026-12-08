"""The counting house: deposits, loans, seizure, and shares in the merchant ships."""
import unittest
from random import Random

from bank import DEPOSIT_RATE, LOAN_RATE, Account, Venture
from nations import NATIONS
from market import SPICES, new_markets
from sailing import PortTraffic, Voyage, load_chart

CHART = load_chart()


def docked(coins=5000):
    traffic = PortTraffic(CHART, Random(8))
    voyage = Voyage(CHART, Random(8), ventures=traffic.ventures)
    voyage.hold.coins = coins
    voyage.position = CHART.ports[0].position
    voyage.toggle_dock()
    return voyage, traffic


class MerchantShips(unittest.TestCase):
    def test_every_sea_has_six_ships_named_once_in_the_world(self):
        from seas import SEAS
        names = [merchant[0] for sea in SEAS for merchant in sea.merchants]
        self.assertTrue(all(len(sea.merchants) == 6 for sea in SEAS))
        self.assertEqual(len(names), len(set(names)))  # shares are kept by the ship's name

    def test_ships_set_out_from_the_ports_in_turn(self):
        from sailing import chart_for
        from seas import RED_SEA
        chart = chart_for(RED_SEA)  # five ports for six ships: the sixth sets out from the first again
        traffic = PortTraffic(chart, Random(1))
        self.assertEqual([ship.home for ship in traffic.ships],
                         [port.name for port in chart.ports] + [chart.ports[0].name])


class Deposits(unittest.TestCase):
    def test_deposits_grow_and_come_back(self):
        voyage, _ = docked()
        voyage.deposit(1000)
        self.assertEqual((voyage.hold.coins, voyage.account.deposit), (4000, 1000))
        rate, _ = voyage.rates()
        voyage.update(24, 0, False, False)
        self.assertAlmostEqual(voyage.account.deposit, 1000 * (1 + rate))
        voyage.withdraw(None)
        self.assertEqual(voyage.hold.coins, 4000 + int(1000 * (1 + rate)))

    def test_the_house_only_deals_in_port(self):
        voyage, _ = docked()
        voyage.toggle_dock()
        voyage.deposit(100)
        self.assertEqual(voyage.account.deposit, 0)


class Loans(unittest.TestCase):
    def test_borrowing_is_limited_and_costs_interest(self):
        voyage, _ = docked(coins=0)
        limit = voyage.credit_limit()
        voyage.borrow(None)
        self.assertEqual((voyage.hold.coins, voyage.account.debt), (limit, limit))
        voyage.borrow(100)
        self.assertIn("no more", voyage.notice)
        _, rate = voyage.rates()
        voyage.update(24, 0, False, False)
        self.assertAlmostEqual(voyage.account.debt, limit * (1 + rate))
        voyage.repay(None)
        self.assertGreater(voyage.account.debt, 0)
        self.assertEqual(voyage.hold.coins, 0)
        voyage.hold.coins = 10000
        voyage.repay(None)
        self.assertEqual(voyage.account.debt, 0)
        self.assertEqual(voyage.notice, "Debt cleared.")

    def test_a_runaway_debt_is_taken_from_deposits_and_shares(self):
        account = Account(deposit=500, debt=5000, shares={"Nasim": 10})
        venture = Venture("Nasim", "someone")
        notice = account.seize(2000, [venture])
        self.assertIn("seized", notice)
        self.assertEqual(account.deposit, 0)
        self.assertLess(account.shares["Nasim"], 10)
        self.assertLessEqual(account.debt, 4500)


class Shares(unittest.TestCase):
    def test_buying_and_selling_shares_costs_the_spread(self):
        voyage, traffic = docked()
        venture = traffic.ventures[0]
        buy, sell = venture.prices()
        self.assertGreater(buy, sell)
        voyage.buy_shares(venture, 10)
        self.assertEqual((voyage.account.held(venture), voyage.hold.coins), (10, 5000 - 10 * buy))
        voyage.sell_shares(venture, None)
        self.assertEqual((voyage.account.held(venture), voyage.hold.coins), (0, 5000 - 10 * (buy - sell)))

    def test_ventures_settle_profit_and_loss(self):
        venture = Venture("Test", "someone", shares=10, value=100)
        dividend = venture.settle(200)
        self.assertAlmostEqual(dividend, 14)
        self.assertAlmostEqual(venture.value, 106)
        self.assertEqual(venture.settle(-500), 0)
        self.assertAlmostEqual(venture.value, 56)

    def test_a_ship_coming_in_trades_and_pays_its_shareholders(self):
        voyage, traffic = docked()
        markets = new_markets()
        ship = traffic.ships[0]
        aden = next(port for port in CHART.ports if port.name == "Aden")
        quseir = next(port for port in CHART.ports if port.name == "Quseir")
        ship.port = aden
        traffic.random = Random(1)
        traffic.ports = [aden, quseir]  # bound for Quseir, so she buys what pays there
        traffic.depart(ship, markets)
        # She buys in Aden what Quseir's market takes off her hands.
        product, bales, cost = ship.cargo
        self.assertIn(product, markets["Quseir"])
        self.assertIn(product, markets["Aden"])
        self.assertGreater(bales, 0)
        ship.port = quseir
        voyage.account.shares[ship.venture.name] = 10
        notice = traffic.arrive(ship, markets, voyage.account)
        self.assertIn(ship.venture.name, notice)


if __name__ == "__main__":
    unittest.main()


class RatesByFlag(unittest.TestCase):
    def test_the_house_deals_at_the_rates_of_your_flag(self):
        voyage, _ = docked()
        voyage.flag = "flanders"
        crown = voyage.crowns["flanders"]
        self.assertEqual(voyage.rates(), (crown.deposit, crown.loan))
        self.assertEqual((crown.deposit, crown.loan),
                         (NATIONS["flanders"].deposit_rate, NATIONS["flanders"].loan_rate))
        voyage.flag = None
        self.assertEqual(voyage.rates(), (DEPOSIT_RATE, LOAN_RATE))

    def test_a_loan_grows_at_its_flags_rate(self):
        voyage, _ = docked(coins=0)
        voyage.flag = "france"
        voyage.crowns["france"].loan = 0.03
        voyage.borrow(1000)
        self.assertIn("3.0% a day", voyage.notice)
        voyage.update(24, 0, False, False)
        self.assertAlmostEqual(voyage.account.debt, 1000 * 1.03)
