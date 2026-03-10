from tortoise.models import Model
from tortoise import fields
from datetime import datetime, timezone
import binance_coin.constants.labels as labels
from tortoise.expressions import Q

# chỉ định rõ tên bảng trong db
# Nếu không chỉ định, Tortoise sẽ tự động tạo tên bảng dựa trên tên lớp (class name)
# Ví dụ: class SellBuy sẽ tạo bảng tên là "sellbuy" theo mặc định
class Transaction(Model):
    id = fields.IntField(pk=True, generated=True, description="ID tự tăng")
    coin_symbol = fields.CharField(max_length=32, description="Mã coin, ví dụ: BTCUSDT")
    interval_type = fields.CharField(max_length=8, description="Khung thời gian, ví dụ: 1m, 5m, 15m, 1h, 4h, 1d") # 1m, 5m, 15m, 1h, 4h, 1d

    status = fields.CharField(max_length=20, default=labels.STATUS_ACTIVE, description="Trang thái khi mua, bán; P: pending, C: completed, F: failed")
    type = fields.CharField(max_length=10, description="Loại giao dịch; B: buy, S: sell")

    orderId = fields.CharField(max_length=100, description="ID đơn hàng")

    init_price = fields.FloatField(description="Giá mua/bán khởi tạo")
    init_quantity = fields.FloatField(description="Số lượng mua/bán khởi tạo")
    fee = fields.FloatField(default=0.0, description="Phí giao dịch")
    trade_time = fields.DatetimeField(description="Thời điểm giao dịch")

    matching_price = fields.FloatField(description="Giá mua/bán khớp lệnh")
    matching_quantity = fields.FloatField(description="Số lượng mua/bán khớp lệnh")

    # validity_time = fields.DatetimeField(null=True, description="Thời điểm hết hạn đơn hàng")
    cancel_time = fields.DatetimeField(null=True, description="Thời điểm hủy đơn hàng")

    exchange_type = fields.CharField(max_length=20, description="Loại sàn giao dịch; Spot, Futures")
    platform = fields.CharField(max_length=20, description="Nền tảng giao dịch; Binance, Coinbase,...")

    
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
        table = "Transaction"                    # Tên bảng
        table_description = "Bảng chứa thông tin giao dịch với sàn"  # Mô tả bảng
        # unique_together = (("coin_symbol", "interval"),)  # Ràng buộc unique
        # indexes = (("coin_symbol", "sell_time"),)         # Index
        ordering = ["-modify_time"]        # Sắp xếp mặc định
        abstract = False                 # Có phải abstract model không

    
    # async def get_by_coin_and_interval(coin: str, interval: str) -> ConfigCoin:
    #     return await ConfigCoin \
    #         .filter(coin_symbol=coin, interval_type=interval, status=labels.STATUS_ACTIVE) \
    #         .filter(Q(end_date__isnull=True) | Q(end_date__lt=datetime.now(), start_date__gte=datetime.now())) \
    #         .first()