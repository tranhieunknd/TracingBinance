import asyncio

from binance_coin.models.config_coin import ConfigCoin
from binance_coin.repo.config_coin_repo import ConfigCoinRepo
from binance_coin.services.trading_bot import TradingBot
from binance_coin.utils.log_common import getLog


trading_bot = None
logger = getLog(__name__)


def get_trading_bot() -> TradingBot:
    global trading_bot
    if trading_bot is None:
        trading_bot = TradingBot()
    return trading_bot


async def scan_coin_job():
    list_coin: list[ConfigCoin] = await ConfigCoinRepo.list_check_active_configs(
        time_pending=30
    )
    if not list_coin:
        return []

    logger.info(
        "Scheduler - scan_coin_job: Bat dau xu ly danh sach coin co %s phan tu",
        len(list_coin),
    )
    bot = get_trading_bot()
    tasks = [bot.process_coin_job(coin) for coin in list_coin]
    return await asyncio.gather(*tasks, return_exceptions=True)