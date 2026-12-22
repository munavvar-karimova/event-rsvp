FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

RUN useradd --system app && mkdir /data && chown app /data
USER app

ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PORT=8000 DATABASE_PATH=/data/rsvp.db
VOLUME /data
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s CMD python -c \
  "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=2)"

CMD ["python", "-m", "rsvp"]
