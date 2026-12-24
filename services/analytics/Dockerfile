# Il contesto di build è la cartella services/, per poter includere il modulo comune.
FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv
COPY common /tmp/common
COPY analytics/requirements.txt .
RUN pip install --root-user-action=ignore "/tmp/common[queue]" -r requirements.txt && rm -rf /tmp/common
COPY analytics/app app
COPY analytics/wsgi.py .

FROM base AS test
COPY analytics/requirements-dev.txt .
RUN pip install --root-user-action=ignore -r requirements-dev.txt
COPY analytics/tests tests
USER 10001
CMD ["python", "-m", "pytest", "-p", "no:cacheprovider", "-v", "tests"]

FROM base AS runtime
USER 10001
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", \
     "--worker-tmp-dir", "/dev/shm", "--no-control-socket", "--access-logfile", "-", "wsgi:app"]
