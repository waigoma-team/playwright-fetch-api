FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/app/.playwright-browsers

WORKDIR /app

COPY requirements.txt ./
COPY main.py ./

RUN python3 -m pip install -r requirements.txt && \
    playwright install --with-deps chromium && \
    useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 7998

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7998"]
