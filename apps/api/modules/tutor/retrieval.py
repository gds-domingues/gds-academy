import re
import unicodedata

_STOPWORDS_TEXTO = """
a about above after again against ainda algum alguma alguns ali all am an and any
aquela aquele aqui aquilo are as at ate be because been before being below bem between
both but by can com como contra cuando da das de desde did do does don dos down
durante during e each elas eles em era eram essa esse esta estao estar few foi for
foram from further had has have he her here him his how i if in into is isso isto it
its ja just la mais mal mas me menos mesmo more most muito my na nao no nor nos not
now o of off on once onde only or os other our out over own para por porque pouco
quais qual quando que quem same sao se sem ser she should sim so sob sobre some such
tambem te tem ter than that the their them then there these they this those through to
too um uma under uns until up us very vos was we were what when where which while who
whom why will with you your
"""

STOPWORDS = frozenset(_STOPWORDS_TEXTO.split())


def normalize(text: str) -> str:
    text = text.lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return text


def rank(query: str, sections: list[dict], limit: int = 3) -> list[dict]:
    if limit <= 0:
        return []

    query_norm = normalize(query)
    query_terms = frozenset(term for term in query_norm.split() if term not in STOPWORDS)
    if not query_terms:
        return []

    scored = []
    for sec in sections:
        title_words = frozenset(normalize(sec.get("title", "")).split())
        body_words = frozenset(normalize(sec.get("body", "")).split())

        title_score = sum(1 for term in query_terms if term in title_words)
        body_score = sum(1 for term in query_terms if term in body_words)
        score = 2 * title_score + body_score

        if score > 0:
            scored.append((score, sec["id"], sec))

    # Desempate estável por ID e ordem original para o mesmo ID
    scored.sort(key=lambda x: (-x[0], x[1]))

    seen_ids = set()
    result = []
    for _, sec_id, sec in scored:
        if sec_id not in seen_ids:
            seen_ids.add(sec_id)
            result.append(sec)
            if len(result) >= limit:
                break

    return result
