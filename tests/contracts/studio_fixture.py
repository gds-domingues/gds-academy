"""Amostra restrita a um banco demo temporário sem usuários."""
import json
import django

django.setup()
from django.conf import settings
from modules.accounts.models import User
from modules.catalog.models import Book, Chapter, Edition, Objective, ChapterObjective, Course, CourseEdition
from modules.imports.models import Collection

def prepare(passwords):
    assert settings.DEMO_MODE and not settings.IS_PRODUCTION
    assert not User.objects.exists() and not Edition.objects.exists()
    org=None
    for name,password in passwords.items():
        actor=User.objects.create_user("teste_"+name,password)
        member=actor.memberships.get()
        org=org or member.organization
        member.organization=org
        member.role=name
        member.save()
    book=Book.objects.create(title="Estúdio da Ipê",slug="ipe-teste",origin="demo")
    ed=Edition.objects.create(book=book)
    course=Course.objects.create(title="Exemplo",slug="exemplo",origin="demo")
    CourseEdition.objects.create(course=course,edition=ed)
    chapter=Chapter.objects.create(edition=ed,title="Acessos",position=1)
    goal=Objective.objects.create(code="EX1",title="Conferir autorização",origin="demo")
    ChapterObjective.objects.create(chapter=chapter,objective=goal)
    Collection.objects.create(edition=ed,organization=org,reference="Licença sintética de teste",
        created_by=User.objects.get(username="teste_admin"),can_process=True,can_display=True,can_adapt=True)
