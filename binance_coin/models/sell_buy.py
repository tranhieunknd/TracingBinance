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
    id = fields.IntField(pk=True, generated=True, description="ID tự tăng",)
    coin_symbol = fields.CharField(max_length=32, description="Mã coin, ví dụ: BTCUSDT")
    interval = fields.CharField(max_length=8, description="Khung thời gian, ví dụ: 1m, 5m, 15m, 1h, 4h, 1d")
    
    sell_time = fields.DatetimeField(null=True, description="Thời điểm bán ra")
    sell_price = fields.FloatField(null=True, description="Giá bán ra")
    
    buy_time = fields.DatetimeField(null=True, description="Thời điểm mua vào")
    buy_price = fields.FloatField(null=True, description="Giá mua vào")
    
    position_active = fields.IntField(default=PositionState.KHONG_VI_THE.value,\
                                       description="Trạng thái vị thế; 2: không có vị thế (Không coin), 1: Đang có vị thế (có coin), 3: ko action") # 0: không có vị thế, 1: mua vào, 2: bán ra
    profit = fields.FloatField(default=0.0, description="Lợi nhuận sau khi bán")
    trade_status = fields.CharField(max_length=10, default=labels.TRADE_STATUS_INIT, description="Trạng thái giao dịch; O: open, C: closed, I: init, BP: by pass (ko giao dịch)") # O: open, C: closed, I: init, BP: by pass (ko giao dịch)

    max_profit = fields.FloatField(default=0.0, description="Lợi nhuận tối đa")
    max_price = fields.FloatField(null=True, description="Giá tối đa đạt được")
    current_profit = fields.FloatField(default=0.0, description="Lợi nhuận hiện tại")
    current_price = fields.FloatField(null=True, description="Giá hiện tại")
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