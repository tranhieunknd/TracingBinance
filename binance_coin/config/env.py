import os


class EnvConfig:
    @classmethod
    def DB_TYPE_VALUE(cls):
        return get_env("DB_TYPE", "sqlite").lower()

    @classmethod
    def MYSQL_USER_VALUE(cls):
        return get_env("MYSQL_USER", "root")

    @classmethod
    def MYSQL_PASSWORD_VALUE(cls):
        return get_env("MYSQL_PASSWORD", "")

    @classmethod
    def MYSQL_HOST_VALUE(cls):
        return get_env("MYSQL_HOST", "localhost")

    @classmethod
    def MYSQL_PORT_VALUE(cls):
        return get_env("MYSQL_PORT", "3306")

    @classmethod
    def MYSQL_DB_VALUE(cls):
        return get_env("MYSQL_DB", "tradingbot")

    @classmethod
    def SQLITE_PATH_VALUE(cls):
        return get_env("SQLITE_PATH", "tradingbot.db")

    @classmethod
    def DB_POOL_MINSIZE_VALUE(cls):
        return int(get_env("DB_POOL_MINSIZE", 10))

    @classmethod
    def DB_POOL_MAXSIZE_VALUE(cls):
        return int(get_env("DB_POOL_MAXSIZE", 30))

    @classmethod
    def API_KEY_VALUE(cls):
        return get_env("API_KEY", "YOUR_API_KEY_HERE")

    @classmethod
    def SECRET_KEY_VALUE(cls):
        return get_env("SECRET_KEY", "YOUR_SECRET_KEY_HERE")

    @classmethod
    def COIN_SYMBOL_VALUE(cls):
        return get_env("COIN_SYMBOL", "BTCUSDT")

    @classmethod
    def COIN_LIST_SYMBOL_VALUE(cls):
        return get_env("COIN_LIST_SYMBOL", "BTCUSDT,ETHUSDT,XRPUSDT")

    @classmethod
    def COIN_TIME_INTERVAL_VALUE(cls):
        return get_env("COIN_TIME_INTERVAL", "15m")

    @classmethod
    def COIN_SLEEP_INTERVAL_VALUE(cls):
        value = get_env("COIN_SLEEP_INTERVAL", None)
        if value is None:
            value = get_env("COIN_SLEEP_INTERVAL_SECONDS", 60)
        return int(value)

    @classmethod
    def COIN_MULTI_INTERVALS_VALUE(cls):
        return get_env("COIN_MULTI_INTERVALS", "5m:30|15m:60|1h:300")

    @classmethod
    def STATE_FILE_VALUE(cls):
        return get_env("STATE_FILE", "bot_state.json")

    @classmethod
    def MODE_VALUE(cls):
        return get_env("MODE", "single")

    @classmethod
    def LOG_LEVEL_VALUE(cls):
        return get_env("LOG_LEVEL", "INFO")

    @classmethod
    def LOG_FILENAME_VALUE(cls):
        return get_env("LOG_FILENAME", "trading_bot.log")

    @classmethod
    def SIGNAL_LOG_FILENAME_VALUE(cls):
        return get_env("SIGNAL_LOG_FILENAME", "signals.log")

    @classmethod
    def ENV_VALUE(cls):
        return get_env("ENV", "development")

    @classmethod
    def TRADING_STRATEGY_VALUE(cls):
        return get_env("TRADING_STRATEGY", "regime_switch")


def get_env(key, default=None, cast_type=None):
    value = os.getenv(key, default)
    if cast_type and value is not None:
        try:
            return cast_type(value)
        except Exception:
            return default
    return value