from binance_coin.config.env import EnvConfig
from tortoise import Tortoise

# Lấy thông tin kết nối từ biến môi trường hoặc cấu hình
DB_TYPE = EnvConfig.DB_TYPE_VALUE()  # 'mysql' or 'sqlite'
MYSQL_USER = EnvConfig.MYSQL_USER_VALUE()
MYSQL_PASSWORD = EnvConfig.MYSQL_PASSWORD_VALUE()
MYSQL_HOST = EnvConfig.MYSQL_HOST_VALUE()
MYSQL_PORT = EnvConfig.MYSQL_PORT_VALUE()
MYSQL_DB = EnvConfig.MYSQL_DB_VALUE()
SQLITE_PATH = EnvConfig.SQLITE_PATH_VALUE()
POOL_MINSIZE = EnvConfig.DB_POOL_MINSIZE_VALUE()  # số kết nối tối thiểu trong pool
POOL_MAXSIZE = EnvConfig.DB_POOL_MAXSIZE_VALUE()  # số kết nối tối đa trong pool

async def init_db():
    if DB_TYPE == 'sqlite':
        db_url = f"sqlite://{SQLITE_PATH}"

        config = {
            'connections': {
                'default': {
                    "engine": "tortoise.backends.sqlite",
                    "credentials": {"file_path": SQLITE_PATH}  # "default.sqlite3"
                }
            },
            'apps': {
                'models': {
                    'models': ['binance_coin.models.sell_buy', 'binance_coin.models.config_coin'],  # Tự động quét toàn bộ models
                    'default_connection': 'default',
                }
            }
        }

        await Tortoise.init(
            # db_url=db_url,
            # modules={'models': ['binance_coin.models']},  # Tự động quét toàn bộ models
            config=config

        )
    else:
        db_url = f"mysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
        await Tortoise.init(
            db_url=db_url,
            modules={'models': ['binance_coin.models']},  # Tự động quét toàn bộ models
            _pool_min_size=POOL_MINSIZE,
            _pool_max_size=POOL_MAXSIZE 
        )
    await Tortoise.generate_schemas()
