"""G02. Cenário original com divergência sobre a ação de crédito parcial."""

import pytest

from modules.content.models import EditorialItem
from modules.questions.services import selectable_versions

from .test_studio import studio as studio_fixture

studio = studio_fixture


@pytest.mark.django_db
def test_dispute_cannot_be_published_by_author_or_reviewer(studio):
    _, _, _, call, base, chapter = studio
    options = [
        ("Confirmar a identidade pelo canal cadastrado e registrar a decisão.", 100),
        ("Usar o canal independente, sem documentar a confirmação.", 75),
        ("Manter o bloqueio e anotar o chamado, sem conferir a identidade.", 50),
        ("Anotar a solicitação e aguardar outra mensagem no mesmo canal.", 20),
        ("Liberar o acesso apenas com base no cargo alegado.", 0),
    ]
    entry = call(
        "author",
        "submit",
        **base,
        kind="question",
        stem=(
            "Chega uma solicitação de acesso por mensagem. "
            "A política exige evidência da verificação. Como proceder?"
        ),
        difficulty="medium",
        explanation="A identidade precisa ser comprovada de modo independente e rastreável.",
        options=[
            {
                "text": t,
                "score": v,
                "rationale": f"Decisão simulada para revisão editorial de {v} pontos.",
            }
            for t, v in options
        ],
    )
    uid = entry["id"]
    blind = call("reviewer", "item", id=uid)
    assert "content" not in blind and "ranking" not in blind
    assert "rationale" not in str(blind) and "score" not in str(blind)
    verdict = {t: ({20: 50, 50: 20}.get(v, v)) for t, v in options}
    ranking = [verdict[t] for t in blind["blind"]["options"]]
    assert call("reviewer", "rank", id=uid, ranking=ranking)["state"] == "disputed"
    for actor, status in [("author", 403), ("reviewer", 409), ("admin", 409)]:
        call(actor, "publish", status, id=uid, confirmed=True)
    call("reviewer", "rank", 409, id=uid, ranking=ranking)
    call("admin", "reject", id=uid, note="Distinguir o registro do canal de resposta.")
    item = EditorialItem.objects.get(pk=uid)
    assert item.state == "rejected" and not selectable_versions(chapter=chapter).exists()
    assert list(item.decisions.order_by("pk").values_list("action", flat=True)) == [
        "submit",
        "rank",
        "reject",
    ]
