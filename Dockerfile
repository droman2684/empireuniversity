FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/droman2684/empireuniversity"
LABEL org.opencontainers.image.title="Empire MBA University"
LABEL org.opencontainers.image.description="Self-paced local MBA University with 12 courses, 72 self-contained written lectures, interactive Q&As, and randomized math exams."

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MBA_DB_PATH=/data/mba_university.db

WORKDIR /app

COPY local_mba_university/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY local_mba_university/ ./
RUN mkdir -p /data /app/static/textbooks

VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
