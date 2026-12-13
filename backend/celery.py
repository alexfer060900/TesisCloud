"""Celery application configuration for Plataforma Judicial."""

import os
from __future__ import absolute_import
from celery import Celery

# Usar la variable de entorno BROKER_URL o Redis default
broker_url = os.getenv("BROKER_URL", "redis://localhost:6379/0")
result_backend = os.getenv("RESULT_BACKEND", "redis://localhost:6379/0")

celery_app = Celery(
    "plataforma_judicial",
    broker=broker_url,
    backend=result_backend,
)

# Configuración estándar
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="America/Guayaquil",  # Ecuador
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutos hard limit
    task_soft_time_limit=240,  # 4 minutos soft limit
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Autodiscover tasks from app.tasks module
celery_app.autodiscover_tasks(["app.tasks"])


if __name__ == "__main__":
    celery_app.start()