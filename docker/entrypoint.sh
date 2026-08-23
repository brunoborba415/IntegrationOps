#!/bin/sh
set -eu

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    echo 'Aplicando migrations do banco de dados...'
    python -m alembic upgrade head
fi

exec "$@"
