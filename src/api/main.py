import logging
import time
from datetime import datetime

from celery.result import AsyncResult
from fastapi import Depends, FastAPI, HTTPException, Query, status
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.api.database import DatabaseManager, find_molecules
from src.api.models import MoleculeCreate, MoleculeResponse, MoleculesList, SearchRequest
from src.celery_app import celery_app
from src.celery_tasks import substructure_search_task, test_task
from src.config import settings
from src.db.session import get_db
from src.main import validate_smiles
from src.redis_cache import cache

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="хранение и субструктурный поиск молекул",
    version=settings.VERSION,
)


@app.get("/")
def root():
    return {
        "message": "добро пожаловать в Molecular Search API!",
        "version": settings.VERSION,
        "documentation": "/docs",
        "health_check": "/health",
        "endpoints": {
            "api_docs": "/docs",
            "health": "/health",
            "search": "/search",
            "molecules": "/molecules/",
            "cache_stats": "/cache/stats",
            "async_tasks": "/tasks/search/async",
        },
    }


@app.post(
    "/molecules/",
    response_model=MoleculeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="добавить молекулу",
)
def create_molecule(molecule: MoleculeCreate, db: Session = Depends(get_db)):
    row = DatabaseManager(db).create_molecule(molecule)
    cache.invalidate_search()
    return row


@app.get("/molecules/{molecule_id}", response_model=MoleculeResponse, summary="получить молекулу")
def read_molecule(molecule_id: int, db: Session = Depends(get_db)):
    row = DatabaseManager(db).get_molecule_by_id(molecule_id)
    if row is None:
        raise HTTPException(404, f"молекула с id={molecule_id} не найдена")
    return row


@app.put("/molecules/{molecule_id}", response_model=MoleculeResponse, summary="обновить молекулу")
def update_molecule(molecule_id: int, molecule: MoleculeCreate, db: Session = Depends(get_db)):
    row = DatabaseManager(db).update_molecule(molecule_id, molecule)
    if row is None:
        raise HTTPException(404, f"молекула с id={molecule_id} не найдена")
    cache.invalidate_search()
    return row


@app.delete("/molecules/{molecule_id}", summary="удалить молекулу")
def delete_molecule(molecule_id: int, db: Session = Depends(get_db)):
    if not DatabaseManager(db).delete_molecule(molecule_id):
        raise HTTPException(404, f"молекула с id={molecule_id} не найдена")
    cache.invalidate_search()
    return {"message": f"молекула с id={molecule_id} удалена"}


