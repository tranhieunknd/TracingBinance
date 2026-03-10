from datetime import datetime, timezone

from tortoise.expressions import Q
from tortoise.transactions import in_transaction

from binance_coin.constants import labels
from binance_coin.models.config_coin import ConfigCoin


class ConfigCoinRepo:
    def __init__(self):
        self.config = {}

    def get_config(self, key):
        return self.config.get(key)

    def set_config(self, key, value):
        self.config[key] = value

    @staticmethod
    def is_active_window(start_date, end_date, now: datetime) -> bool:
        if start_date is not None and start_date > now:
            return False
        if end_date is not None and end_date <= now:
            return False
        return True

    @staticmethod
    def _active_window_q(now: datetime) -> Q:
        return (Q(start_date__isnull=True) | Q(start_date__lte=now)) & (
            Q(end_date__isnull=True) | Q(end_date__gt=now)
        )

    @staticmethod
    async def get_by_coin_and_interval(coin: str, interval: str) -> ConfigCoin:
        now = datetime.now(timezone.utc)
        return (
            await ConfigCoin.filter(
                coin_symbol=coin,
                interval_type=interval,
                status=labels.STATUS_ACTIVE,
            )
            .filter(ConfigCoinRepo._active_window_q(now))
            .order_by("modify_time")
            .first()
        )

    @staticmethod
    async def list_check_active_configs(time_pending: int) -> list[ConfigCoin]:
        now = datetime.now(timezone.utc)
        coins_to_process: list[ConfigCoin] = []
        async with in_transaction():
            list_coin = (
                await ConfigCoin.filter(status=labels.STATUS_ACTIVE)
                .filter(ConfigCoinRepo._active_window_q(now))
                .filter(last_checked_time__lte=now)
                .order_by("modify_time")
                .all()
            )

            for coin in list_coin:
                if coin.last_checked_time > now:
                    continue

                if coin.last_checked_unix is not None:
                    last_checked_at = datetime.fromtimestamp(
                        coin.last_checked_unix, tz=timezone.utc
                    )
                else:
                    last_checked_at = coin.last_checked_time
                    if last_checked_at.tzinfo is None:
                        last_checked_at = last_checked_at.replace(tzinfo=timezone.utc)

                if (now - last_checked_at).total_seconds() < time_pending:
                    continue

                updated = await ConfigCoin.filter(
                    id=coin.id,
                    last_checked_unix=coin.last_checked_unix,
                ).update(
                    last_checked_unix=int(now.timestamp()),
                    last_checked_time=now,
                )

                if updated == 1:
                    coin.last_checked_unix = int(now.timestamp())
                    coin.last_checked_time = now
                    coins_to_process.append(coin)

        return coins_to_process