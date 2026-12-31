from celery import shared_task

from .services import ingest


@shared_task(acks_late=True, reject_on_worker_lost=True, soft_time_limit=900, time_limit=960)
def import_batch(batch_id):
    return ingest(batch_id)
