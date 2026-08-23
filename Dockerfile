FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system integrationops \
    && useradd --system --gid integrationops --home-dir /app integrationops

COPY requirements.txt ./
RUN python -m pip install --no-compile -r requirements.txt

COPY --chown=integrationops:integrationops app ./app
COPY --chown=integrationops:integrationops dashboard ./dashboard
COPY --chown=integrationops:integrationops migrations ./migrations
COPY --chown=integrationops:integrationops monitor ./monitor
COPY --chown=integrationops:integrationops simulator ./simulator
COPY --chown=integrationops:integrationops alembic.ini ./

COPY docker/entrypoint.sh /usr/local/bin/integrationops-entrypoint
RUN sed -i 's/\r$//' /usr/local/bin/integrationops-entrypoint \
    && chmod 755 /usr/local/bin/integrationops-entrypoint

USER integrationops

EXPOSE 8000

ENTRYPOINT ["integrationops-entrypoint"]
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
