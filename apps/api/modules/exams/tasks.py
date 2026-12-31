from celery import shared_task

from .services import close_expired


@shared_task
def expire():
    close_expired()
