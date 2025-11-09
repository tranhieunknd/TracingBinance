
from datetime import datetime, timezone, timedelta
from binance_coin.constants import labels
from binance_coin.models.config_coin import ConfigCoin
from tortoise.expressions import Q
from tortoise.transactions import in_transaction
from datetime import timedelta


class ConfigCoinRepo:
    def __init__(self):
        self.config = {}

    def get_config(self, key):
        return self.config.get(key)

    def set_config(self, key, value):
        self.config[key] = value

    @staticmethod
    async def get_by_coin_and_interval(coin: str, interval: str) -> ConfigCoin:
        return await ConfigCoin \
            .filter(coin_symbol=coin, interval_type=interval, status=labels.STATUS_ACTIVE) \
            .filter(Q(end_date__isnull=True) | Q(end_date__lt=datetime.now(), start_date__gte=datetime.now())) \
            .order_by('modify_time') \
            .first()
    
    # Lấy danh sách các coin đủ lượt cần lấy ra chạy job
    @staticmethod
    async def list_check_active_configs(time_pending: int) -> list[ConfigCoin]:
        now = datetime.now(timezone.utc) # lay thoi gian hien tai theo UTC
        coins_to_process: list[ConfigCoin] = []
        async with in_transaction() as conn:
            # B1: lay ra danh sách các config coin cần check
            list_coin =  await ConfigCoin \
                .filter(status=labels.STATUS_ACTIVE) \
                .filter(Q(end_date__isnull=True) | Q(end_date__lt=now, start_date__gte=now)) \
                .filter(last_checked_time__lte=now - timedelta(seconds=time_pending)) \
                .order_by('modify_time') \
                .all()

            tolerance = timedelta(milliseconds=1)
            # B2: Cập nhật lại last_checked_time để tránh các job khác lấy cùng lúc
            for coin in list_coin:
                coin_time = coin.last_checked_time
                if coin_time.tzinfo is None:
                    coin_time = coin_time.replace(tzinfo=timezone.utc)

                # coin_temp_1 = await ConfigCoin.raw(""" SELECT * FROM Manager_Coin WHERE id = $1 AND last_checked_time = $2 """, [coin.id, coin.last_checked_time]) #.first()

                coin_temp_async =ConfigCoin.filter( id=coin.id )
                if coin.last_checked_unix is not None:
                    coin_temp_async = coin_temp_async.filter(last_checked_unix=coin.last_checked_unix)
                
                sql = coin_temp_async.sql(params_inline=True)
                coin_temp = await coin_temp_async.first()

                updated = await coin_temp_async.update(
                    last_checked_unix=int(datetime.now(timezone.utc).timestamp()),
                    last_checked_time=datetime.now(timezone.utc)
                )

                if updated == 1:
                    # có tìm thấy bản ghi và cập nhật thành công
                    coins_to_process.append(coin)
        return coins_to_process
