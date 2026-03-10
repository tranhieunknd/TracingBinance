import asyncio
from datetime import datetime

import binance_coin.db as db
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from prometheus_client import Counter, Gauge, start_http_server


BOT_RUNS = Counter("bot_runs_total", "So lan bot duoc khoi dong")
BOT_ERRORS = Counter("bot_errors_total", "So loi khoi tao bot")
BOT_STATUS = Gauge("bot_status", "Trang thai bot (1=running, 0=stopped)")

trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

_metrics_started = False


def ensure_metrics_server(port: int = 8000) -> None:
    global _metrics_started
    if _metrics_started:
        return
    start_http_server(port)
    _metrics_started = True


async def main() -> int:
    ensure_metrics_server()
    BOT_RUNS.inc()
    BOT_STATUS.set(1)

    with tracer.start_as_current_span("main"):
        scheduler = None
        try:
            await db.init_db()
            scheduler = await init_scheduler()
            while True:
                await asyncio.sleep(100)
        except Exception as exc:
            print(f"Khoi tao bot that bai: {exc}")
            BOT_ERRORS.inc()
            BOT_STATUS.set(0)
            return 1
        finally:
            if scheduler is not None:
                scheduler.shutdown(wait=False)
            BOT_STATUS.set(0)

    return 0


async def init_scheduler():
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from binance_coin.jobs.scan_coin_job import scan_coin_job

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        scan_coin_job,
        "interval",
        [],
        seconds=30,
        id="scan_coin_job",
        next_run_time=datetime.now(),
        max_instances=1,
        replace_existing=True,
    )
    scheduler.start()
    print("Scheduler started with scan_coin_job running every 30 seconds.")
    return scheduler


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))