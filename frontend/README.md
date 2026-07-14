# KOTONOHA · Frontend (React + Vite)

React-приложение, в которое перенесён исходный HTML-макет **без изменения вёрстки и стилей**
и подключён к Django-бэкенду (`../backend`).

## Что сохранено 1:1
- Те же `styles.css` и `fonts.css` + шрифты (лежат в `public/assets/`, подключены как в макете).
- Та же разметка экранов и классы (Дом, Тест, Результат, Уроки, Плеер урока, Тренажёр, Кабинет).
- SVG-графики перенесены дословно (`src/charts.js`) и рендерятся через `dangerouslySetInnerHTML`.
- Хеш-роутинг (`/#/home`, `/#/test`, …), как в исходнике (`HashRouter`).

## Что добавлено для работы с backend
- **JWT-авторизация**: экран входа/регистрации (`/#/auth`), хранение токенов, авто-`refresh`
  (`src/api.js`, `src/auth.jsx`).
- Данные вместо локальных: тест, уроки, тренажёр, профиль и прогресс приходят из REST API.
- Проверка ответов тренажёра на сервере; результат теста и статистика приходят из API.

## Структура
```
src/
├── main.jsx        # точка входа, маршруты (HashRouter)
├── api.js          # клиент REST API (JWT + refresh)
├── auth.jsx        # контекст авторизации
├── charts.js       # SVG-графики (порт макета)
├── ui.jsx          # шапка, подвал, тосты, озвучка
└── views/          # Home, Auth, Test(+Result), Lessons(+Lesson), Trainer, Profile
public/assets/      # styles.css, fonts.css, шрифты (как в макете)
```

## Запуск
```bash
cd frontend
npm install
npm run dev       # http://localhost:5173 (нужен запущенный backend на :8000)
# сборка статики:
npm run build     # → dist/
npm run preview
```

Адрес API настраивается переменной `VITE_API_BASE` (см. `.env`,
по умолчанию `http://127.0.0.1:8000/api`). Backend разрешает CORS.

## Связь с backend
Поднимите бэкенд (`../backend`, `python manage.py runserver`), затем фронтенд.
Зарегистрируйтесь на `/#/auth`, затем проходите тест, уроки и тренажёр; весь прогресс
сохраняется на сервере и виден в кабинете.
