"""상태 규칙.

지표마다 주의 기준값과 위험 기준값이 있다. 값이 위험 기준값 이상이면 그 지표는 위험, 주의 기준값 이상이면 주의.
종합 상태는 지표별 상태 중 가장 높은 단계. 주의 지표가 overlap 개 이상이면 위험으로 올린다.
가중치 합산은 쓰지 않는다(모의DB에 정답이 없어 가중치를 정할 근거가 없다).
"""
from app.domain import criteria, period
from app.domain.metrics import metrics

STATUS = ["정상", "주의", "위험"]
_saved = {"version": None, "status": None}


def level(value, crit):
    """지표 한 개의 단계(0 정상, 1 주의, 2 위험)."""
    if value >= crit["danger"]:
        return 2
    if crit["caution"] is not None and value >= crit["caution"]:
        return 1
    return 0


def overall(levels, overlap):
    """지표별 단계 목록에서 종합 상태."""
    if 2 in levels or levels.count(1) >= overlap:
        return 2
    return 1 if 1 in levels else 0


def statuses(crit=None):
    """모든 사람의 종합 상태. crit 을 주면(미리보기) 그 기준으로 새로 계산하고, 안 주면 저장된 기준표 결과를 재사용한다."""
    if crit is None and _saved["version"] == criteria.version() and _saved["status"] is not None:
        return _saved["status"]
    cr = crit or criteria.load()
    out = {j: overall([level(v[c["key"]], c) for c in cr["items"]], cr["overlap"]) for j, v in metrics().items()}
    if crit is None:
        _saved.update(version=criteria.version(), status=out)
    return out


def evaluate(join_sn, crit=None):
    """한 사람의 지표별 값·단계와 종합 상태."""
    cr, m = crit or criteria.load(), metrics().get(join_sn)
    if m is None:
        return None
    items = [{**c, "value": m[c["key"]], "level": STATUS[level(m[c["key"]], c)]} for c in cr["items"]]
    lv = [STATUS.index(i["level"]) for i in items]
    return {"status": STATUS[overall(lv, cr["overlap"])], "items": items, "n_danger": lv.count(2), "n_caution": lv.count(1),
            "reasons": [{"key": i["key"], "name": i["name"], "value": i["value"], "unit": i["unit"], "level": i["level"]}
                        for i in sorted(items, key=lambda i: -STATUS.index(i["level"])) if i["level"] != "정상"],
            "overlap": cr["overlap"], "metrics": m}


def stats(crit=None):
    """상태별 인원과 지표별 해당 인원. 기준표 화면에서 기준값을 정할 때 본다."""
    cr, m = crit or criteria.load(), metrics()
    counts = [0, 0, 0]
    for v in statuses(crit).values():
        counts[v] += 1
    items = []
    for c in cr["items"]:
        vals = [v[c["key"]] for v in m.values()]
        dist = {t: n for t in range(1, 10) if (n := sum(1 for x in vals if x >= t))}
        danger = sum(1 for x in vals if x >= c["danger"])
        caution = sum(1 for x in vals if x >= c["caution"]) - danger if c["caution"] is not None else None
        items.append({**c, "caution_n": caution, "danger_n": danger, "dist": dist})
    return {"total": len(m), "auto_people": sum(1 for v in m.values() if v["auto_acc"] > 0),
            "counts": {"정상": counts[0], "주의": counts[1], "위험": counts[2]}, "overlap": cr["overlap"], "items": items,
            "base_ym": period.base_ym(), "window": period.window_dict()}


def rule_text(crit=None):
    return f'지표별 상태 중 최고 단계. 주의 지표 {(crit or criteria.load())["overlap"]}개 이상이면 위험.'


def crit_text(item):
    c = f'주의 {item["caution"]}{item["unit"]} 이상 · ' if item["caution"] is not None else ""
    return f'{c}위험 {item["danger"]}{item["unit"]} 이상'


def explain(join_sn):
    """규칙으로 만든 설명 문장. 에이전트 답의 뼈대이자 평가 정답의 기준."""
    e = evaluate(join_sn)
    say = lambda lv: ", ".join(f'{i["name"]} {i["value"]}{i["unit"]}({crit_text(i)})' for i in e["items"] if i["level"] == lv)
    lines = [f'상태는 {e["status"]}입니다.']
    if e["n_danger"]:
        lines.append(f'위험 지표 {e["n_danger"]}개: {say("위험")}.')
    if e["n_caution"]:
        lines.append(f'주의 지표 {e["n_caution"]}개: {say("주의")}.')
    if e["status"] == "위험" and not e["n_danger"]:
        lines.append(f'주의 지표가 {e["overlap"]}개 이상이라 위험으로 표시합니다.')
    if not e["n_danger"] and not e["n_caution"]:
        lines.append("해당 지표가 없습니다.")
    lines.append("조회 지표의 요약이며 보험사기 여부를 판단하지 않습니다.")
    return lines
