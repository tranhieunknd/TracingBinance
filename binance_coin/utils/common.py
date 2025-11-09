


# Hàm tính toán % lợi nhuận, input là giá mua và giá hiện tại
def calculate_profit_percentage(buy_price: float, current_price: float) -> float:
    if buy_price == 0:
        return 0.0
    return ((current_price - buy_price) / buy_price) * 100.0
