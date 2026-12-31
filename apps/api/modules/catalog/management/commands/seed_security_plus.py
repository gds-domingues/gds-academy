"""Carga explícita e exclusiva do ambiente público de demonstração."""

import json
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from modules.accounts.backends import AcademyBackend
from modules.accounts.models import User
from modules.accounts.policies import demo_mode_enabled
from modules.catalog.models import (
    Book,
    Chapter,
    ChapterObjective,
    Course,
    CourseEdition,
    Edition,
    Objective,
    Origin,
)
from modules.catalog.services import enroll
from modules.content.models import Asset, AssetKind, AssetStatus, Lesson, LessonSection, RightsScope
from modules.questions.matrix import CHAPTER_BANK_MATRIX
from modules.questions.models import QuestionFamily, QuestionState, ReviewOutcome
from modules.questions.services import (
    create_question_version,
    publish_version,
    record_review,
    selectable_versions,
    submit_for_review,
)
from modules.questions.validation import validate_version_payload, version_matches_payload

SLUG = "security-plus-lab"
TITLE = "Security+ SY0-701 · Cooperativa Aurora"
DATA = Path(__file__).resolve().parents[2] / "security_plus.json"
SCORES = (100, 75, 50, 20, 0)


def blocks(lesson):
    """Cada decisão traz função, prioridade relativa e dois contextos de aplicação."""
    rows = lesson["decisions"]
    parts = [lesson["lead"], "## Como decidir"]
    parts.extend(f"**{action}.** {reason}" for _, action, reason, _, _ in rows)
    parts.extend(
        [
            "## Na prática",
            "> " + lesson["tip"],
            "### Teste seu raciocínio",
            rows[0][3] + " Qual medida você priorizaria e por quê?",
            "Compare sua escolha com as cinco medidas. O que ficaria pendente?",
        ]
    )
    return "\n\n".join(parts)


def exercises(lesson):
    rows = lesson["decisions"]
    for index, (order, best, reason, first, second) in enumerate(rows, 1):
        if sorted(order) != list("12345") or order[0] != str(index):
            raise CommandError("Prioridade inválida na atividade.")
        options = []
        for number, (_, text, rationale, _, _) in enumerate(rows, 1):
            rank = order.index(str(number))
            options.append(
                dict(
                    id=str(number),
                    text=text,
                    score=SCORES[rank],
                    rationale=rationale
                    if not rank
                    else f"{rationale} A prioridade neste caso é {best[0].lower() + best[1:]}.",
                )
            )
        for prompt in (first, second):
            stem = (
                prompt
                if prompt.endswith("?")
                else prompt + " Qual medida atende melhor à necessidade descrita?"
            )
            yield stem, options, reason


def install_questions(edition, chapter, objective, asset, lesson, part):
    # A soma das quatro linhas segue a matriz de duas provas independentes.
    levels = ("eemmmhhhaa", "eemmmhhhac", "emmmmhhhaa", "emmmmhhhac")[part - 1]
    level = dict(e="easy", m="medium", h="hard", a="advanced", c="challenge")
    for index, (stem, options, explanation) in enumerate(exercises(lesson)):
        code = f"aurora-{chapter.position}-{part}-{index + 1}"
        family, _ = QuestionFamily.objects.get_or_create(
            chapter=chapter, origin=Origin.DEMO, code=code
        )
        row = dict(
            stem=stem, options=options, explanation=explanation, difficulty=level[levels[index]]
        )
        existing = family.versions.filter(edition=edition, version=1).first()
        if existing:
            if (
                existing.state != QuestionState.PUBLISHED
                or existing.origin != Origin.DEMO
                or existing.objective_id != objective.pk
                or existing.source_asset_id != asset.pk
                or existing.source_section != lesson["name"]
                or existing.external_id != code
                or not version_matches_payload(existing, row)
            ):
                raise CommandError("O banco local diverge da amostra. A carga foi cancelada.")
            validate_version_payload(existing)
            continue
        version = create_question_version(
            family=family,
            external_id=code,
            difficulty=row["difficulty"],
            objective=objective,
            language=edition.language,
            stem=stem,
            explanation=explanation,
            choices=options,
            source_asset=asset,
            source_section=lesson["name"],
            batch=SLUG,
        )
        submit_for_review(version)
        record_review(
            version, ReviewOutcome.APPROVED, note="Exercício sintético exclusivo da demonstração."
        )
        publish_version(version)


