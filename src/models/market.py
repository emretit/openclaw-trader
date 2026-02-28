from dataclasses import dataclass
from enum import Enum


class Side(Enum):
    BUY = "BUY"
    SELL = "SELL"


class Outcome(Enum):
    YES = "Yes"
    NO = "No"


@dataclass
class Market:
    condition_id: str
    question: str
    token_yes: str
    token_no: str
    yes_price: float
    no_price: float
    volume_24h: float
    liquidity: float
    active: bool = True

    @property
    def spread(self) -> float:
        return abs(1.0 - self.yes_price - self.no_price)

    @property
    def midpoint(self) -> float:
        return (self.yes_price + (1.0 - self.no_price)) / 2


@dataclass
class Order:
    market_id: str
    side: Side
    outcome: Outcome
    price: float
    size: float
    order_id: str | None = None


@dataclass
class Position:
    market_id: str
    outcome: Outcome
    size: float
    avg_entry_price: float
    unrealized_pnl: float = 0.0
