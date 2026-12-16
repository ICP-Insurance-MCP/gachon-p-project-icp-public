"""사람별 지표 값."""
from functools import lru_cache

from app import config
from app.data import db
from app.domain import links, period

AUTO_KEYS = {"loop", "auto_acc", "pair", "late", "unrepaired"}   # 자동차 사고 관계자끼리 비교하는 지표


@lru_cache(maxsize=None)
def metrics():
    """차주번호 -> 지표 값. 자료가 바뀌지 않으므로 한 번만 계산한다."""
    m = {j: {"loop": p["loop_size"], "auto_acc": 0, "pair": 0, "early": 0, "exempt": 0, "denied": 0, "late": 0,
             "unrepaired": 0, "dlq": 0, "paid": 0, "acc_ins": 0, "acc_all": 0, "links": 0}
         for j, p in db.people().items()}
    cut = period.ym_add(period.window()[0], -1)
    for r in db.metric_counts(cut, config.LATE_MONTHS):
        m[r["join_sn"]].update({k: v or 0 for k, v in r.items() if k != "join_sn"})
    for j, n in db.accident_counts().items():
        m[j]["acc_all"] = n
    for j, n in db.early_policy_counts(config.EARLY_MONTHS).items():
        m[j]["early"] = n
    for (a, b), accs in links.pairs().items():       # 같은 상대와 함께 걸린 사고 수 중 가장 큰 값
        n = len({x["accd_sn"] for x in accs if x["accd_dt"] > cut})
        for j in (a, b):
            if j in m:
                m[j]["pair"] = max(m[j]["pair"], n)
    for j, v in links.neighbors().items():
        if j in m:
            m[j]["links"] = len(v)
    return m


@lru_cache(maxsize=None)
def averages():
    """평균과 비교할 값. 자동차 사고는 자동차 사고 관계자끼리, 나머지는 전체 사고 관계자 기준."""
    everyone, auto = list(metrics().values()), auto_people()
    mean = lambda rows, k: sum(v[k] for v in rows) / len(rows) if rows else 0
    return {"auto_acc": mean(auto, "auto_acc"), "acc_all": mean(everyone, "acc_all"), "paid": mean(everyone, "paid"),
            "auto_n": len(auto), "all_n": len(everyone)}


def auto_people():
    """자동차 사고가 있는 사람들의 지표(전체 대비 위치의 비교 대상)."""
    return [v for v in metrics().values() if v["auto_acc"] > 0]
