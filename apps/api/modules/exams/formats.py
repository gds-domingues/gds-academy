"""Cenário original, com rubricas versionadas. IDs efêmeros por aplicação."""

from random import SystemRandom
from uuid import uuid4

SCENARIO = {
    "order": (
        "A norma do exercício exige registrar o pedido "
        "antes da autorização e executar só após autorizar. Ordene as etapas.",
        ["Primeiro", "Segundo", "Terceiro"],
        ["Registro", "Autorização", "Execução"],
        [0, 1, 2],
        "A trilha deve permitir conferir o pedido e a autorização antes de efetivar o acesso.",
    ),
    "multiple": (
        "A equipe revisa uma permissão. Selecione os dois registros "
        "que comprovam quem aprovou e o que mudou.",
        ["Escolha 1", "Escolha 2"],
        ["Parecer assinado", "Histórico de alterações", "Lista de salas", "Horário de almoço"],
        [0, 1],
        "A assinatura identifica a aprovação. O histórico mostra a mudança.",
    ),
    "match": (
        "Associe cada papel à sua responsabilidade neste fluxo de segregação de funções.",
        ["Solicitante", "Gestor", "Operador"],
        ["Descrever a necessidade", "Avaliar e autorizar", "Executar a mudança"],
        [0, 1, 2],
        "Pedido, aprovação e execução pertencem a papéis distintos.",
    ),
    "diagram": (
        "Diagrama de registro · A (pedido) → B (parecer) → C (alteração). Identifique os nós.",
        ["Onde confirmar a autorização?", "Onde conferir o que foi executado?"],
        ["A", "B", "C"],
        [1, 2],
        "O parecer está em B e o resultado em C.",
    ),
    "log": (
        "Registro fictício · 08h pedido 18 aberto | 09h acesso 18 concedido "
        "| 10h pedido 18 aprovado. Avalie o processo.",
        ["Evento fora de ordem", "Providência de revisão"],
        [
            "Concessão",
            "Abertura",
            "Conferir a autorização e sinalizar a divergência",
            "Apagar o histórico",
        ],
        [0, 2],
        "A permissão foi concedida antes do parecer. Preserve o registro para a revisão.",
    ),
}


def build_pbq():
    result = []
    for kind, (stem, fields, labels, keys, explanation) in SCENARIO.items():
        if (
            len(keys) != len(fields)
            or len(set(keys)) != len(keys)
            or len(set(labels)) != len(labels)
        ):
            raise ValueError("Rubrica de componente inválida.")
        choices = [{"id": str(uuid4()), "text": text} for text in labels]
        expected = [choices[i]["id"] for i in keys]
        SystemRandom().shuffle(choices)
        result.append(
            {
                "kind": kind,
                "stem": stem,
                "fields": fields,
                "options": choices,
                "key": expected,
                "explanation": explanation,
            }
        )
    return result


def credit(q, chosen):
    if not chosen:
        return 0
    if q["kind"] == "multiple":
        correct = len(set(chosen) & set(q["key"]))
    else:
        correct = sum(a == b for a, b in zip(chosen, q["key"], strict=True))
    return 100 * correct // len(q["key"])