class Command(BaseCommand):
    help = "Instala a trilha Security+ e a conta pública de aluno em uma demonstração local."

    @transaction.atomic
    def handle(self, *args, **options):
        if not demo_mode_enabled() or settings.IS_PRODUCTION:
            raise CommandError("A carga exige uma instalação de demonstração isolada.")
        if (
            Book.objects.exclude(origin=Origin.DEMO).exists()
            or Course.objects.exclude(origin=Origin.DEMO).exists()
        ):
            raise CommandError("Use uma base exclusiva de demonstração, sem catálogo privado.")
        user = User.objects.select_for_update().filter(username__iexact="aluno").first()
        if user is None:
            user = User.objects.create_user(
                "aluno", "aluno", display_name="Aluno de teste", demo_student=True
            )
        if not user.demo_student or not AcademyBackend().user_can_authenticate(user):
            raise CommandError("O usuário aluno já existe ou foi alterado. A conta foi preservada.")
        chapters = json.loads(DATA.read_text(encoding="utf8"))
        if len(chapters) != 5:
            raise CommandError("Amostra incompleta.")
        course, _ = Course.objects.update_or_create(
            slug=SLUG,
            origin=Origin.DEMO,
            defaults={
                "title": TITLE,
                "description": "Treinamento independente com decisões fictícias.",
            },
        )
        book, _ = Book.objects.update_or_create(
            slug=SLUG, origin=Origin.DEMO, defaults={"title": TITLE}
        )
        edition, _ = Edition.objects.get_or_create(
            book=book, language="pt-BR", version=1, defaults={"title": TITLE}
        )
        CourseEdition.objects.get_or_create(course=course, edition=edition)
        asset, _ = Asset.objects.get_or_create(
            edition=edition,
            external_id=SLUG,
            origin=Origin.DEMO,
            defaults=dict(
                title=TITLE,
                kind=AssetKind.SYNTHETIC,
                status=AssetStatus.AVAILABLE,
                rights=RightsScope.ORIGINAL,
                can_process=True,
                can_adapt=True,
                can_display=True,
            ),
        )
        for pos, unit in enumerate(chapters, 1):
            chapter, _ = Chapter.objects.update_or_create(
                edition=edition,
                position=pos,
                defaults=dict(title=unit["title"], summary=unit["summary"]),
            )
            for idx, lesson in enumerate(unit["lessons"], 1):
                objective, _ = Objective.objects.update_or_create(
                    code=f"AURORA-{pos}.{idx}",
                    origin=Origin.DEMO,
                    defaults={"title": lesson["name"], "description": lesson["tip"]},
                )
                ChapterObjective.objects.get_or_create(
                    chapter=chapter, objective=objective, position=idx
                )
                section, _ = Lesson.objects.update_or_create(
                    chapter=chapter,
                    position=idx,
                    origin=Origin.DEMO,
                    defaults=dict(
                        slug=f"aurora-{pos}-{idx}",
                        title=lesson["name"],
                        summary=lesson["tip"],
                        estimated_minutes=4,
                    ),
                )
                LessonSection.objects.update_or_create(
                    lesson=section,
                    position=1,
                    defaults=dict(anchor=section.slug, title=lesson["name"], body=blocks(lesson)),
                )
                install_questions(edition, chapter, objective, asset, lesson, idx)
            actual = Counter(
                selectable_versions(chapter=chapter).values_list("difficulty", flat=True)
            )
            if actual != CHAPTER_BANK_MATRIX:
                raise CommandError("Amostra incompleta no capítulo.")
        enroll(user, edition.pk)
        self.stdout.write(
            self.style.SUCCESS(
                "Security+ · 5 capítulos, 20 aulas e 200 questões. Matrícula pronta."
            )
        )
