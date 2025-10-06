from enum import Enum

class PositionState(Enum):
    """ Đang có vị thế (có coin) """
    CO_VI_THE: int = 1 # Đang có vị thế (có coin)
    KHONG_VI_THE: int = 2 # Không có vị thế (ko có coin)
    NONE: int = 3 # ko Action