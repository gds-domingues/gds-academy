"""Vocabulário por edição, com identificadores estáveis e aliases locais."""

from graphlib import TopologicalSorter
from unicodedata import normalize


def vocabulary(domains, objectives):
    by_id = {}
    aliases = {}
    for row in objectives:
        key = row["id"]
        if not key or key in by_id or row["domain"] not in domains:
            raise ValueError("Objetivo duplicado ou domínio ausente.")
        by_id[key] = tuple(row.get("requires", ()))
        for word in (key, row["title"], *row.get("aliases", ())):
            tag = " ".join(normalize("NFKC", word).casefold().split())
            if not tag or aliases.setdefault(tag, key) != key:
                raise ValueError("Alias vazio ou ambíguo.")
    if any(node not in by_id for deps in by_id.values() for node in deps):
        raise ValueError("Pré-requisito ausente.")
    return aliases, tuple(TopologicalSorter(by_id).static_order())
