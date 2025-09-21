from tortoise.models import Model
from tortoise import fields
from datetime import datetime
from binance_coin.enums.position_state import PositionState
import binance_coin.constants.labels as labels

# chỉ định rõ tên bảng trong db
# Nếu không chỉ định, Tortoise sẽ tự động tạo tên bảng dựa trên tên lớp (class name)
# Ví dụ: class SellBuy sẽ tạo bảng tên là "sellbuy" theo mặc định
# Để đặt tên bảng khác, sử dụng Meta class như dưới đây         

class SellBuy(Model):
    id = fields.IntField(pk=True)
    coin_symbol = fields.CharField(max_length=32)
    interval = fields.CharField(max_length=8)
    
    sell_time = fields.DatetimeField(null=True)
    sell_price = fields.FloatField(null=True)
    
    buy_time = fields.DatetimeField(null=True)
    buy_price = fields.FloatField(null=True)
    
    position_active = fields.IntField(default=PositionState.KHONG_VI_THE.value)
    profit = fields.FloatField(default=0.0)
    trade_status = fields.CharField(max_length=10, default=labels.TRADE_STATUS_INIT) # O: open, C: closed, I: init, BP: by pass (ko giao dich)
    
    max_profit = fields.FloatField(default=0.0)
    current_profit = fields.FloatField(default=0.0)
    modify_time = fields.DatetimeField(auto_now=True)

    def __str__(self):
        return f"<SellBuy {self.coin_symbol}-{self.interval} buy:{self.buy_price} sell:{self.sell_price} pos:{self.position_active}>"

    def to_dict(self):
        return {
            "id": self.id,
            "coin_symbol": self.coin_symbol,
            "interval": self.interval,
            "sell_time": self.sell_time.isoformat() if self.sell_time else None,
            "sell_price": self.sell_price,
            "buy_time": self.buy_time.isoformat() if self.buy_time else None,
            "buy_price": self.buy_price,
            "position_active": self.position_active,
            "profit": self.profit,
            "trade_status": self.trade_status
        }
    class Meta:
        table = "Manager_Trading"                    # Tên bảng
        table_description = "Sell Buy transactions"  # Mô tả bảng
        # unique_together = (("coin_symbol", "interval"),)  # Ràng buộc unique
        # indexes = (("coin_symbol", "sell_time"),)         # Index
        ordering = ["-modify_time"]        # Sắp xếp mặc định
        abstract = False                 # Có phải abstract model không