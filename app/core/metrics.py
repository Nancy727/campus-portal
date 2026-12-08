"""Prometheus metrics. Streamlit has no /metrics route, so we expose them on a side port (8000)."""
import os

from prometheus_client import Counter, Gauge, Histogram, start_http_server

LOOKUPS = Counter(
    "campus_result_lookups_total", "Result lookups", ["outcome", "source"])
LOOKUP_SECONDS = Histogram(
    "campus_result_lookup_seconds", "Time to fetch a result", ["source"],
    buckets=(0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5))
ORDERS = Counter("campus_orders_placed_total", "Canteen orders placed")
ORDER_VALUE = Counter("campus_order_value_rupees_total", "Total value of canteen orders (Rs)")
ADMIN_ACTIONS = Counter("campus_admin_actions_total", "Admin actions", ["action"])
INFO = Gauge("campus_app_info", "Running app build", ["color", "version"])


def start():
    try:
        start_http_server(int(os.getenv("METRICS_PORT", "8000")))
    except OSError:
        pass  # already started in this process
    INFO.labels(os.getenv("APP_COLOR", "local"), os.getenv("APP_VERSION", "dev")).set(1)
