"""The Karimi counting house: deposits, loans, and shares in other merchants' voyages.

The Karimi merchants of the 12th to 15th centuries ran the Red Sea spice trade and lent to
merchants and sultans alike. Islamic law frowned on interest (riba), so a house's return was
usually framed as a share of profit (a qirad partnership); here it is simply paid daily.
The account is kept by the house's agents in every port.
"""
from dataclasses import dataclass, field
from math import ceil, floor

from gamedata import ECONOMY

# All tuned in data/economy.toml.
BANK, VENTURES = ECONOMY["bank"], ECONOMY["ventures"]
# The house's daily share to depositors, and what it adds to a debt each day, for a ship that flies no flag.
# Under a flag, it deals at that nation's rates (nations.Crown).
DEPOSIT_RATE = BANK["deposit_rate"]
LOAN_RATE = BANK["loan_rate"]
BASE_CREDIT = BANK["base_credit"]  # what the house will lend anyone with a ship and a name
LEND_AGAINST = BANK["lend_against"]  # share of your ship and shares' worth it lends against besides
SEIZE_AT = BANK["seize_at"]  # past this share of the credit limit, the house takes back what it can
SHARE_SPREAD = BANK["share_spread"]  # the house's cut on each share it buys or sells for you
PAYOUT = VENTURES["payout"]  # share of a venture's profit paid out; the rest stays in the venture
SHARE_FLOOR = VENTURES["share_floor"]


@dataclass
class Venture:
    """One merchant ship's trading venture, divided into shares."""
    name: str
    owner: str
    shares: int = VENTURES["shares"]
    value: float = VENTURES["share_value"]  # the house's valuation of one share
    last: str = "Fitting out"

    def prices(self):
        return ceil(self.value * (1 + SHARE_SPREAD)), floor(self.value * (1 - SHARE_SPREAD))

    @property
    def capital(self):
        return self.value * self.shares

    def settle(self, profit):
        """Book a voyage's profit or loss. Returns the dividend paid on each share."""
        per_share = profit / self.shares
        if per_share > 0:
            dividend = per_share * PAYOUT
            self.value += per_share - dividend
        else:
            dividend = 0.0
            self.value = max(SHARE_FLOOR, self.value + per_share)
        return dividend


@dataclass
class Account:
    deposit: float = 0.0
    debt: float = 0.0
    shares: dict[str, int] = field(default_factory=dict)

    def held(self, venture):
        return self.shares.get(venture.name, 0)

    def share_value(self, ventures):
        return sum(self.held(venture) * venture.prices()[1] for venture in ventures)

    def accrue(self, rates=(DEPOSIT_RATE, LOAN_RATE), days=1):
        """A day's interest each way, at (deposit rate, loan rate)."""
        deposit_rate, loan_rate = rates
        self.deposit *= (1 + deposit_rate) ** days
        self.debt *= (1 + loan_rate) ** days

    def credit_limit(self, collateral, ventures):
        """The most the house will have outstanding: a base line, plus a share of what you own."""
        return BASE_CREDIT + round(collateral * LEND_AGAINST + self.share_value(ventures) * LEND_AGAINST)

    def seize(self, limit, ventures):
        """If a debt has run far past the limit, take deposits and then shares against it."""
        if self.debt <= limit * SEIZE_AT:
            return ""
        taken = []
        if self.deposit:
            amount = min(self.deposit, self.debt)
            self.deposit -= amount
            self.debt -= amount
            taken.append(f"{round(amount):,} coins of deposits")
        for venture in ventures:
            if self.debt <= limit or not self.held(venture):
                continue
            sell = venture.prices()[1]
            count = min(self.held(venture), ceil(self.debt / sell))
            self.shares[venture.name] -= count
            self.debt = max(0.0, self.debt - count * sell)
            taken.append(f"{count} shares in the {venture.name}")
        if not taken:
            return ""
        return f"The Karimi house seized {' and '.join(taken)} against your debt."
