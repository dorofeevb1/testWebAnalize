# Web Audit

[![CI](https://github.com/dorofeevb1/testWebAnalize/actions/workflows/ci.yml/badge.svg)](https://github.com/dorofeevb1/testWebAnalize/actions/workflows/ci.yml)

Сервис аудита веб-страниц: отправляет URL в очередь, загружает страницу и возвращает список замечаний по HTTP-статусу и базовым SEO-тегам.

- **Backend:** Django 5 + PostgreSQL + Redis (очередь на `rpush`/`blpop`), HTTP-клиент `httpx`
- **Frontend:** React 19 + TypeScript + Vite + TanStack Query + Zod
- **Тесты:** `unittest` / Django test runner (см. `backend/audits/tests.py`)

## Как работает

1. `POST /api/audits` с телом `{"url": "https://example.com"}` — создаётся запись `Audit` со статусом `queued`, задача кладётся в Redis-список `audit_jobs`, ответ `202 {"id": ..., "status": "queued"}`.
2. Воркер `backend/worker.py` разбирает очередь: загружает страницу (`audits/analyzer.py`), прогоняет правила (`audits/rules.py`) и сохраняет результат.
3. `GET /api/audits/<uuid>` возвращает статус и найденные проблемы.

Правила (`audits/rules.py`):

| Правило | Уровень | Что проверяет |
| --- | --- | --- |
| `http-status` | error | страница отвечает HTTP ≥ 400 |
| `page-title` | warning | нет `<title>` |
| `page-title-length` | warning | `<title>` короче 10 или длиннее 60 символов |
| `meta-description` | warning | нет `meta[name=description]` |
| `viewport` | warning | нет `meta[name=viewport]` |
| `canonical` | warning | нет `link[rel=canonical]` |

## Быстрый старт

Нужны PostgreSQL и Redis (локально или в Docker). Пример:

```bash
docker run -d --name audit-pg -e POSTGRES_DB=web_audit -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:16
docker run -d --name audit-redis -p 6379:6379 redis:7
```

Backend:

```bash
cd backend
python -m venv .venv && .venv\Scripts\activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                            # Linux/macOS: cp .env.example .env
python manage.py migrate
python manage.py runserver 3000
python worker.py                                  # в отдельном терминале
```

Frontend:

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173, /api проксируется на http://127.0.0.1:3000
```

## API

`POST /api/audits`

```json
{ "url": "https://example.com" }
```

`GET /api/audits/<uuid>`

```json
{
  "id": "…",
  "targetUrl": "https://example.com",
  "status": "completed",
  "httpStatus": 200,
  "responseTimeMs": 143,
  "contentType": "text/html; charset=utf-8",
  "pageTitle": "Example Domain",
  "issues": [
    { "rule": "meta-description", "severity": "warning", "title": "…", "message": "…" }
  ]
}
```

Статусы: `queued` → `running` → `completed` / `failed`.

## Переменные окружения

`backend/.env` (шаблон — `backend/.env.example`):

| Переменная | Пример |
| --- | --- |
| `POSTGRES_DB` | `web_audit` |
| `POSTGRES_USER` | `postgres` |
| `POSTGRES_PASSWORD` | `postgres` |
| `POSTGRES_HOST` | `127.0.0.1` |
| `POSTGRES_PORT` | `5432` |
| `REDIS_URL` | `redis://127.0.0.1:6379/0` |

## Структура

```
backend/
  config/            # Django settings/urls
  audits/
    analyzer.py      # загрузка страницы и извлечение title/meta
    rules.py         # правила проверки (чистые функции)
    queue.py         # Redis-очередь
    views.py         # REST-эндпоинты
    models.py        # модель Audit
  worker.py          # обработчик очереди
frontend/
  src/pages/         # HomePage, AuditPage
  src/components/    # форма аудита
  src/api/audits.ts  # API-клиент + Zod-схемы
```

## License

MIT — см. [LICENSE](LICENSE).
