# Optional BuildKit named context for sites with a reviewed Linux wheel mirror.
FROM scratch AS wheelhouse
COPY requirements.txt /

FROM python:3.11-slim AS packages
WORKDIR /build
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    --mount=type=bind,from=wheelhouse,target=/wheels \
    if ls /wheels/*.whl >/dev/null 2>&1; then export PIP_NO_INDEX=1 PIP_FIND_LINKS=/wheels; fi && \
    python -m venv /opt/venv && grep -v '^pytest' requirements.txt > runtime.txt && \
    /opt/venv/bin/pip install --timeout 120 --retries 6 --disable-pip-version-check --upgrade 'pip>=25.2,<27' && \
    /opt/venv/bin/pip install --timeout 120 --retries 6 --resume-retries 8 --disable-pip-version-check --no-compile -r runtime.txt

FROM python:3.11-slim AS runtime
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && addgroup --system appgroup && adduser --system --ingroup appgroup appuser
COPY --from=packages /opt/venv /opt/venv

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

RUN mkdir -p /app/storage/private /app/storage/tmp && chown -R appuser:appgroup /app/storage

USER appuser
EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --no-access-log --host 0.0.0.0 --port ${PORT:-8000}"]
