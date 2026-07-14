#!/usr/bin/env bash
#
# dev.sh — запуск/остановка локальных серверов KOTONOHA
#
#   ./dev.sh start     — запустить backend (:8000) и frontend (:5173)
#   ./dev.sh stop      — остановить оба сервера
#   ./dev.sh restart   — перезапустить
#   ./dev.sh status    — показать, что запущено
#   ./dev.sh logs      — следить за логами обоих серверов (Ctrl+C для выхода)
#   ./dev.sh logs back  / logs front — лог только одного сервера
#
# Можно запускать по отдельности: ./dev.sh start back   или   start front
#
set -euo pipefail

# Корень проекта = папка, где лежит этот скрипт
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="$ROOT/.dev"
mkdir -p "$RUN_DIR"

BACK_PORT=8000
FRONT_PORT=5173

BACK_PID="$RUN_DIR/backend.pid"
FRONT_PID="$RUN_DIR/frontend.pid"
BACK_LOG="$RUN_DIR/backend.log"
FRONT_LOG="$RUN_DIR/frontend.log"

# --- цвета ---
if [ -t 1 ]; then
  G="\033[32m"; Y="\033[33m"; R="\033[31m"; C="\033[36m"; B="\033[1m"; X="\033[0m"
else
  G=""; Y=""; R=""; C=""; B=""; X=""
fi
info(){ printf "${C}▸${X} %s\n" "$1"; }
ok(){   printf "${G}✓${X} %s\n" "$1"; }
warn(){ printf "${Y}!${X} %s\n" "$1"; }
err(){  printf "${R}✗${X} %s\n" "$1" >&2; }

# Жив ли процесс по pid-файлу
is_running(){
  local f="$1"
  [ -f "$f" ] || return 1
  local pid; pid="$(cat "$f" 2>/dev/null || true)"
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}

start_backend(){
  if is_running "$BACK_PID"; then
    warn "backend уже запущен (pid $(cat "$BACK_PID")) → http://localhost:$BACK_PORT"
    return
  fi
  if [ ! -x "$ROOT/backend/.venv/bin/python" ]; then
    err "не найден backend/.venv — создай окружение: python3 -m venv backend/.venv && backend/.venv/bin/pip install -r backend/requirements.txt"
    return 1
  fi
  info "запускаю backend на :$BACK_PORT ..."
  ( cd "$ROOT/backend" && exec .venv/bin/python manage.py runserver "$BACK_PORT" ) \
    >"$BACK_LOG" 2>&1 &
  echo $! >"$BACK_PID"
  sleep 1
  if is_running "$BACK_PID"; then
    ok "backend  → http://localhost:$BACK_PORT  (pid $(cat "$BACK_PID"), лог: .dev/backend.log)"
  else
    err "backend не стартовал, смотри лог:"; tail -n 20 "$BACK_LOG" >&2 || true
    rm -f "$BACK_PID"; return 1
  fi
}

start_frontend(){
  if is_running "$FRONT_PID"; then
    warn "frontend уже запущен (pid $(cat "$FRONT_PID")) → http://localhost:$FRONT_PORT"
    return
  fi
  if [ ! -d "$ROOT/frontend/node_modules" ]; then
    info "node_modules нет — ставлю зависимости (npm install) ..."
    ( cd "$ROOT/frontend" && npm install )
  fi
  info "запускаю frontend на :$FRONT_PORT ..."
  ( cd "$ROOT/frontend" && exec npm run dev ) >"$FRONT_LOG" 2>&1 &
  echo $! >"$FRONT_PID"
  sleep 1
  if is_running "$FRONT_PID"; then
    ok "frontend → http://localhost:$FRONT_PORT  (pid $(cat "$FRONT_PID"), лог: .dev/frontend.log)"
  else
    err "frontend не стартовал, смотри лог:"; tail -n 20 "$FRONT_LOG" >&2 || true
    rm -f "$FRONT_PID"; return 1
  fi
}

# Останавливает процесс из pid-файла вместе с дочерними
stop_one(){
  local name="$1" f="$2"
  if ! is_running "$f"; then
    warn "$name не запущен"
    rm -f "$f"
    return
  fi
  local pid; pid="$(cat "$f")"
  info "останавливаю $name (pid $pid) ..."
  # гасим всю группу процессов (runserver/vite порождают дочерние)
  kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    is_running "$f" || break
    sleep 0.3
  done
  if is_running "$f"; then
    warn "$name не отвечает, убиваю принудительно"
    kill -KILL -- "-$pid" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true
  fi
  rm -f "$f"
  ok "$name остановлен"
}

port_pids(){ lsof -ti tcp:"$1" 2>/dev/null || true; }

status_one(){
  local name="$1" f="$2" port="$3"
  if is_running "$f"; then
    ok "$name: запущен (pid $(cat "$f")) → http://localhost:$port"
  else
    local p; p="$(port_pids "$port")"
    if [ -n "$p" ]; then
      warn "$name: pid-файла нет, но порт :$port занят процессом(ами): $p"
    else
      printf "${R}○${X} %s: остановлен\n" "$name"
    fi
  fi
}

case "${1:-}" in
  start)
    case "${2:-all}" in
      back|backend)  start_backend ;;
      front|frontend) start_frontend ;;
      all|"")        start_backend; start_frontend ;;
      *) err "неизвестный сервис: $2"; exit 1 ;;
    esac
    ;;
  stop)
    case "${2:-all}" in
      back|backend)  stop_one backend  "$BACK_PID" ;;
      front|frontend) stop_one frontend "$FRONT_PID" ;;
      all|"")        stop_one frontend "$FRONT_PID"; stop_one backend "$BACK_PID" ;;
      *) err "неизвестный сервис: $2"; exit 1 ;;
    esac
    ;;
  restart)
    "$0" stop "${2:-all}"
    "$0" start "${2:-all}"
    ;;
  status|st)
    status_one backend  "$BACK_PID"  "$BACK_PORT"
    status_one frontend "$FRONT_PID" "$FRONT_PORT"
    ;;
  logs|log)
    case "${2:-all}" in
      back|backend)  tail -n 50 -f "$BACK_LOG" ;;
      front|frontend) tail -n 50 -f "$FRONT_LOG" ;;
      all|"")        info "логи обоих серверов (Ctrl+C для выхода)"; tail -n 30 -f "$BACK_LOG" "$FRONT_LOG" ;;
      *) err "неизвестный сервис: $2"; exit 1 ;;
    esac
    ;;
  *)
    cat <<EOF
${B}KOTONOHA — управление локальными серверами${X}

  ${G}./dev.sh start${X}    [back|front]   запустить серверы
  ${G}./dev.sh stop${X}     [back|front]   остановить
  ${G}./dev.sh restart${X}  [back|front]   перезапустить
  ${G}./dev.sh status${X}                  что сейчас запущено
  ${G}./dev.sh logs${X}     [back|front]   смотреть логи (Ctrl+C — выход)

  backend  → http://localhost:$BACK_PORT
  frontend → http://localhost:$FRONT_PORT
EOF
    ;;
esac
