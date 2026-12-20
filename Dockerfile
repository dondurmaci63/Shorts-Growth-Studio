# SG Studio headless (autopilot + web panel). The video engine runs in its own container (docker-compose.yml).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
# The window libraries are not needed without a screen.
RUN grep -viE "customtkinter|pystray" requirements.txt > req-headless.txt \
    && pip install --no-cache-dir -r req-headless.txt
COPY . .
ENV SHORTSBOT_HOME=/data SGS_DOCKER=1 PYTHONUNBUFFERED=1
VOLUME ["/data"]
EXPOSE 8765
HEALTHCHECK --interval=5m --timeout=20s CMD python cli.py check || exit 1
CMD ["python", "cli.py", "run"]
