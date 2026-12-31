"""Carga idempotente do catálogo fictício de demonstração.

Só executa com DEMO_MODE ativo. Nada é criado em produção ou em bancos sem
esse modo; os dados ficam marcados com origem ``demo`` e são ocultados quando o
modo é desligado. Não há senha universal: o aluno opcional recebe senha
temporária aleatória exibida uma única vez.
"""

from __future__ import annotations

import secrets
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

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
from modules.content.demo import ContentSeedResult, DemoContentError, seed_demo_content
from modules.questions.demo import DemoQuestionError, DemoQuestionResult, seed_demo_questions

DEMO_CATALOG: list[dict[str, Any]] = [
    {
        "course_slug": "seguranca-mais-demo",
        "course_title": "Segurança+ · Piloto sintético",
        "course_description": (
            "Curso fictício de demonstração. Cenários da cooperativa Ipê; "
            "nenhum item real de certificação."
        ),
        "book_slug": "seguranca-mais-guia-demo",
        "book_title": "Segurança+ · Guia sintético",
        "book_subtitle": "Cenários defensivos fictícios da cooperativa Ipê",
        "book_description": (
            "Material sintético para o piloto. Identidade, acesso e resposta a incidentes."
        ),
        "edition_title": "Edição sintética pt-BR",
        "language": "pt-BR",
        "version": 1,
        "chapters": [
            {
                "position": 1,
                "title": "A · Identidade e acesso",
                "summary": (
                    "A cooperativa Ipê precisa revisar acessos e registrar evidências "
                    "em um cenário fictício."
                ),
                "objectives": [
                    (
                        "DEMO-A1",
                        "Confirmar identidade pelo canal cadastrado",
                        "Aplicar verificação independente antes de aprovar mudanças de acesso.",
                    ),
                    (
                        "DEMO-A2",
                        "Distinguir aprovação de execução",
                        "Reconhecer quem aprova e quem executa cada mudança.",
                    ),
                    (
                        "DEMO-A3",
                        "Registrar evidências completas",
                        "Identificar registros incompletos e escolher a próxima ação segura.",
                    ),
                ],
            },
            {
                "position": 2,
                "title": "B · Resposta a incidentes",
                "summary": (
                    "Contenção, comunicação e continuidade em um incidente fictício "
                    "da cooperativa Ipê."
                ),
                "objectives": [
                    (
                        "DEMO-B1",
                        "Aplicar contenção proporcional",
                        "Conter o incidente sem destruir evidências necessárias.",
                    ),
                    (
                        "DEMO-B2",
                        "Comunicar partes interessadas",
                        "Escalonar e comunicar conforme o plano fictício.",
                    ),
                    (
                        "DEMO-B3",
                        "Preservar continuidade",
                        "Restaurar serviços priorizando riscos confirmados.",
                    ),
                ],
            },
        ],
    },
    {
        "course_slug": "redes-demo",
        "course_title": "Redes · Piloto sintético",
        "course_description": (
            "Segundo curso fictício do piloto, usado para provar isolamento entre livros."
        ),
        "book_slug": "fundamentos-redes-guia-demo",
        "book_title": "Fundamentos de Redes · Guia sintético",
        "book_subtitle": "Cenários fictícios de segmentação e disponibilidade",
        "book_description": "Material sintético independente do curso de Segurança+.",
        "edition_title": "Edição sintética pt-BR",
        "language": "pt-BR",
        "version": 1,
        "chapters": [
            {
                "position": 1,
                "title": "R1 · Fundamentos de segmentação",
                "summary": "Separação de redes fictícias por função e risco.",
                "objectives": [
                    (
                        "DEMO-R1",
                        "Justificar segmentação",
                        "Escolher segmentos de rede a partir de funções e riscos fictícios.",
                    ),
                ],
            },
            {
                "position": 2,
                "title": "R2 · Disponibilidade e monitoramento",
                "summary": "Monitoramento e continuidade em uma rede fictícia.",
                "objectives": [
                    (
                        "DEMO-R2",
                        "Detectar falhas com evidência",
                        "Selecionar sinais de monitoramento adequados ao cenário.",
                    ),
                ],
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Carrega catálogo fictício de demonstração; exige DEMO_MODE=true e é idempotente."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--student",
            action="store_true",
            help="Cria aluno local de demonstração com senha temporária aleatória.",
        )
        parser.add_argument(
            "--student-username",
            default="demo_aluno",
            help="Nome de usuário do aluno de demonstração (padrão: demo_aluno).",
        )

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        if not demo_mode_enabled():
            raise CommandError("DEMO_MODE precisa estar ativo para carregar dados de demonstração.")
        try:
            books, chapters, objectives = self._seed_catalog()
        except IntegrityError as exc:
            raise CommandError(
                "Conflito de identificadores na carga demo. Nenhum item foi alterado."
            ) from exc
        content_result, question_result = self._seed_demo_modules()
        self.stdout.write(
            self.style.SUCCESS(
                f"Catálogo demo pronto: {books} livros, {chapters} capítulos, "
                f"{objectives} objetivos. "
                f"Conteúdo demo: {content_result.lessons} lições, "
                f"{content_result.sections} seções, {content_result.images} imagens. "
                f"Questões demo: {question_result.families} famílias, "
                f"{question_result.published} publicadas, {question_result.choices} alternativas."
            )
        )
        if options.get("student"):
            self._seed_student(str(options.get("student_username") or "demo_aluno"))

    def _seed_catalog(self) -> tuple[int, int, int]:
        books = 0
        chapters = 0
        objectives = 0
        for spec in DEMO_CATALOG:
            course, _ = Course.objects.update_or_create(
                slug=spec["course_slug"],
                origin=Origin.DEMO,
                defaults={
                    "title": spec["course_title"],
                    "description": spec["course_description"],
                    "is_published": True,
                },
            )
            book, _ = Book.objects.update_or_create(
                slug=spec["book_slug"],
                origin=Origin.DEMO,
                defaults={
                    "title": spec["book_title"],
                    "subtitle": spec["book_subtitle"],
                    "description": spec["book_description"],
                    "is_published": True,
                },
            )
            edition, _ = Edition.objects.update_or_create(
                book=book,
                version=spec["version"],
                language=spec["language"],
                defaults={"title": spec["edition_title"], "is_published": True},
            )
            CourseEdition.objects.update_or_create(
                course=course,
                edition=edition,
                defaults={"position": 1},
            )
            for chapter_spec in spec["chapters"]:
                chapter, _ = Chapter.objects.update_or_create(
                    edition=edition,
                    position=chapter_spec["position"],
                    defaults={
                        "title": chapter_spec["title"],
                        "summary": chapter_spec["summary"],
                        "is_published": True,
                    },
                )
                chapters += 1
                for position, (code, title, description) in enumerate(
                    chapter_spec["objectives"], start=1
                ):
                    objective, _ = Objective.objects.update_or_create(
                        code=code,
                        origin=Origin.DEMO,
                        defaults={
                            "title": title,
                            "description": description,
                        },
                    )
                    ChapterObjective.objects.update_or_create(
                        chapter=chapter,
                        objective=objective,
                        defaults={"position": position},
                    )
                    objectives += 1
            books += 1
        return books, chapters, objectives

    def _seed_demo_modules(self) -> tuple[ContentSeedResult, DemoQuestionResult]:
        edition = (
            Edition.objects.select_related("book")
            .filter(
                book__slug="seguranca-mais-guia-demo",
                book__origin=Origin.DEMO,
                version=1,
                language="pt-BR",
            )
            .first()
        )
        if edition is None:
            raise CommandError("Edição demo de Segurança+ ausente para conteúdo e questões.")
        chapters_by_position = {
            chapter.position: chapter
            for chapter in Chapter.objects.filter(edition=edition, position__in=(1, 2))
        }
        if set(chapters_by_position) != {1, 2}:
            raise CommandError("Capítulos demo de Segurança+ ausentes para conteúdo e questões.")
        try:
            content_result = seed_demo_content(edition, chapters_by_position)
            question_result = seed_demo_questions(edition, chapters_by_position)
        except (DemoContentError, DemoQuestionError) as exc:
            raise CommandError(str(exc)) from exc
        return content_result, question_result

    def _seed_student(self, username: str) -> None:
        from modules.accounts.models import User
        from modules.accounts.services import build_me_payload, ensure_user_scope

        if User.objects.filter(username=username).exists():
            self.stdout.write(f"Aluno de demonstração já existe: {username} (senha preservada).")
            return
        temporary_password = secrets.token_urlsafe(12)
        user = User.objects.create_user(
            username=username,
            password=temporary_password,
            display_name="Aluno de demonstração",
        )
        ensure_user_scope(user)
        organization = build_me_payload(user)["organization"]
        self.stdout.write(
            self.style.WARNING(
                f"Aluno temporário criado: username={username} senha={temporary_password} "
                f"organização={organization['slug']}. Anote agora; não será exibida novamente."
            )
        )