@app.get("/molecules/", response_model=MoleculesList, summary="получить список молекул")
def list_molecules(
    page: int = Query(1, ge=1, description="номер страницы"),
    page_size: int = Query(10, ge=1, le=100, description="размер страницы"),
    search: str | None = Query(None, description="поиск по названию или SMILES"),
    db: Session = Depends(get_db),
):
    manager = DatabaseManager(db)
    skip = (page - 1) * page_size
    molecules = manager.get_all_molecules(skip, page_size, search)
    total = manager.count_molecules(search)
    total_pages = (total + page_size - 1) // page_size

    return {
        "molecules": molecules,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@app.post("/search/", summary="найти молекулы по субструктуре")
def search_substructure(request: SearchRequest, db: Session = Depends(get_db)):
    substructure = request.substructure
    key = cache.search_key(substructure)
    if key is not None:
        cached = cache.get(key)
        if cached is not None:
            return {**cached, "cached": True}

    try:
        molecules = DatabaseManager(db).get_all_molecules(limit=None)
        results = find_molecules(molecules, substructure)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error

    result = {
        "substructure": substructure,
        "found_count": len(results),
        "results": results,
        "search_type": "real",
    }
    if key is not None:
        cache.set(key, result, settings.REDIS_TTL)
    return {**result, "cached": False}


@app.post("/tasks/search/async", summary="запустить поиск в фоне")
def start_async_search(request: SearchRequest):
    if not validate_smiles(request.substructure):
        raise HTTPException(422, f"некорректный SMILES субструктуры: {request.substructure}")

    try:
        task = substructure_search_task.delay(request.substructure)
    except Exception as error:
        logger.exception("ошибка запуска асинхронного поиска")
        raise HTTPException(500, "не удалось запустить поиск в фоне") from error

    return {
        "message": "поиск запущен в фоновом режиме",
        "task_id": task.id,
        "status": "PENDING",
        "check_status_url": f"/tasks/{task.id}/status",
        "get_results_url": f"/tasks/{task.id}/result",
    }


@app.get("/tasks/{task_id}/status", summary="проверить статус задачи")
def get_task_status(task_id: str):
    try:
        task = AsyncResult(task_id, app=celery_app)
        task_status = task.status
        response = {"task_id": task_id, "status": task_status}

        if task_status == "PROGRESS":
            progress = dict(task.info or {})
            message = progress.pop("status", None)  # метаданные от старых задач
            if message:
                progress["message"] = message
            response.update(progress)
        elif task_status == "SUCCESS":
            response.update(ready=True, result_available=True)
        elif task_status == "FAILURE":
            response["error"] = "задача завершилась с ошибкой"

        return response
    except Exception as error:
        logger.exception("ошибка получения статуса задачи %s", task_id)
        raise HTTPException(500, "не удалось получить статус задачи") from error


@app.get("/tasks/{task_id}/result", summary="получить результат задачи")
def get_task_result(task_id: str):
    try:
        task = AsyncResult(task_id, app=celery_app)
        task_status = task.status
        if task_status == "SUCCESS":
            return {"task_id": task_id, "status": task_status, "result": task.result}
    except Exception as error:
        logger.exception("ошибка получения результата задачи %s", task_id)
        raise HTTPException(500, "не удалось получить результат задачи") from error

    raise HTTPException(400, {
        "message": "задача ещё не завершена",
        "task_id": task_id,
        "status": task_status,
        "check_status": f"/tasks/{task_id}/status",
    })


@app.post("/tasks/test", summary="запустить тестовую задачу")
def start_test_task(duration: int = Query(5, ge=1, le=60)):
    try:
        task = test_task.delay(duration)
    except Exception as error:
        logger.exception("ошибка запуска тестовой задачи")
        raise HTTPException(500, "не удалось запустить тестовую задачу") from error

    return {
        "message": f"тестовая задача запущена на {duration} секунд",
        "task_id": task.id,
        "status": "PENDING",
        "check_status_url": f"/tasks/{task.id}/status",
    }


@app.get("/tasks", summary="открыть список задач")
def list_tasks(limit: int = Query(10, ge=1, le=100)):
    return {
        "message": "список задач пока недоступен",
        "note": "для просмотра задач используйте Flower на порту 5555",
        "flower_url": "http://localhost:5555",
    }


@app.get("/health", summary="проверить состояние сервисов")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except SQLAlchemyError:
        logger.exception("база данных недоступна")
        db_status = "disconnected"

    redis_status = "connected" if cache.health_check() else "disconnected"
    celery_status = "disconnected"
    if redis_status == "connected" or settings.CELERY_BROKER_URL != settings.REDIS_URL:
        try:
            replies = celery_app.control.ping(timeout=1)
            celery_status = "connected" if replies else "no_response"
        except Exception:
            logger.exception("не удалось проверить состояние Celery")

    services = {"database": db_status, "redis": redis_status, "celery": celery_status}
    healthy = all(value == "connected" for value in services.values())
    return {
        "status": "healthy" if healthy else "unhealthy",
        "services": services,
        "version": settings.VERSION,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/cache/stats", summary="получить статистику кеша")
def get_cache_stats():
    try:
        info = cache.client.info()
        keys_count = cache.client.dbsize()
    except RedisError as error:
        raise HTTPException(503, "Redis недоступен") from error

    hits = info.get("keyspace_hits", 0)
    misses = info.get("keyspace_misses", 0)
    return {
        "connected": True,
        "keys_count": keys_count,
        "used_memory": info.get("used_memory_human", "N/A"),
        "hits": hits,
        "misses": misses,
        "hit_rate": hits / max(hits + misses, 1),
    }


@app.delete("/cache/clear", summary="очистить кеш приложения")
def clear_cache():
    if not cache.invalidate_search() or not cache.clear("search:*", "cache:test:*"):
        raise HTTPException(503, "не удалось очистить кеш")
    return {"message": "кеш очищен"}


@app.delete("/cache/search", summary="очистить кеш поиска")
def clear_search_cache():
    if not cache.invalidate_search() or not cache.clear("search:*"):
        raise HTTPException(503, "не удалось очистить кеш поиска")
    return {"message": "кеш поиска очищен"}


def cached_test_value():
    key = "cache:test:double"
    value = cache.get(key)
    if value is None:
        time.sleep(1)
        value = {"result": 42, "timestamp": time.time()}
        cache.set(key, value, ttl=10)
    return value


@app.get("/cache/test", summary="проверить работу кеша")
def cache_test():
    start = time.monotonic()
    first = cached_test_value()
    first_time = time.monotonic() - start

    start = time.monotonic()
    second = cached_test_value()
    second_time = time.monotonic() - start

    try:
        keys_count = cache.client.dbsize()
        connected = True
    except RedisError:
        keys_count = 0
        connected = False

    return {
        "first_call_time": first_time,
        "second_call_time": second_time,
        "is_faster": second_time < first_time,
        "same_result": first == second,
        "redis_connected": connected,
        "keys_in_cache": keys_count,
    }
