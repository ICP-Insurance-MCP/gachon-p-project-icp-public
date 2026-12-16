"""차주 한 명의 요약·상세와 검색·대상 목록."""
from app import config
from app.data import db
from app.data.codes import GENDER
from app.domain import criteria, links, period
from app.domain.metrics import AUTO_KEYS, auto_people, metrics
from app.domain.status import STATUS, evaluate, level, statuses


def brief(join_sn):
    """목록·검색 미리보기에 쓰는 한 줄 요약."""
    p = db.people().get(join_sn)
    if not p:
        return None
    e = evaluate(join_sn)
    m = e["metrics"]
    return {"id": join_sn, "birth_yr": p["birth_yr"], "gender": GENDER.get(p["gender"], ""),
            "status": e["status"], "n_danger": e["n_danger"], "n_caution": e["n_caution"], "reasons": e["reasons"],
            "acc_all": m["acc_all"], "auto_acc": m["auto_acc"], "links": m["links"]}


def search(q, limit=8):
    """차주번호 앞자리로 찾는다."""
    q = (q or "").strip()
    if not q.isdigit():
        return []
    ids = sorted((j for j in db.people() if j.startswith(q)), key=lambda j: (len(j), j))[:limit]
    return [brief(j) for j in ids]


def targets(status="all", metric="", sort="status", page=1, size=10):
    """대상 목록: 상태가 위험·주의인 사람. 상태·지표로 거르고 정렬해 쪽 단위로 돌려준다."""
    st, m, crit = statuses(), metrics(), criteria.load()
    ids = [j for j, v in st.items() if v > 0]
    counts = {"all": len(ids), "위험": sum(1 for j in ids if st[j] == 2), "주의": sum(1 for j in ids if st[j] == 1)}
    if status in ("위험", "주의"):
        ids = [j for j in ids if STATUS[st[j]] == status]
    c = criteria.find(metric)
    if c:
        ids = [j for j in ids if level(m[j][c["key"]], c) > 0]
    hits = {j: [level(m[j][x["key"]], x) for x in crit["items"]] for j in ids}
    keys = {"status": lambda j: (-st[j], -hits[j].count(2), -hits[j].count(1), len(j), j),
            "id": lambda j: (len(j), j),
            "acc": lambda j: (-m[j]["acc_all"], len(j), j),
            "links": lambda j: (-m[j]["links"], -st[j], len(j), j)}
    ids.sort(key=keys.get(sort, keys["status"]))
    size = max(1, min(int(size), 50))
    pages = max(1, -(-len(ids) // size))
    page = max(1, min(int(page), pages))
    return {"counts": counts, "total": len(ids), "page": page, "pages": pages, "size": size,
            "rows": [brief(j) for j in ids[(page - 1) * size: page * size]],
            "metrics": [{"key": x["key"], "name": x["name"]} for x in crit["items"]]}


def detail(join_sn):
    """검색 후 화면의 머리 영역과 기준별 데이터."""
    p = db.people().get(join_sn)
    if not p:
        return None
    e = evaluate(join_sn)
    me, everyone, auto = e["metrics"], list(metrics().values()), auto_people()
    items = []
    for i in e["items"]:
        base = auto if i["key"] in AUTO_KEYS else everyone
        ge = sum(1 for v in base if v[i["key"]] >= i["value"]) if i["value"] else None   # 같거나 많은 인원
        items.append({**i, "ge": ge, "base": len(base), "base_name": "자동차 사고 관계자" if i["key"] in AUTO_KEYS else "사고 관계자"})
    return {"id": join_sn, "birth_yr": p["birth_yr"], "gender": GENDER.get(p["gender"], ""),
            "policies": p["policies"], "status": e["status"], "n_danger": e["n_danger"], "n_caution": e["n_caution"],
            "reasons": e["reasons"], "items": items, "overlap": e["overlap"],
            "acc_all": me["acc_all"], "acc_ins": me["acc_ins"], "auto_acc": me["auto_acc"], "paid": me["paid"],
            "links": {"d1": me["links"], "total": len(links.hops(join_sn)) - 1, "depth": config.MAX_DEPTH},
            "base_ym": period.base_ym(), "window": period.window_dict()}
