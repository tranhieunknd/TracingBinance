from binance_coin.config.env import EnvConfig
from tortoise import Tortoise


DB_TYPE = EnvConfig.DB_TYPE_VALUE()
MYSQL_USER = EnvConfig.MYSQL_USER_VALUE()
MYSQL_PASSWORD = EnvConfig.MYSQL_PASSWORD_VALUE()
MYSQL_HOST = EnvConfig.MYSQL_HOST_VALUE()
MYSQL_PORT = EnvConfig.MYSQL_PORT_VALUE()
MYSQL_DB = EnvConfig.MYSQL_DB_VALUE()
SQLITE_PATH = EnvConfig.SQLITE_PATH_VALUE()
POOL_MINSIZE = EnvConfig.DB_POOL_MINSIZE_VALUE()
POOL_MAXSIZE = EnvConfig.DB_POOL_MAXSIZE_VALUE()


async def init_db() -> None:
    if DB_TYPE == "sqlite":
        config = {
            "connections": {
                "default": {
                    "engine": "tortoise.backends.sqlite",
                    "credentials": {"file_path": SQLITE_PATH},
                }
            },
            "apps": {
                "models": {
                    "models": [
                        "binance_coin.models.sell_buy",
                        "binance_coin.models.config_coin",
                    ],
                    "default_connection": "default",
                }
            },
        }
        await Tortoise.init(config=config)
    else:
        db_url = f"mysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
        await Tortoise.init(
            db_url=db_url,
            modules={"models": ["binance_coin.models"]},
            _pool_min_size=POOL_MINSIZE,
            _pool_max_size=POOL_MAXSIZE,
        )

    if EnvConfig.ENV_VALUE().lower() != "production":
        await Tortoise.generate_schemas(safe=True)