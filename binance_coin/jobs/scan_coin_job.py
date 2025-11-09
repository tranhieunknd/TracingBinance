
import asyncio
from binance_coin.models.config_coin import ConfigCoin
from binance_coin.repo.config_coin_repo import ConfigCoinRepo
from binance_coin.services.trading_bot import TradingBot
from binance_coin.utils.log_common import getLog
from datetime import datetime, timezone

trading_bot = TradingBot()
logger = getLog(__name__)

async def scan_coin_job():
    list_coin: list[ConfigCoin] = await ConfigCoinRepo.list_check_active_configs(time_pending=30)
    if list_coin:
        logger.info("Scheduler - scan_coin_job: Bat dau xu ly danh sach coin có {} phan tu".format(len(list_coin)))
        for coin in list_coin:
            asyncio.create_task(trading_bot.process_coin_job(coin)) 

# async def wrapper_item_for_log(coin: ConfigCoin):
   
#     await trading_bot.process_coin_job(coin)