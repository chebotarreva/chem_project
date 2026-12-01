import logging
import time

from src.api.database import DatabaseManager, find_molecules
from src.celery_app import celery_app
from src.db.session import SessionLocal

logger = logging.getLogger(__name__)


def show_progress(task, current: int, total: int, message: str, **extra) -> None:
    task.update_state(
        state="PROGRESS",
        meta={"current": current, "total": total, "message": message, **extra},
    )


@celery_app.task(bind=True, name="substructure_search_task")
def substructure_search_task(self, substructure_smiles: str):
    show_progress(self, 0, 100, "загружаем молекулы")
    with SessionLocal() as db:
        molecules = DatabaseManager(db).get_all_molecules(limit=None)

    total = len(molecules)
    show_progress(self, 30, 100, "ищем субструктуру", total_molecules=total)
    results = find_molecules(molecules, substructure_smiles)
    logger.info("поиск завершён, найдено молекул: %s", len(results))

    return {
        "substructure": substructure_smiles,
        "found_count": len(results),
        "results": results,
        "task_id": self.request.id,
        "total_processed": total,
    }


@celery_app.task(bind=True, name="test_task")
def test_task(self, duration: int = 5):
    for step in range(1, duration + 1):
        time.sleep(1)
        show_progress(self, step, duration, f"обработка... {step}/{duration}")

    return {"message": f"задача выполнена за {duration} секунд", "result": "success"}
