# Molecular Search API

Pet-проект для хранения молекул и поиска по субструктуре. Молекулы задаются строками SMILES. RDKit сравнивает их структуры, поэтому бензольное кольцо `c1ccccc1` находится и в бензоле, и в толуоле `Cc1ccccc1`.

FastAPI отвечает за API, PostgreSQL хранит молекулы, Redis используется для кеша и фоновых задач Celery. Веб-интерфейс написан на HTML, CSS и JavaScript.

## Запуск с Docker Compose

```bash
docker compose up --build -d
```

При запуске контейнер API применяет миграции Alembic. Интерфейс откроется на [localhost](http://localhost), документация API откроется на [localhost/docs](http://localhost/docs), мониторинг задач Flower откроется на [localhost:5555](http://localhost:5555).

В интерфейсе можно добавить толуол со строкой SMILES `Cc1ccccc1`, затем найти его по субструктуре `c1ccccc1`. Тот же поиск можно запустить в фоновой вкладке. Для загрузки набора примеров после установки зависимостей запустите `python add_molecules.py`. Каждый запуск скрипта добавляет новые записи.

Compose использует параметры локальной базы по умолчанию. При необходимости их можно задать в `.env` по примеру из [`.env.example`](.env.example). Проброшенные порты доступны на localhost.

## Запуск API без Docker

Для локального запуска понадобится Python 3.11. Команды выполняются из корня проекта.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m alembic upgrade head
python run.py
```

По умолчанию используется файл SQLite `chem_database.db`. Переменная `DATABASE_URL` в `.env` позволяет выбрать другую базу. Документация и обычный поиск доступны на [localhost:8000/docs](http://localhost:8000/docs). Для фонового поиска нужны Redis и отдельный воркер Celery.

```bash
celery -A src.celery_app worker --loglevel=info -Q search,default
```

## Где что лежит

- `src/main.py` — проверка SMILES и поиск с RDKit.
- `src/api/` — маршруты FastAPI, схемы ответов и запросы к базе.
- `src/celery_tasks.py` — фоновый поиск.
- `alembic/versions/` — миграции базы данных.
- `static/` — веб-интерфейс.

Тесты запускаются командой `python -m pytest`. Они используют временную SQLite и запускаются без PostgreSQL и Redis. Для диагностики работающего Docker Compose можно запустить `python test_connection.py`.
