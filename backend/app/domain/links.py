"""연결 관계의 뼈대: 누가 누구와 사고로 이어졌는지."""
from collections import defaultdict, deque
from functools import lru_cache

from app import config
from app.data import db


@lru_cache(maxsize=None)
def _index():
    adj, pair = defaultdict(set), defaultdict(list)
    for r in db.edges():
        adj[r["src"]].add(r["dst"])
        adj[r["dst"]].add(r["src"])
        pair[tuple(sorted((r["src"], r["dst"])))].append(
            {"accd_sn": r["accd_sn"], "accd_dt": r["accd_dt"], "src": r["src"], "dst": r["dst"],
             "loop": bool(r["loop_id"])})
    return dict(adj), dict(pair)


def neighbors():
    """사람 -> 직접 이어진 사람들."""
    return _index()[0]


def pairs():
    """(작은 번호, 큰 번호) -> 두 사람이 함께 걸린 사고 목록."""
    return _index()[1]


def hops(join_sn, depth=config.MAX_DEPTH):
    """join_sn 에서 depth 단계 안에 있는 사람과 단계 수."""
    adj = neighbors()
    hop, q = {join_sn: 0}, deque([join_sn])
    while q:
        u = q.popleft()
        if hop[u] == depth:
            continue
        for v in sorted(adj.get(u, ())):
            if v not in hop:
                hop[v] = hop[u] + 1
                q.append(v)
    return hop
