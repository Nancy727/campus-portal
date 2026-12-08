# Multi-stage build: dependencies are built in the first stage, and the final
# image is a slim, non-root runtime. Smaller image = fewer CVEs for Trivy.
FROM python:3.12-slim AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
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
