"""Container health check used by Docker, the blue-green deploy script and self-healing.

Healthy = Streamlit is serving AND Postgres answers. Redis is optional (the app falls back to Postgres).
Run: python -m core.healthcheck   (exit code 0 = healthy)
"""
import sys
import urllib.request

from core import db


def main():
    try:
        with urllib.request.urlopen("http://localhost:8501/_stcore/health", timeout=3) as r:
            if r.status != 200:
                raise RuntimeError(f"streamlit status {r.status}")
        db.ping()
    except Exception as e:
        print(f"UNHEALTHY: {e}")
        sys.exit(1)
    print("HEALTHY")


if __name__ == "__main__":
    main()
