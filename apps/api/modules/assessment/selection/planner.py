"""Fluxo de custo mínimo para escolher vinte famílias de uma edição."""

from collections import Counter, defaultdict, deque
from random import SystemRandom

from modules.questions.matrix import DIFFICULTY_ORDER, EXAM_MATRIX_QUOTA

SIZE = sum(EXAM_MATRIX_QUOTA.values())


def objective_targets(weights, seen, rng):
    """Maiores restos, com desempate por exposição e depois sorteio."""
    keys = list(weights)
    rng.shuffle(keys)
    total = sum(weights.values())
    if len(keys) > SIZE:
        keys.sort(key=lambda key: seen[key])
        return {key: int(i < SIZE) for i, key in enumerate(keys)}
    quotas = {key: SIZE * weights[key] // total for key in keys}
    keys.sort(key=lambda key: (-(SIZE * weights[key] % total), seen[key]))
    for key in keys[: SIZE - sum(quotas.values())]:
        quotas[key] += 1
    return quotas


def select(versions, previous, exposures, seen, weights=None):
    """A entrada vem ordenada da versão mais recente para a mais antiga de cada família."""
    candidates = {}
    for version in versions:
        candidates.setdefault(version.family_id, version)
    if len(candidates) < SIZE:
        return [], {"available": len(candidates)}
    rng = SystemRandom()
    pool = list(candidates.values())
    rng.shuffle(pool)
    objectives = Counter(v.objective_id for v in pool)
    targets = objective_targets(weights or objectives, seen, rng)
    graph = defaultdict(list)

    def connect(a, b, capacity, cost):
        edge = [b, capacity, cost, len(graph[b])]
        graph[b].append([a, 0, -cost, len(graph[a])])
        graph[a].append(edge)
        return edge

    # Cada prioridade pesa mais que a soma dos custos de prioridade inferior.
    balance = 1 + SIZE * max(exposures.values(), default=0)
    distance = balance * (SIZE + 1)
    used = distance * (SIZE * len(DIFFICULTY_ORDER) + 1)
    recent = used * (SIZE + 1)
    for i, wanted in enumerate(DIFFICULTY_ORDER):
        connect("start", ("quota", wanted), EXAM_MATRIX_QUOTA[wanted], 0)
        for j, actual in enumerate(DIFFICULTY_ORDER):
            connect(("quota", wanted), ("level", actual), SIZE, abs(i - j) * distance)
    for key in objectives:
        connect(key, "end", targets.get(key, 0), 0)
        connect(key, "end", SIZE, balance)
    edges = []
    for v in pool:
        n = exposures[v.family_id]
        cost = (v.family_id in previous) * recent + (n > 0) * used + n
        edges.append((v, connect(("level", v.difficulty), v.objective_id, 1, cost)))

    # Os arcos inversos permitem corrigir decisões anteriores sem perder uma vaga.
    for _ in range(SIZE):
        costs = {"start": 0}
        parents = {}
        queue = deque(["start"])
        while queue:
            a = queue.popleft()
            for edge in graph[a]:
                b, cap, fee, _back = edge
                new = costs[a] + fee
                if cap and (b not in costs or new < costs[b]):
                    costs[b] = new
                    parents[b] = (a, edge)
                    queue.append(b)
        node = "end"
        while node != "start":
            parent, edge = parents[node]
            edge[1] -= 1
            graph[node][edge[3]][1] += 1
            node = parent
    selected = [v for v, edge in edges if not edge[1]]
    rng.shuffle(selected)
    actual = Counter(v.difficulty for v in selected)
    covered = Counter(v.objective_id for v in selected)
    return selected, {
        "available": len(pool),
        "repeated": sum(v.family_id in previous for v in selected),
        "matrix": dict(actual),
        "difference": {d: actual[d] - q for d, q in EXAM_MATRIX_QUOTA.items()},
        "objectives": {str(k): [t, covered[k]] for k, t in targets.items()},
    }
