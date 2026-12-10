# TaskFlow API

REST API для задач команды. Данные лежат в PostgreSQL 16, схему создаёт Alembic, приложение и база запускаются одной командой Docker Compose.

Стек: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16.

## Запуск

```bash
docker compose up --build
```

После старта:

- API: http://localhost:8000
- документация: http://localhost:8000/docs
- проверка базы: http://localhost:8000/health

Контейнер API слушает `0.0.0.0:8000` и подключается к базе по имени сервиса `db`. Миграции применяются сами перед запуском Uvicorn. Данные PostgreSQL хранятся в томе `pgdata` и переживают перезапуск.

Остановка с сохранением данных:

```bash
docker compose down
```

`docker compose down -v` удаляет и том с данными.

Файл `.env` локальный и в git не входит. Шаблон переменных — `.env.example`. Без своего `.env` Compose берёт учебные значения `taskflow` / `taskflow` и базу `taskflow`.

## Переменные

| Переменная | Назначение |
|---|---|
| `POSTGRES_USER` | пользователь PostgreSQL |
| `POSTGRES_PASSWORD` | пароль PostgreSQL |
| `POSTGRES_DB` | имя базы |
| `DATABASE_URL` | строка SQLAlchemy, внутри Compose хост — `db` |
| `LOG_LEVEL` | уровень стандартного logging, по умолчанию `INFO` |

Для локального запуска без Docker укажите хост `127.0.0.1`, а не `db`:

```bash
export DATABASE_URL=postgresql+psycopg2://taskflow:taskflow@127.0.0.1:5432/taskflow
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Модель

Пять таблиц: `users`, `projects`, `labels`, `tasks`, `comments`.

- Роль пользователя: `operator` (по умолчанию) или `admin`.
- Статус задачи: `open` (по умолчанию), `in_progress`, `done`.
- Приоритет: `low`, `medium` (по умолчанию), `high`.
- Цвет метки: `#RRGGBB`, по умолчанию `#6b7280`.
- `created_at` и `updated_at` заполняет база. `updated_at` обновляет триггер при `UPDATE`.

При удалении проекта удаляются его задачи и комментарии к ним. При удалении исполнителя или метки поле задачи становится `NULL`. Пользователя, у которого есть комментарии, удалить нельзя.

## API

Для `users`, `projects`, `labels`, `tasks` и `comments`:

| Метод | URL | Код |
|---|---|---|
| `GET` | `/v1/{resource}` | 200 |
| `GET` | `/v1/{resource}/{id}` | 200 |
| `POST` | `/v1/{resource}` | 201 |
| `PATCH` | `/v1/{resource}/{id}` | 200 |
| `DELETE` | `/v1/{resource}/{id}` | 204 |

Дополнительно:

- `GET /health` — `200`, только если база отвечает;
- `GET /v1/tasks?project_id=1&status=open`;
- `GET /v1/comments?task_id=1`;
- `GET /docs`.

`404` — записи нет, `422` — неверное тело или query, `409` — дубликат уникального поля или чужой внешний ключ. Клиент не задаёт `id`, `created_at` и `updated_at`.

## Примеры

Создать пользователя:

```bash
curl -s -X POST http://localhost:8000/v1/users \
  -H 'Content-Type: application/json' \
  -d '{"email":"ada@example.com","display_name":"Ada"}'
```

Создать проект:

```bash
curl -s -X POST http://localhost:8000/v1/projects \
  -H 'Content-Type: application/json' \
  -d '{"name":"Отчёт","description":"Квартальный отчёт"}'
```

Открытые задачи проекта:

```bash
curl -s 'http://localhost:8000/v1/tasks?project_id=1&status=open'
```

Проверка базы:

```bash
curl -s http://localhost:8000/health
```

## Тесты

Нужны Python 3.12 и PostgreSQL 16. В начале pytest схема накатывается, откатывается до нуля и накатывается снова. Между тестами таблицы очищаются.

```bash
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg2://taskflow:taskflow@127.0.0.1:5432/taskflow
pytest
```

Покрыты `/health`, коды CRUD, `404`, `409` на уникальности и внешних ключах, `422`, оба фильтра, каскад при удалении проекта, обнуление `assignee_id` и `label_id`, отказ удалить пользователя с комментариями.

## Логирование

Журнал пишет стандартная библиотека `logging`. Уровень берётся из `LOG_LEVEL`, по умолчанию `INFO`. Допустимые значения: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`.

| Уровень | Когда пишется |
|---|---|
| `DEBUG` | на запрос открывается сессия базы |
| `INFO` | успешный `/health` и успешная запись |
| `WARNING` | записи нет, ответ `404` |
| `ERROR` | конфликт уникальности или внешнего ключа, ответ `409` |
| `CRITICAL` | `/health` не достучался до базы, ответ `503` |

При `INFO` строки `DEBUG` не попадают в вывод. Чтобы увидеть их, задайте `LOG_LEVEL=DEBUG`.

## CI

`.github/workflows/ci.yml` запускается на push и pull request и состоит ровно из трёх job:

1. проверка стиля — `ruff format --check`;
2. анализатор кода — `ruff check`;
3. тесты — `pytest` с сервисом PostgreSQL 16.

## Миграции

Схема меняется только Alembic. `Base.metadata.create_all()` не используется.

```bash
alembic upgrade head
alembic downgrade base
alembic upgrade head
```

В контейнере то же самое выполняет `docker compose exec api alembic ...`.
