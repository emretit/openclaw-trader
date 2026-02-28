import structlog
from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds

from src.config import Settings
from src.models.market import Market, Order, Outcome, Side

logger = structlog.get_logger()


class PolymarketClient:
    """Polymarket CLOB API client wrapper."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        creds = ApiCreds(
            api_key=settings.api_key,
            api_secret=settings.api_secret,
            api_passphrase=settings.api_passphrase,
        )
        self.client = ClobClient(
            host="https://clob.polymarket.com",
            key=settings.private_key,
            chain_id=settings.chain_id,
            creds=creds,
        )
        logger.info("polymarket_client_initialized", chain_id=settings.chain_id)

    async def get_markets(self, *, active_only: bool = True) -> list[Market]:
        """Fetch available markets."""
        raw_markets = self.client.get_markets()
        markets: list[Market] = []

        for m in raw_markets:
            if active_only and not m.get("active", False):
                continue

            tokens = m.get("tokens", [])
            if len(tokens) < 2:
                continue

            market = Market(
                condition_id=m["condition_id"],
                question=m.get("question", ""),
                token_yes=tokens[0]["token_id"],
                token_no=tokens[1]["token_id"],
                yes_price=float(tokens[0].get("price", 0.5)),
                no_price=float(tokens[1].get("price", 0.5)),
                volume_24h=float(m.get("volume_num_24hr", 0)),
                liquidity=float(m.get("liquidity_num", 0)),
                active=m.get("active", True),
            )
            markets.append(market)

        logger.info("markets_fetched", count=len(markets))
        return markets

    async def get_orderbook(self, token_id: str) -> dict:
        """Fetch orderbook for a token."""
        return self.client.get_order_book(token_id)

    async def place_order(self, order: Order) -> str | None:
        """Place an order. Returns order ID if successful."""
        if self.settings.dry_run:
            logger.info(
                "dry_run_order",
                market=order.market_id,
                side=order.side.value,
                outcome=order.outcome.value,
                price=order.price,
                size=order.size,
            )
            return "dry-run-order-id"

        token_id = order.market_id  # Simplified; map outcome to token
        signed_order = self.client.create_and_sign_order(
            {
                "token_id": token_id,
                "price": order.price,
                "size": order.size,
                "side": order.side.value,
            }
        )
        result = self.client.post_order(signed_order)
        order_id = result.get("orderID")
        logger.info("order_placed", order_id=order_id, side=order.side.value)
        return order_id

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel an existing order."""
        if self.settings.dry_run:
            logger.info("dry_run_cancel", order_id=order_id)
            return True

        result = self.client.cancel(order_id)
        logger.info("order_cancelled", order_id=order_id)
        return True

    async def get_positions(self) -> list[dict]:
        """Fetch current positions."""
        return self.client.get_positions()
