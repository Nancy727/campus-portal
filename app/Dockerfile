# Multi-stage build: dependencies are built in the first stage, and the final
# image is a slim, non-root runtime. Smaller image = fewer CVEs for Trivy.
FROM python:3.12-slim AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
# Security patch (found by the Trivy gate): streamlit 1.46 pins pillow<12, but pillow 11.x has
# CRITICAL CVEs fixed in 13.0.0. Swap it in place; streamlit only uses basic PIL APIs.
RUN rm -rf /install/lib/python3.12/site-packages/PIL /install/lib/python3.12/site-packages/pillow-*.dist-info \
 && pip install --no-cache-dir --no-deps --prefix=/install "pillow==13.0.0"
COPY . /src
RUN python -m compileall -q /src

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
RUN useradd --system --uid 10001 --create-home app
WORKDIR /app
COPY --from=build /install /usr/local
COPY --chown=app:app . .
USER app
EXPOSE 8501 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=25s --retries=3 \
    CMD ["python", "-m", "core.healthcheck"]
CMD ["streamlit", "run", "main.py"]
