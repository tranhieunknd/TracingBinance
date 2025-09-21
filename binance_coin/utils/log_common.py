# anh xạ chuoi cau hình sang cac hằng so cua thu vien
import logging
# from logging.handlers import RotatingFileHandler
from concurrent_log_handler import ConcurrentRotatingFileHandler
import os
import sys
import datetime

from binance_coin.utils.common import AsciiFilter, SignalFilter
from opentelemetry import trace
from binance_coin.config.env import EnvConfig

log_level_str = EnvConfig.LOG_LEVEL_VALUE()
log_filename = EnvConfig.LOG_FILENAME_VALUE()
# >>> THÊM TÊN FILE LOG CHO TÍN HIỆU <<<
signal_log_filename = EnvConfig.SIGNAL_LOG_FILENAME_VALUE()

LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL
}
log_level = LOG_LEVELS.get(log_level_str.upper(), logging.INFO)

# logging.basicConfig(level=log_level, format='%(asctime)s - %(levelname)s - %(message)s')
# logger = logging.getLogger(__name__)

class TraceContextFilter(logging.Filter):
    def filter(self, record):
        span = trace.get_current_span()
        ctx = span.get_span_context() if span else None
        record.trace_id = format(ctx.trace_id, '032x') if ctx and ctx.trace_id else ''
        record.span_id = format(ctx.span_id, '016x') if ctx and ctx.span_id else ''
        return True

class Milli4Formatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        ct = self.converter(record.created)
        dt = datetime.datetime.fromtimestamp(record.created)
        if datefmt:
            s = dt.strftime(datefmt)
            # Thay %f bằng 4 số đầu của microsecond (minisecond)
            if "%f" in datefmt:
                ms4 = f"{dt.microsecond:06d}"[:4]
                s = s.replace("%f", ms4)
            return s
        else:
            t = dt.strftime("%Y-%m-%d %H:%M:%S")
            ms4 = f"{dt.microsecond:06d}"[:4]
            return f"{t}.{ms4}"

def getLog(name=None):
    # --- PHẦN 2: CaU HÌNH LOGGER (Su dụng gia tri từ file config) ---
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    ascii_filter = AsciiFilter()
    trace_filter = TraceContextFilter()

    # --- Cấu hình handler chính (ghi mọi thứ vào trading_bot.log) ---
    file_handler = ConcurrentRotatingFileHandler(
        filename=log_filename,
        mode='a',
        backupCount=5,             # Số lượng file backup muốn giữ lại
        maxBytes=10 * 1024 * 1024, # Kích thước tối đa của file log (ví dụ: 10 MB)
        encoding='utf-8')
    file_handler.setLevel(log_level)
    file_handler.addFilter(ascii_filter)
    file_handler.addFilter(trace_filter)

    # --- Cấu hình handler cho console ---
    # --- FIX: Cấu hình handler cho console với flush ngay lập tức ---
    stream_handler = logging.StreamHandler(sys.stdout)  # Chỉ định rõ stdout
    stream_handler.setLevel(log_level)
    stream_handler.addFilter(trace_filter)
    # FIX: Force flush sau mỗi log message
    stream_handler.flush = lambda: sys.stdout.flush()

    # --- Cấu hình handler phu ghi lai chot (ghi mọi thứ vào trading_bot.log) ---
    # Dùng mode 'a' (append) để lưu lại lịch sử các tín hiệu qua mỗi lần chạy
    signal_file_handler = logging.FileHandler(signal_log_filename, mode='a', encoding='utf-8')
    signal_file_handler.setLevel(logging.WARNING) # Chỉ quan tâm đến level WARNING trở lên
    # >>> BƯỚC 3: GẮN BỘ LỌC TÍN HIỆU VÀO HANDLER MỚI <<<
    signal_file_handler.addFilter(SignalFilter())
    signal_file_handler.addFilter(ascii_filter) # Tùy chọn: Dùng bộ lọc ASCII cho file signal
    signal_file_handler.addFilter(trace_filter)

    formatter = Milli4Formatter('%(asctime)s - %(levelname)s - [trace_id=%(trace_id)s span_id=%(span_id)s] - %(message)s', datefmt='%Y-%m-%d %H:%M:%S.%f')
    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)
    signal_file_handler.setFormatter(formatter)
    
    # FIX: Clear handlers cũ để tránh duplicate
    if logger.handlers:
        logger.handlers.clear()
    
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    logger.addHandler(signal_file_handler)

    # FIX: Đảm bảo không bị propagate lên parent logger
    logger.propagate = False

    return logger
    
# FIX: Thêm function để force flush toàn bộ system
def flush_all_logs():
    """Force flush tất cả output buffers"""
    sys.stdout.flush()
    sys.stderr.flush()
    # Flush tất cả handlers
    for handler in logging.getLogger().handlers:
        if hasattr(handler, 'flush'):
            handler.flush()