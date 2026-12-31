from modules.catalog.models import Chapter
from modules.catalog.services import unlock_next_chapter

from .models import ChapterProgress, CourseCompletion


def record_result(attempt, earned, passed):
    """Chamado no fechamento, com a matrícula bloqueada."""
    enrollment = attempt.enrollment
    chapter = attempt.chapter
    progress, _ = ChapterProgress.objects.get_or_create(enrollment=enrollment, chapter=chapter)
    progress.best_earned = max(progress.best_earned, earned)
    progress.attempts += 1
    if passed and progress.passed_at is None:
        progress.passed_at = attempt.finished_at
    progress.save()
    if not passed:
        return None, False
    unlock = unlock_next_chapter(enrollment, chapter)
    if unlock:
        return unlock.chapter_id, False
    remaining = Chapter.objects.filter(edition_id=enrollment.edition_id, is_published=True).exclude(
        pk__in=enrollment.chapter_progress.filter(passed_at__isnull=False).values("chapter_id")
    )
    if remaining.exists():
        return None, False
    CourseCompletion.objects.get_or_create(enrollment=enrollment)
    return None, True
