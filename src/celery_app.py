from celery import Celery

from src.config import settings

celery_app = Celery(
    "chem_project",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["src.celery_tasks"],
)

celery_app.conf.update(
    timezone="Europe/Moscow",
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_max_tasks_per_child=100,
    task_default_queue="default",
    task_routes={"substructure_search_task": {"queue": "search"}},
    broker_connection_timeout=3,
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=3,
    result_backend_transport_options={"retry_policy": {"timeout": 5.0}},
    task_track_started=True,
    task_send_sent_event=True,
)

if __name__ == "__main__":
    celery_app.start()
