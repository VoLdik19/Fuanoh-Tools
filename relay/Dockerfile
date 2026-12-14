# Fuanoh relay server (FastAPI + uvicorn). Sestavení:  docker build -t fuanoh-relay .
# Samotný kontejner poslouchá na 8765 bez šifrování – do internetu ho pouštěj jen přes Caddy (docker-compose.yml).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FUANOH_MAX_ROOMS=200 \
    FUANOH_MAX_CLIENTS=16 \
    FORWARDED_ALLOW_IPS=*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY relay.py .

# bez práv roota
RUN useradd --system --no-create-home --shell /usr/sbin/nologin fuanoh
USER fuanoh

EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=2).status == 200 else 1)"

# --proxy-headers: skutečná IP hráče od Caddy (limit pokusů o připojení na IP). FORWARDED_ALLOW_IPS=* je bezpečné jen proto,
# že port 8765 není v compose zveřejněný (dostane se k němu jen Caddy). Při ručním spuštění nastav IP svého proxy.
CMD ["sh", "-c", "exec uvicorn relay:app --host 0.0.0.0 --port 8765 --proxy-headers --forwarded-allow-ips \"$FORWARDED_ALLOW_IPS\" --ws-ping-interval 15 --ws-ping-timeout 15 --ws-max-size 67108864 --log-level warning"]
