#!/bin/sh
set -eu

echo "применяем миграции базы данных"
docker compose exec -T backend alembic upgrade head
