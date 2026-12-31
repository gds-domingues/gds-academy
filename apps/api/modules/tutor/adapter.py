"""Orientação editorial sem modelos externos ou execução de conteúdo importado."""

import re
from collections import Counter

PROFILES = {
    "teacher": "Identifique o conceito e explique o motivo da decisão.",
    "mentor": "Escolha uma ação que possa verificar em seguida.",
    "examiner": "Que evidência mudaria sua escolha? Treine sem nota.",
    "interviewer": "Relate o contexto, a ação e o resultado esperado.",
    "socratic": "O que você precisaria observar para mudar de opinião?",
    "specialist": "Delimite as condições de validade e identifique uma exceção.",
}
MODES = {
    "search": "Confira as seções relacionadas e compare com sua hipótese.",
    "compare": "Compare os objetivos, a evidência necessária e o responsável em cada trecho.",
    "analogy": "Use uma portaria como analogia. Quem pede entrada, quem autoriza e quem registra?",
    "simple": "Leia o primeiro trecho e resuma a ideia em uma frase curta.",
    "review": "Separe cinco minutos para a leitura, cinco para recordar e cinco para comparar.",
    "map": "Conecte o tema a três ramos — ação, evidência e consequência.",
    "faq": "Perguntas para revisão — quem decide, o que registrar e como conferir?",
    "week": "Dias 1 e 2 para ler, 3 e 4 para aplicar e 5 para revisar. Preserve o descanso.",
    "feynman": "Explique o conceito a uma pessoa iniciante e inclua um exemplo.",
    "teach": "Lia diz que uma decisão correta dispensa evidências. Corrija a ideia com uma fonte.",
}


def words(text):
    return {t for t in re.findall(r"\w+", text.casefold()) if len(t) > 3}


def offline_excerpt(query, body):
    """Extrator opcional local. Retorna somente palavras presentes na fonte."""
    sentences = re.split(r"(?<=[.!?])\s+", body[:8000])
    weights = Counter(t for sentence in sentences for t in words(sentence))
    terms = words(query)

    def relevance(sentence):
        return sum(1 / weights[t] for t in terms & words(sentence))

    return max(sentences, key=relevance)[:480]


def explain(query, mode, profile, answer, sources, extract):
    if not sources:
        return {
            "guidance": "Não encontrei evidência nas seções autorizadas. Reformule a busca.",
            "criteria": [],
            "sources": [],
        }
    snippets = [
        {**s, "body": offline_excerpt(query, s["body"]) if extract else s["body"][:480]}
        for s in sources
    ]
    criteria = []
    titles = [s["title"] for s in snippets]
    focus = titles[0]
    if mode == "compare":
        if len(snippets) < 2:
            criteria.append(
                "Só há uma seção relacionada. Busque um segundo conceito para comparar."
            )
        else:
            common = words(snippets[0]["body"]) & words(snippets[1]["body"])
            criteria.extend([f"Primeiro contexto · {focus}", f"Segundo contexto · {titles[1]}"])
            if common:
                criteria.append("Termos compartilhados · " + ", ".join(sorted(common)[:6]))
    elif mode == "map":
        criteria = [f"{query} → {title}" for title in titles]
    elif mode == "simple":
        criteria = [offline_excerpt(query, snippets[0]["body"])]
    elif mode == "review":
        criteria = [
            f"0–5 min · Leia {focus}.",
            "5–10 min · Feche a referência e explique a decisão sem consultar o texto.",
            "10–15 min · Reabra a seção e corrija um detalhe da sua explicação.",
        ]
    elif mode == "week":
        criteria = [f"Sessão {i} · {title}" for i, title in enumerate(titles, 1)]
        criteria.append("No último encontro, registre uma dúvida e confirme a resposta nas fontes.")
    elif mode == "faq":
        criteria = [f"Que registro permite verificar a ação em {title}?" for title in titles]
    elif mode == "analogy":
        criteria = [f"Relacione cada papel na portaria aos responsáveis descritos em {focus}."]
    if mode in {"teach", "feynman"}:
        terms = words(answer)
        common = terms & words(" ".join(s["body"] for s in snippets))
        criteria = [
            f"Precisão · {len(common)} termos em comum. Verifique se o sentido coincide.",
            "Clareza · Prefira frases curtas."
            if len(answer.split()) > 40
            else "Clareza · Explique as siglas antes de usá-las.",
            "Completude · Confira quem age, por qual motivo e com qual evidência.",
            "Exemplo · Confira se o exemplo representa a regra."
            if "exemplo" in terms
            else "Exemplo · Acrescente um caso fictício.",
            "Lacunas · Compare o texto com a fonte e indique um limite da explicação.",
        ]
    return {
        "guidance": PROFILES[profile] + " " + MODES[mode],
        "criteria": criteria,
        "sources": snippets,
    }
