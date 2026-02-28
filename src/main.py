import asyncio
import signal
import sys

import structlog

from src.clients.polymarket import PolymarketClient
from src.config import Settings, settings
from src.strategies.spread import SpreadStrategy

logger = structlog.get_logger()

# Graceful shutdown
shutdown_event = asyncio.Event()


def handle_signal(sig: int, frame: object) -> None:
    logger.info("shutdown_signal_received", signal=sig)
    shutdown_event.set()


async def run_bot(config: Settings) -> None:
    """Main bot loop."""
    client = PolymarketClient(config)
    strategy = SpreadStrategy(client, config)

    logger.info(
        "bot_started",
        dry_run=config.dry_run,
        max_markets=config.max_markets,
        poll_interval=config.poll_interval,
    )

    if config.dry_run:
        logger.warning("DRY RUN MODE - no real trades will be placed")

    while not shutdown_event.is_set():
        try:
            markets = await client.get_markets()
            await strategy.execute(markets)
            logger.info("cycle_complete", active_orders=sum(
                len(v) for v in strategy.active_orders.values()
            ))
        except KeyboardInterrupt:
            break
        except Exception:
            logger.exception("cycle_error")

        try:
            await asyncio.wait_for(shutdown_event.wait(), timeout=config.poll_interval)
        except asyncio.TimeoutError:
            pass  # Normal timeout, continue loop

    logger.info("bot_stopped")


def main() -> None:
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(
            structlog.get_level_from_name(settings.log_level)
        ),
    )

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    try:
        asyncio.run(run_bot(settings))
    except KeyboardInterrupt:
        logger.info("interrupted")
        sys.exit(0)


if __name__ == "__main__":
    main()
