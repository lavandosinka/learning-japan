# ことのは · KOTONOHA

**Веб-платформа для изучения японского языка с нуля, на русском.**
Full-stack: React-фронтенд, Django-бэкенд с REST API и CMS, деплой через Docker.

> «言葉は心の道 — Слова — это дорога к сердцу.»

---

## Стек

- **Frontend** — React 18 + Vite, роутинг на `HashRouter`, авторизация по JWT. Весь дизайн и графики свои, без UI-библиотек.
- **Backend** — Django 4.2 LTS + DRF, аутентификация на SimpleJWT, админка-CMS на django-jazzmin.
- **База** — SQLite для локальной разработки, PostgreSQL в проде.
- **Деплой** — docker compose: PostgreSQL + gunicorn + Caddy (авто-TLS и reverse-proxy).

---

## Локальный запуск

Нужны Python 3.9+ и Node 18+. Проще всего через скрипт-обёртку:

```bash
./dev.sh start      # поднимает backend (:8000) и frontend (:5173)
./dev.sh status     # что сейчас запущено
./dev.sh logs       # логи обоих серверов
./dev.sh stop       # остановить
```

Либо вручную, в двух терминалах:

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_content          # наполнить курсом (духи, 16 уроков, тест, тренажёр)
python manage.py runserver             # API: /api/  ·  CMS: /admin/

# frontend (второй терминал)
cd frontend
npm install
npm run dev                            # http://localhost:5173
```

Фронтенд берёт адрес API из `frontend/.env` (`VITE_API_BASE`, по умолчанию `http://127.0.0.1:8000/api`).
Демо-суперпользователь в свежей БД после `seed_content` — `admin` / `admin12345` (для локальной работы).

```bash
cd backend && python manage.py test    # 20 автотестов
```

---

## Прод-деплой (Docker)

Прод собирается одним `docker compose` из трёх контейнеров:

| Сервис | Роль |
|--------|------|
| **db** | PostgreSQL 16, данные в именованном volume `pgdata` |
| **web** | Django под gunicorn (`config.wsgi`) |
| **caddy** | авто-TLS (Let's Encrypt), reverse-proxy, отдача фронта, статики и media |

Caddy разводит запросы так: `/api` и `/admin` идут на gunicorn; `/static` и `/media` отдаются из общего
volume (туда же пишет `collectstatic`, включая стили jazzmin); всё остальное — собранный SPA. Фронтенд
собирается **внутри Docker** (Node на сервере не нужен), адрес API вшивается в бандл на этапе сборки
через build-arg `VITE_API_BASE`.

Что нужно на сервере: Docker с compose-plugin, домен с A-записью на IP, открытые порты 80 и 443.

```bash
git clone https://github.com/lavandosinka/learning-japan.git
cd learning-japan
cp .env.prod .env          # заполнить реальными значениями (домен, секреты, пароли)
docker compose up -d --build
docker compose ps          # дождаться статуса healthy
```

Секреты живут только в `.env` на сервере — этот файл в репозиторий не попадает. В репозитории лежит
пустой шаблон `.env.prod`; заполнять его реальными значениями не нужно, копируйте в `.env` и правьте там.
На первом старте контейнер `web` сам применяет миграции, собирает статику, наполняет БД курсом
(`SEED_CONTENT=1`) и создаёт суперпользователя из `DJANGO_SUPERUSER_*`.
Обновление после изменений: `git pull && docker compose up -d --build`.

---

## Возможности

| Экран | Что делает |
|-------|------------|
| **Дом** | Философия продукта, «путь обучения», вход в тест |
| **Тест** | Вводный тест, по ответам определяются дух-проводник и профиль навыков |
| **Уроки** | Курс с нуля: 16 уроков (хирагана → катакана → лексика → грамматика), карточки, проверка, начисление XP |
| **Тренажёр** | Случайные задания со всех тем, серия, точность, рекорд |
| **Кабинет** | XP, серия, графики (радар навыков, кольцо прогресса, активность за неделю, освоено каны), лента активности, сброс прогресса |

Прогресс и достижения хранятся на сервере и привязаны к аккаунту студента.

### Духи-проводники (классификатор уровня)

Воробей 雀 → Лиса 狐 → Журавль 鶴 → Тигр 虎 → Дракон 龍 — чем выше балл на тесте, тем сильнее дух.

---

## Структура проекта

```
learning-japan/
├── frontend/               # React + Vite (SPA)
│   ├── index.html
│   ├── src/
│   │   ├── main.jsx        # точка входа, роутинг
│   │   ├── api.js          # клиент REST API + JWT
│   │   ├── auth.jsx        # состояние авторизации
│   │   ├── charts.js       # графики на чистом SVG
│   │   ├── ui.jsx          # переиспользуемые компоненты
│   │   └── views/          # экраны: Home, Auth, Test, Lessons, Trainer, Profile
│   └── public/assets/      # дизайн-система (css) и вшитые шрифты (woff2)
├── backend/                # Django + DRF
│   ├── config/             # settings, urls, wsgi, jazzmin
│   ├── accounts/           # кастомный User, регистрация/логин (JWT)
│   ├── content/            # духи, уроки, вопросы, тесты, достижения
│   ├── progress/           # прогресс, результаты теста, активность
│   │   └── management/commands/seed_content.py
│   ├── Dockerfile          # образ web (gunicorn)
│   ├── entrypoint.sh       # migrate → collectstatic → seed → суперюзер → gunicorn
│   └── requirements.txt
├── deploy/caddy/           # Dockerfile (сборка фронта) + Caddyfile (TLS/proxy/static)
├── docker-compose.yml      # прод-стек: Postgres + web + Caddy
├── .env.prod               # шаблон прод-переменных (без секретов)
├── dev.sh                  # запуск/остановка локальных серверов
└── docs/                   # аналитика и проектная документация
    ├── 01-business-requirements.md
    ├── 02-system-requirements.md
    ├── 03-design-concept.md
    ├── 04-backend-requirements.md
    ├── 05-data-model-erd.md
    └── 06-api-contracts.md
```

---

## Дизайн

Эстетика традиционной Японии: бумага _washi_, тушь _sumi-e_, красная печать _hanko_, орнамент волн
_seigaiha_, кольцо _ensō_. Палитра — вермильон 朱, индиго 藍, матча 抹茶, золото 金. Графики нарисованы
вручную на SVG в том же стиле, без сторонних библиотек.

Шрифты: заголовки — _Cormorant_, текст — _Golos Text_, японские глифы — минчо. Все шрифты вшиты
локально (`frontend/public/assets/fonts/`), поэтому кириллица выглядит одинаково на любой машине.
Вёрстка адаптивная от 360px до десктопа, учитывается `prefers-reduced-motion`.

---

## Документация

В папке [`docs/`](docs/) — бизнес- и системные требования, дизайн-концепция, модель данных с ER-диаграммой
и контракт REST API. Контракт API совпадает со структурами фронтенда, так что UI подключается к серверу
без переделок.

_© 2026 · KOTONOHA_
