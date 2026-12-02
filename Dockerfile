FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DOWNLOAD_ROOT=/tmp/baixador-mp3

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl ffmpeg unzip \
    && curl -fsSL https://deno.land/install.sh -o /tmp/deno-install.sh \
    && DENO_INSTALL=/usr/local sh /tmp/deno-install.sh \
    && deno --version \
    && rm /tmp/deno-install.sh \
    && apt-get purge -y --auto-remove curl unzip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY backend/app.py /app/app.py
COPY backend/installers/ /app/installers/
RUN if [ "$(wc -c < /app/installers/BaixadorMP3-Setup.exe)" -le 1000000 ] \
    || [ "$(head -c 2 /app/installers/BaixadorMP3-Setup.exe)" != "MZ" ] \
    || [ "$(wc -c < /app/installers/BaixadorMP3.apk)" -le 1000000 ] \
    || [ "$(head -c 2 /app/installers/BaixadorMP3.apk)" != "PK" ]; then \
    echo "Installer files are missing or Git LFS pointers were not hydrated"; \
    exit 1; \
    fi

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips=\"${TRUSTED_PROXY_ALLOWLIST:-127.0.0.1}\""]
