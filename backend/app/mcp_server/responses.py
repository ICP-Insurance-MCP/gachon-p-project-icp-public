"""AI 도구에 돌려주는 응답 모양. 값은 화면과 같은 계산(app.domain)에서 나온다."""
from app.data import db
from app.domain import criteria, period
from app.domain.borrower import detail
from app.domain.evidence import SCOPE, evidence
from app.domain.graph import graph
from app.domain.history import history
from app.domain.terms import TERMS, pick
from app.domain.status import crit_text, evaluate, rule_text, stats


LINKED_MAX = 30   # 연결된 차주 조회에서 지표까지 보여 주는 사람 수


def _flagged(e, join_sn=None):
    """정상이 아닌 지표만. 값과 기준을 같이 준다. join_sn 을 주면 그 값에 들어간 근거 사고도 붙인다."""
    out = []
    for i in e["items"]:
        if i["level"] == "정상":
            continue
        row = {"지표": i["name"], "값": f'{i["value"]}{i["unit"]}', "단계": i["level"], "기준": crit_text(i),
               "집계대상": i["what"], "집계범위": SCOPE[i["key"]]}
        if join_sn:
            ev = evidence(join_sn, i["key"])
            row["근거"] = [dict(zip(ev["columns"], r)) for r in ev["rows"]]
        out.append(row)
    return out


MARKS = ("지표 값은 집계범위에 맞는 청구만 센 값이다. 지급내역에 면책·부지급이 있는 청구라도 피해자로 걸린 청구나 지표 기간 밖 청구는 지표에 들지 않는다. "
         "면책·부지급 지표는 청구의 지급내역 가운데 하나라도 면책(부지급)이면 그 청구를 1건으로 센다. 그래서 다른 증권에서 지급액이 있는 청구도 1건이 된다. "
         "지급내역이나 청구별 표시를 직접 세지 말고, 지표의 건수와 단계는 '지표'의 값을 쓴다. "
         "지급내역 한 줄은 증권·지급대상·지급사유별 심사결과와 지급액이다. 심사결과가 '종결·미결'처럼 함께 적힌 줄은 같은 지급월에 둘이 있어 금액을 나눌 수 없는 줄이다.")
METRIC_TERMS = pick("면책", "부지급", "미수선수리비", "접수 지연", "연체 중")
HISTORY_TERMS = {**METRIC_TERMS, **pick("지급 내역")}


def _indicators(e, keys=None):
    """조회 대상의 지표별 값·단계. 이력·연결 관계 응답에 붙여, 지표 하나만 물어도 값과 단계를 답하게 한다."""
    return [{"지표": i["name"], "값": f'{i["value"]}{i["unit"]}', "단계": i["level"], "기준": crit_text(i), "집계범위": SCOPE[i["key"]]}
            for i in e["items"] if keys is None or i["key"] in keys]


def risk_grade(join_sn):
    """상태(위험·주의·정상)와 해당 지표, 지표마다 값에 들어간 근거 사고."""
    e = evaluate(join_sn)
    if not e:
        return None
    return {"조회대상": join_sn, "상태": e["status"], "위험지표수": e["n_danger"], "주의지표수": e["n_caution"], "정상지표수": len(e["items"]) - e["n_danger"] - e["n_caution"],
            "해당지표": _flagged(e, join_sn), "지표": _indicators(e),
            "상태규칙": rule_text(), "기준월": period.ym_fmt(period.base_ym()),
            "지표기간": " ~ ".join(period.ym_fmt(x) for x in period.window()), "지표안내": MARKS, "용어": METRIC_TERMS}


def accident_detail(join_sn, depth=2):
    """사고 중심: 누가 누구와 어떤 사고로 이어졌는지, 반복 관계 구성. 사람별 상태는 linked_borrowers 가 준다."""
    g = graph(join_sn, depth)
    if not g:
        return None
    loops = db.loops_of(n["id"] for n in g["nodes"])
    return {"조회대상": join_sn, "조회깊이": g["depth"], "지표": _indicators(evaluate(join_sn), ("loop", "pair")),
            "단계별연결인원": {f"{d}단계": n for d, n in g["counts"].items()}, "연결인원합계": g["total"],
            "사람": [{"차주번호": n["id"], "단계": n["hop"], "자동차사고": n["auto_acc"]} for n in g["nodes"]],
            "관계": [{"피보험자": x["src"], "피해자": x["dst"], "사고번호": x["accd_sn"], "사고월": x["accd_dt"], "반복관계": x["loop"]}
                   for e in g["edges"] for x in e["accidents"]],
            "반복관계구성": [{"인원": len(v), "구성": v, "종류": "순환" if len(v) >= 3 else "같은 상대 반복"} for v in loops.values()]}


def linked_borrowers(join_sn, depth=2):
    """사람 중심: 사고로 이어진 차주들의 상태별 인원과, 위험·주의인 사람의 해당 지표."""
    g = graph(join_sn, depth)
    if not g:
        return None
    others = [n for n in g["nodes"] if n["hop"] > 0]
    order = ("위험", "주의", "정상")
    flagged = sorted((n for n in others if n["status"] != "정상"), key=lambda n: (order.index(n["status"]), n["hop"]))
    rows = [{"차주번호": n["id"], "단계": n["hop"], "상태": n["status"], "해당지표": _flagged(evaluate(n["id"]))}
            for n in flagged[:LINKED_MAX]]
    return {"조회대상": join_sn, "조회깊이": g["depth"], "연결인원합계": g["total"],
            "단계별연결인원": {f"{d}단계": n for d, n in g["counts"].items()},
            "상태별인원": {s: sum(1 for n in others if n["status"] == s) for s in order},
            "위험주의차주": rows, "생략인원": len(flagged) - len(rows), "상태규칙": rule_text()}


