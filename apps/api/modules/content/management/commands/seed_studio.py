"""Cria uma oficina independente, apenas sob pedido no ambiente fictício."""

import secrets

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from modules.accounts.models import Role, User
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
from modules.imports.models import Collection


class Command(BaseCommand):
    help = "Cria uma oficina de demonstração e exibe os acessos de teste uma única vez."

    def handle(self, *args, **options):
        if not demo_mode_enabled():
            raise CommandError("A oficina requer demonstração ativa.")
        logins = []
        with transaction.atomic():
            slug = "oficina-editorial-demo"
            if Book.objects.filter(slug=slug).exists():
                raise CommandError("A oficina já existe. Nenhuma senha foi alterada.")
            book = Book.objects.create(
                title="Oficina editorial · Ipê", slug=slug, origin=Origin.DEMO
            )
            edition = Edition.objects.create(book=book)
            course = Course.objects.create(title=book.title, slug=slug, origin=Origin.DEMO)
            CourseEdition.objects.create(course=course, edition=edition)
            chapter = Chapter.objects.create(
                edition=edition, position=1, title="Decisões de acesso"
            )
            goal = Objective.objects.create(
                code="OFICINA-DEMO", title="Confirmar acesso temporário", origin=Origin.DEMO
            )
            ChapterObjective.objects.create(chapter=chapter, objective=goal)
            for role in (Role.ADMIN, Role.AUTHOR, Role.REVIEWER, Role.STUDENT):
                password = secrets.token_urlsafe(24)
                user = User.objects.create_user(
                    "oficina_" + role + "_" + secrets.token_hex(4), password
                )
                member = user.memberships.get()
                if role == Role.ADMIN:
                    org = member.organization
                    Collection.objects.create(
                        organization=org,
                        edition=edition,
                        created_by=user,
                        reference="Exercício local sintético",
                        can_process=True,
                        can_adapt=True,
                        can_display=True,
                    )
                member.organization = org
                member.role = role
                member.save()
                logins.append(f"{role.label} · {user.username} · {password}")
        self.stdout.write("\n".join(logins))
