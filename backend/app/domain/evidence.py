"""지표 한 개의 근거 사고. 화면 표에 그대로 쓰게 열 이름과 줄을 돌려준다."""
from app import config
from app.data import codes, db
from app.domain import criteria, links, period
from app.domain.history import claims, pay_text
from app.domain.metrics import metrics

won = lambda k: f"{(k or 0) * 1000:,}원"
COMMON = ["사고월", "보험종류", "지급 내역", "지급액"]


def _common(x):
    return [period.ym_fmt(x["사고월"]), x["보험종류"], pay_text(x), won(x["지급액_천원"])]


def _once(rows, by_claim=False):
    """같은 사고(또는 청구)는 한 줄만."""
    seen = set()
    for x in rows:
        k = (x["사고번호"], x["청구번호"]) if by_claim else x["사고번호"]
        if k not in seen:
            seen.add(k)
            yield x


def _auto_acc(join_sn, mine):
    vict = db.victims(join_sn)
    return (["사고월", "지급 내역", "지급액", "피해자"],
            [[period.ym_fmt(x["사고월"]), pay_text(x), won(x["지급액_천원"]),
              ", ".join(sorted(vict[x["사고번호"]])) or "-"] for x in _once(c for c in mine if c["자동차"])])


def _late(join_sn, mine):
    rows = _once(c for c in mine if c["자동차"] and (c["접수지연개월"] or 0) >= config.LATE_MONTHS)
    return (["사고월", "접수월", "접수 소요", "지급 내역"],
            [[period.ym_fmt(x["사고월"]), period.ym_fmt(x["접수월"]), f'{x["접수지연개월"]}개월', pay_text(x)] for x in rows])


def _early(join_sn, mine):
    return (["증권번호", "보험종류", "가입월", "사고월", "가입 후"],
            [[r["pol_sn"], codes.ins_name(r["ins_gbn"]), period.ym_fmt(r["cncls_dt"]), period.ym_fmt(r["accd_dt"]), f'{r["gap"]}개월']
             for r in db.early_policies(join_sn, config.EARLY_MONTHS)])


def _pair(join_sn, mine):
    """가장 여러 번 함께 걸린 상대와의 사고."""
    start, top = period.window()[0], metrics()[join_sn]["pair"]
    rows = []
    for (a, b), accs in links.pairs().items():
        inside = [x for x in accs if x["accd_dt"] >= start]
        if join_sn in (a, b) and top and len({x["accd_sn"] for x in inside}) == top:
            rows += [[x["accd_dt"], x["src"], x["dst"], b if a == join_sn else a] for x in inside]
    return ["사고월", "피보험자", "피해자", "상대 차주번호"], [[period.ym_fmt(r[0])] + r[1:] for r in sorted(rows)]


def _loop(join_sn, mine):
    return ["사고월", "피보험자", "피해자"], [[period.ym_fmt(r["accd_dt"]), r["src"], r["dst"]] for r in db.loop_edges(join_sn)]


def _flag(name, by_claim=False):
    return lambda join_sn, mine: (COMMON, [_common(x) for x in _once((c for c in mine if c[name]), by_claim)])


BUILDERS = {"auto_acc": _auto_acc, "late": _late, "early": _early, "pair": _pair, "loop": _loop,
            "exempt": _flag("면책", True), "denied": _flag("부지급", True), "unrepaired": _flag("미수선수리비"), "dlq": _flag("연체중")}
NO_PERIOD = {"early", "loop"}   # 지표 기간으로 자르지 않는 지표
_INSURED = "차주가 피보험자인 청구만 센다(피해자로 걸린 사고 제외). 지표 기간 안."
SCOPE = {"auto_acc": _INSURED, "late": _INSURED, "exempt": _INSURED, "denied": _INSURED, "unrepaired": _INSURED, "dlq": _INSURED,
         "early": "차주의 증권 기준(자동차·여행자보험 제외). 기간 제한 없음.",
         "pair": "피보험자·피해자 어느 쪽이든 같은 상대와 함께 걸린 사고. 지표 기간 안.",
         "loop": "피보험자·피해자 관계가 3인 이상으로 돌아오는 구성. 기간 제한 없음."}


def evidence(join_sn, key):
    crit = criteria.find(key)
    if join_sn not in db.people() or not crit:
        return None
    start, end = period.window()
    mine = [x for x in claims(join_sn, start, end) if x["역할"] == "피보험자"]
    cols, rows = BUILDERS[key](join_sn, mine)
    return {"key": key, "name": crit["name"], "what": crit["what"], "scope": SCOPE[key], "columns": cols, "rows": rows,
            "period": None if key in NO_PERIOD else {"start": start, "end": end}}
