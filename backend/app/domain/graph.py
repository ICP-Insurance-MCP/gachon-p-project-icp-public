"""연결 관계 그래프: 단계 안의 사람과 그 사람들 사이의 관계 전부."""
from app import config
from app.data import db
from app.domain import links
from app.domain.metrics import metrics
from app.domain.status import STATUS, statuses


def graph(join_sn, depth=config.MAX_DEPTH):
    """depth 단계 안의 사람을 모으고, 그 사람들끼리의 관계를 전부 돌려준다(주변 사람끼리 이어진 선 포함)."""
    people = db.people()
    if join_sn not in people:
        return None
    depth = max(1, min(int(depth), config.MAX_DEPTH))
    hop, st, m = links.hops(join_sn, depth), statuses(), metrics()
    adj, pair = links.neighbors(), links.pairs()
    nodes = [{"id": j, "hop": h, "status": STATUS[st[j]], "auto_acc": m[j]["auto_acc"], "links": m[j]["links"],
              "loop": people[j]["loop_size"]}
             for j, h in sorted(hop.items(), key=lambda kv: (kv[1], len(kv[0]), kv[0]))]
    edges = []
    for a in hop:
        for b in adj.get(a, ()):
            if a < b and b in hop:
                accs = pair[(a, b)]
                edges.append({"a": a, "b": b, "hop": max(hop[a], hop[b]), "loop": any(x["loop"] for x in accs), "accidents": accs})
    edges.sort(key=lambda e: (e["hop"], e["a"], e["b"]))
    counts = {str(d): sum(1 for h in hop.values() if h == d) for d in range(1, depth + 1)}
    return {"id": join_sn, "depth": depth, "nodes": nodes, "edges": edges, "counts": counts, "total": len(hop) - 1}
