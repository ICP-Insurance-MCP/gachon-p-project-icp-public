"""사고·청구 이력."""
from collections import defaultdict

from app import config
from app.data import codes, db
from app.domain import period
from app.domain.terms import TERMS

MAX_MONTHS = 600   # '최근 N개월' 조회에서 받는 가장 긴 기간


def _target(victim, join_sn):
    return "본인" if victim == join_sn else "식별 안 됨" if victim in ("0", "") else victim


def pay_lines(rows, join_sn):
    """지급 내역: 증권·지급대상·지급사유마다 심사결과와 지급액이 짝지어진 줄."""
    return [{"증권번호": p["pol_sn"], "보험종류": codes.ins_name(p["ins_gbn"]), "지급대상": _target(p["victim"], join_sn),
             "지급사유": codes.resn_name(p["resn"]), "심사결과": codes.judg_name(p["judg"]),
             "지급월": p["first_dt"] if p["first_dt"] == p["last_dt"] else f'{p["first_dt"]}~{p["last_dt"]}',
             "지급액_천원": p["amt"], "미수선수리비": p["unrepaired"]} for p in rows]


def pay_text(c):
    """지급 내역 한 줄 요약: '대물배상 종결'. 지급사유·심사결과가 둘 이상이면 묶음마다 금액을 붙인다('인보험(정액) A9999 부지급 ×4 0원, ...')."""
    seen = {}
    for p in c["지급내역"]:
        x = seen.setdefault(f'{p["지급사유"]} {p["심사결과"]}', [0, 0])
        x[0] += 1
        x[1] += p["지급액_천원"]
    many = len(seen) > 1
    return ", ".join(k + (f" ×{n}" if n > 1 else "") + (f" {amt * 1000:,}원" if many else "") for k, (n, amt) in seen.items()) or "-"


def claims(join_sn, start="000000", end="999999"):
    """청구 줄을 화면·AI 도구가 읽는 이름으로 바꾼다. 금액 단위는 천원."""
    out, rows = [], db.claims(join_sn, start, end)
    pays = db.pays([(r["accd_sn"], r["req_sn"]) for r in rows])
    for r in rows:
        out.append({"사고번호": r["accd_sn"], "청구번호": r["req_sn"], "역할": r["role"], "사고월": r["accd_dt"], "접수월": r["rpt_dt"],
                    "접수지연개월": r["lag"], "보험종류": codes.ins_name(r["ins_gbn"]), "자동차": r["is_auto"],
                    "지급내역": pay_lines(pays[(r["accd_sn"], r["req_sn"])], join_sn), "지급액_천원": r["paid"],
                    "운전자관계": codes.DRV.get(r["drv_rltn"], ""), "미수선수리비": r["unrepaired"], "연체중": r["dlq_before"],
                    "부지급": r["denied"], "면책": r["exempt"]})
    return out


def history(join_sn, start_ym=None, end_ym=None, months=None):
    """기간을 주면 그 기간, months 를 주면 끝월(없으면 기준월)에서 거슬러 그 개월 수, 둘 다 없으면 HISTORY_YEARS 년."""
    ok = lambda v: isinstance(v, str) and len(v) == 6 and v.isdigit() and 1 <= int(v[4:]) <= 12
    if (start_ym and not ok(start_ym)) or (end_ym and not ok(end_ym)):
        return {"조회대상": join_sn, "오류": "기간은 YYYYMM 형식. 예: 201901"}
    if months is not None and not 1 <= months <= MAX_MONTHS:
        return {"조회대상": join_sn, "오류": f"최근 기간은 1~{MAX_MONTHS}개월"}
    if months is not None and start_ym:
        return {"조회대상": join_sn, "오류": "최근 기간과 시작월은 같이 쓰지 않음"}
    base = period.base_ym()
    end = end_ym or base
    start = start_ym or period.ym_add(end, -(months or 12 * config.HISTORY_YEARS) + 1)
    if start > end:
        return {"조회대상": join_sn, "오류": "시작월이 끝월보다 늦음"}
    if join_sn not in db.people():
        return None
    rows = claims(join_sn, start, end)
    first, last = db.data_range()
    how = f"최근 {months}개월" if months else "사용자 지정" if start_ym or end_ym else f"기본값(최근 {config.HISTORY_YEARS}년)"
    out = {"조회대상": join_sn, "기준월": base, "조회기간": {"시작": start, "끝": end, "지정": how},
           "자료범위": {"시작": first, "끝": last}, "건수": len(rows), "지급액합계_천원": sum(x["지급액_천원"] for x in rows),
           "역할별": {r: {"건수": sum(1 for x in rows if x["역할"] == r), "지급액_천원": sum(x["지급액_천원"] for x in rows if x["역할"] == r)}
                    for r in ("피보험자", "피해자")},
           "청구": rows}
    if end < first or start > last:
        out["안내"] = f"조회기간에 자료 없음. 자료는 {first}~{last}, 기준월은 {base}(오늘 날짜가 아님)."
    return out


def monthly(rows, start, end):
    """월별 지급액(피보험자 청구, 사고월 기준)."""
    amt, cnt = defaultdict(int), defaultdict(int)
    for h in rows:
        if h["역할"] == "피보험자":
            amt[h["사고월"]] += h["지급액_천원"]
            cnt[h["사고월"]] += 1
    out, ym = [], start
    while ym <= end:
        out.append({"ym": ym, "paid": amt[ym], "count": cnt[ym]})
        ym = period.ym_add(ym, 1)
    return out


def recent(join_sn, years=config.HISTORY_YEARS):
    """화면용: 최근 years 년(0 이면 자료 전체) 이력과 월별 지급액."""
    start = None
    if not years:
        start = "190001"
    elif years != config.HISTORY_YEARS:
        start = period.ym_add(period.base_ym(), -12 * years + 1)
    h = history(join_sn, start)
    if h is None:
        return None
    lo = max(h["조회기간"]["시작"], h["자료범위"]["시작"])   # 자료가 없는 앞쪽 달은 그리지 않는다
    return {**h, "월별": monthly(h["청구"], lo, h["조회기간"]["끝"]), "용어": TERMS}
