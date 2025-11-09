from tortoise.models import Model
from tortoise import fields
from datetime import datetime, timezone
import binance_coin.constants.labels as labels
from tortoise.expressions import Q

# chỉ định rõ tên bảng trong db
# Nếu không chỉ định, Tortoise sẽ tự động tạo tên bảng dựa trên tên lớp (class name)
# Ví dụ: class SellBuy sẽ tạo bảng tên là "sellbuy" theo mặc định
class ConfigCoin(Model):
    id = fields.IntField(pk=True, generated=True, description="ID tự tăng",)
    name = fields.CharField(max_length=64, null=True)
    description = fields.TextField(null=True)

    coin_symbol = fields.CharField(max_length=32, description="Mã coin, ví dụ: BTCUSDT")
    interval_type = fields.CharField(max_length=8, description="Khung thời gian, ví dụ: 1m, 5m, 15m, 1h, 4h, 1d") # 1m, 5m, 15m, 1h, 4h, 1d
    interval_value = fields.IntField(default=1, description="Giá trị khung thời gian (phút)") # 1, 5, 15, 60, 240, 1440 (phút)

    status = fields.CharField(max_length=20, default=labels.STATUS_ACTIVE, description="Trạng thái; A: active, I: inactive")

    initial_amount = fields.FloatField(default=0.0, description="Số tiền ban đầu dùng để giao dịch")

    current_amount = fields.FloatField(default=0.0, description="Số tiền hiện tại trong tài khoản giao dịch")

    start_date = fields.DatetimeField(null=True, description="Thời điểm bắt đầu")
    end_date = fields.DatetimeField(null=True, description="Thời điểm kết thúc")

    last_checked_time = fields.DatetimeField(auto_now_add=True, description="Thời điểm cuối cùng bot đã check dữ liệu")
    last_checked_unix = fields.BigIntField(default = int(datetime.now(timezone.utc).timestamp()), description="Unix time của thời điểm kiểm tra")

    max_profit = fields.FloatField(default=0.0, description="Lợi nhuận tối đa chốt được")

    create_by = fields.CharField(max_length=64, null=True)
    modify_by = fields.CharField(max_length=64, null=True)
    create_time = fields.DatetimeField(auto_now_add=True)
    modify_time = fields.DatetimeField(auto_now=True)

    def __str__(self):
        return f"<SellBuy {self.coin_symbol}-{self.interval} buy:{self.buy_price} sell:{self.sell_price} pos:{self.position_active}>"

    # def to_dict(self):
    #     return {
    #         "id": self.id,
    #         "coin_symbol": self.coin_symbol,
    #         "interval": self.interval,
    #         "sell_time": self.sell_time.isoformat() if self.sell_time else None,
    #         "sell_price": self.sell_price,
    #         "buy_time": self.buy_time.isoformat() if self.buy_time else None,
    #         "buy_price": self.buy_price,
    #         "position_active": self.position_active,
    #         "profit": self.profit,
    #         "trade_status": self.trade_status
    #     }
    class Meta:
        table = "Manager_Coin"                    # Tên bảng
        table_description = "Coin configuration"  # Mô tả bảng
        # unique_together = (("coin_symbol", "interval"),)  # Ràng buộc unique
        # indexes = (("coin_symbol", "sell_time"),)         # Index
        ordering = ["-modify_time"]        # Sắp xếp mặc định
        abstract = False                 # Có phải abstract model không

    
    # async def get_by_coin_and_interval(coin: str, interval: str) -> ConfigCoin:
    #     return await ConfigCoin \
    #         .filter(coin_symbol=coin, interval_type=interval, status=labels.STATUS_ACTIVE) \
    #         .filter(Q(end_date__isnull=True) | Q(end_date__lt=datetime.now(), start_date__gte=datetime.now())) \
    #         .first()