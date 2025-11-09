import asyncio
from datetime import datetime
import sys
from binance_coin.services.trading_bot import TradingBot
import binance_coin.db as db

# Thêm Prometheus metrics
from prometheus_client import start_http_server, Counter, Gauge
# Thêm OpenTelemetry tracing
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

# Khởi tạo metric Prometheus
BOT_RUNS = Counter('bot_runs_total', 'Số lần bot được khởi động')
BOT_ERRORS = Counter('bot_errors_total', 'Số lỗi khởi tạo bot')
BOT_STATUS = Gauge('bot_status', 'Trạng thái bot (1=running, 0=stopped)')

# Khởi động HTTP server để expose metrics
start_http_server(8000)  # Metrics sẽ có tại http://localhost:8000/metrics

# Khởi tạo tracing provider
trace.set_tracer_provider(TracerProvider())
# otlp_exporter = OTLPSpanExporter()
# span_processor = BatchSpanProcessor(otlp_exporter)
# trace.get_tracer_provider().add_span_processor(span_processor)
tracer = trace.get_tracer(__name__)

async def main():
    """
    Entry point chính
    """
    # Start Prometheus metrics server trên port 8000
    # start_http_server(8000)
    BOT_RUNS.inc()
    BOT_STATUS.set(1)
    with tracer.start_as_current_span("main"):  # Bắt đầu trace cho main
        try:
            await db.init_db()
            await init_scheduler()
            try:
                while True:
                    await asyncio.sleep(100)
            except KeyboardInterrupt:
                print("Shutting down...")
        except Exception as e:
            print(f"❌ Lỗi khởi tạo bot: {e}")
            BOT_ERRORS.inc()
            BOT_STATUS.set(0)
            return 1
        BOT_STATUS.set(0)
    await asyncio.Event().wait()  # Chờ mãi mãi

async def init_scheduler():
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from binance_coin.jobs.scan_coin_job import scan_coin_job
   
    scheduler = AsyncIOScheduler()
    # Chạy job scan_coin_job mỗi 30 giây
    scheduler.add_job(scan_coin_job, 'interval', [], seconds=30, id='scan_coin_job', next_run_time=datetime.now(), max_instances=5, replace_existing=True)
    scheduler.start()
    print("✅ Scheduler started with scan_coin_job running every 30 seconds.")

if __name__ == '__main__':
    exit_code = asyncio.run(main())
    # sys.exit(exit_code)