def factors(join_sn):
    """지표별 값·기준값·단계와 전체에서의 위치."""
    d = detail(join_sn)
    if not d:
        return None
    return {"조회대상": join_sn, "상태": d["status"], "전체사고건수": d["acc_all"], "피보험자사고건수": d["acc_ins"],
            "지급액합계_천원": d["paid"], "보유증권수": d["policies"], "연결인원_1단계": d["links"]["d1"],
            "지표": [{"지표": i["name"], "집계대상": i["what"], "집계범위": SCOPE[i["key"]], "값": i["value"], "단위": i["unit"], "단계": i["level"],
                    "주의기준값": i["caution"], "위험기준값": i["danger"], "같거나많은인원": i["ge"], "비교대상": f'{i["base_name"]} {i["base"]:,}명'}
                   for i in d["items"]],
            "상태규칙": rule_text(), "용어": METRIC_TERMS}


def payment_history(join_sn, start_ym=None, end_ym=None, recent_years=0, recent_months=0):
    """recent_years·recent_months 를 주면 기준월에서 거슬러 그만큼. 둘을 같이 주면 더한다. 조회 대상의 지표 값·단계를 같이 준다."""
    if recent_years < 0 or recent_months < 0:
        return {"조회대상": join_sn, "오류": "최근 기간은 0 이상의 숫자"}
    out = history(join_sn, start_ym or None, end_ym or None, (recent_years * 12 + recent_months) or None)
    if not out or "오류" in out:
        return out
    e, rows = evaluate(join_sn), out.pop("청구")
    return {**out, "상태": e["status"], "지표": _indicators(e), "지표안내": MARKS, "용어": HISTORY_TERMS, "청구": rows}


def criteria_table():
    """기준표: 지표별 주의·위험 기준값과 해당 인원, 상태별 인원."""
    s = stats()
    return {"기준월": period.ym_fmt(s["base_ym"]), "지표기간": " ~ ".join(period.ym_fmt(x) for x in period.window()),
            "상태규칙": rule_text(), "주의겹침기준": s["overlap"], "전체인원": s["total"], "상태별인원": s["counts"], "용어": TERMS,
            "지표": [{"key": i["key"], "지표": i["name"], "집계대상": i["what"], "집계범위": SCOPE[i["key"]], "단위": i["unit"],
                    "주의기준값": i["caution"], "위험기준값": i["danger"], "주의인원": i["caution_n"], "위험인원": i["danger_n"]}
                   for i in s["items"]]}


def _find_item(items, word):
    """지표를 key 나 이름으로 찾는다. 이름은 일부만 말해도 하나로 좁혀지면 받는다."""
    w = str(word or "").replace(" ", "")
    hit = [c for c in items if w in (c["key"], c["name"].replace(" ", ""))]
    if not hit and w:
        hit = [c for c in items if w in c["name"].replace(" ", "")]
    return hit[0] if len(hit) == 1 else None


def criteria_change(changes=None, overlap=None, apply=False, user_id=None):
    """말한 기준값만 바꾼다. 말하지 않은 지표와 값은 그대로 둔다. apply 가 아니면 저장하지 않고 바뀔 인원만 계산한다."""
    cur = criteria.load()
    items, diff = [], []
    for ch in changes or []:
        c = _find_item(cur["items"], ch.get("key"))
        if not c:
            return {"오류": f'지표를 찾지 못함: {ch.get("key")}', "지표목록": [f'{x["key"]} ({x["name"]})' for x in cur["items"]]}
        new = {"key": c["key"]}
        for field, label in (("caution", "주의기준값"), ("danger", "위험기준값")):
            new[field] = c[field] if ch.get(field) is None else ch[field]
            if new[field] != c[field]:
                diff.append({"지표": c["name"], "항목": label, "이전": c[field], "이후": new[field]})
        items.append(new)
    if overlap is not None and overlap != cur["overlap"]:
        diff.append({"지표": "(전체)", "항목": "주의겹침기준", "이전": cur["overlap"], "이후": overlap})
    if not diff:
        return {"오류": "바꿀 값이 없음. 지금 기준값과 다른 값을 changes 나 overlap 으로 준다."}
    try:
        new_crit = criteria.merge({"items": items, "overlap": overlap})
    except (ValueError, TypeError) as e:
        return {"오류": str(e)}
    before, after = stats()["counts"], stats(new_crit)["counts"]
    if apply:
        criteria.save(new_crit, user_id)
    return {"적용": bool(apply), "바뀐기준": diff, "상태별인원": {"이전": before, "이후": after},
            "안내": "저장함. 화면과 모든 조회에 바로 반영된다." if apply else "미리보기다. 저장하지 않았다. 저장하려면 같은 값에 apply=true 로 다시 부른다."}
