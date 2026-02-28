import structlog

from src.clients.polymarket import PolymarketClient
from src.config import Settings
from src.models.market import Market, Order, Outcome, Side

logger = structlog.get_logger()


class SpreadStrategy:
    """Simple spread/market-making strategy.

    Places buy and sell orders on both sides of a market,
    profiting from the bid-ask spread.
    """

    def __init__(self, client: PolymarketClient, settings: Settings) -> None:
        self.client = client
        self.settings = settings
        self.active_orders: dict[str, list[Order]] = {}
        self.daily_pnl: float = 0.0

    def select_markets(self, markets: list[Market]) -> list[Market]:
        """Filter markets suitable for spread trading."""
        suitable = [
            m
            for m in markets
            if m.spread >= self.settings.min_spread
            and m.liquidity > 1000
            and m.volume_24h > 500
            and 0.15 < m.yes_price < 0.85  # Avoid extreme odds
        ]
        suitable.sort(key=lambda m: m.volume_24h, reverse=True)
        return suitable[: self.settings.max_markets]

    async def generate_orders(self, market: Market) -> list[Order]:
        """Generate buy/sell orders for a market."""
        if self.daily_pnl <= -self.settings.max_daily_loss:
            logger.warning("daily_loss_limit_reached", pnl=self.daily_pnl)
            return []

        orders: list[Order] = []
        half_spread = self.settings.min_spread / 2
        size = min(self.settings.max_position_size / 4, 25.0)

        # YES side: buy below midpoint, sell above
        buy_yes = Order(
            market_id=market.token_yes,
            side=Side.BUY,
            outcome=Outcome.YES,
            price=round(market.yes_price - half_spread, 3),
            size=size,
        )
        sell_yes = Order(
            market_id=market.token_yes,
            side=Side.SELL,
            outcome=Outcome.YES,
            price=round(market.yes_price + half_spread, 3),
            size=size,
        )

        # NO side: buy below midpoint, sell above
        buy_no = Order(
            market_id=market.token_no,
            side=Side.BUY,
            outcome=Outcome.NO,
            price=round(market.no_price - half_spread, 3),
            size=size,
        )
        sell_no = Order(
            market_id=market.token_no,
            side=Side.SELL,
            outcome=Outcome.NO,
            price=round(market.no_price + half_spread, 3),
            size=size,
        )

        orders.extend([buy_yes, sell_yes, buy_no, sell_no])

        logger.info(
            "orders_generated",
            market=market.question[:50],
            count=len(orders),
            spread=market.spread,
        )
        return orders

    async def execute(self, markets: list[Market]) -> None:
        """Run one cycle of the strategy."""
        selected = self.select_markets(markets)
        logger.info("strategy_cycle", selected_markets=len(selected))

        for market in selected:
            # Cancel existing orders for this market
            existing = self.active_orders.get(market.condition_id, [])
            for order in existing:
                if order.order_id:
                    await self.client.cancel_order(order.order_id)

            # Generate and place new orders
            new_orders = await self.generate_orders(market)
            placed: list[Order] = []
            for order in new_orders:
                order_id = await self.client.place_order(order)
                if order_id:
                    order.order_id = order_id
                    placed.append(order)

            self.active_orders[market.condition_id] = placed
