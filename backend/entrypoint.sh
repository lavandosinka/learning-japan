#!/usr/bin/env bash
# Стартовый сценарий web-контейнера: ждём БД → миграции → статика →
# (опц.) наполнение курсом → (опц.) суперпользователь → запуск gunicorn.
set -euo pipefail

echo "[entrypoint] Ждём базу данных..."
until python manage.py showmigrations >/dev/null 2>&1; do
  echo "[entrypoint]   БД ещё недоступна, повтор через 2с..."
  sleep 2
done

echo "[entrypoint] Применяем миграции..."
python manage.py migrate --noinput

echo "[entrypoint] Собираем статику (admin/jazzmin) в STATIC_ROOT..."
python manage.py collectstatic --noinput

if [ "${SEED_CONTENT:-0}" = "1" ]; then
  echo "[entrypoint] Наполнение курсом (seed_content, идемпотентно)..."
  python manage.py seed_content
fi

if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  echo "[entrypoint] Проверяем/создаём суперпользователя..."
  python manage.py createsuperuser --noinput 2>/dev/null \
    && echo "[entrypoint]   Суперпользователь создан." \
    || echo "[entrypoint]   Суперпользователь уже существует — пропуск."
fi

echo "[entrypoint] Запуск gunicorn на 0.0.0.0:8000..."
exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-3}" \
  --access-logfile - \
  --error-logfile -
