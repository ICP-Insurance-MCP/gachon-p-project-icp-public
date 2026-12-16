"""기준표: 지표별 주의·위험 기준값과 겹침 규칙. 처음 값은 criteria.json, 저장한 값은 서비스 DB에 한 줄씩 쌓는다."""
import copy
import json

from app import config
from app.data import store

_state = {"crit": None, "version": 0}   # version 은 저장할 때마다 올라간다(상태 계산 결과를 새로 만들 신호)


def load():
    if _state["crit"] is None:
        body = store.latest_criteria()
        if body is None and config.CRITERIA_OLD and config.CRITERIA_OLD.exists():   # 서비스 DB를 두기 전에 바꾼 기준값을 첫 줄로 옮긴다
            body = config.CRITERIA_OLD.read_text(encoding="utf-8")
            store.add_criteria(body)
        if body is None:   # 저장한 적 없으면 처음 값
            body = config.CRITERIA_DEFAULT.read_text(encoding="utf-8")
        _state["crit"] = json.loads(body)
    return _state["crit"]


def version():
    return _state["version"]


def find(key):
    return next((c for c in load()["items"] if c["key"] == key), None)


def _num(v, allow_none=False):
    if v in (None, "") and allow_none:
        return None
    n = int(v)
    if n < 1:
        raise ValueError("기준값은 1 이상의 정수")
    return n


def merge(change):
    """화면에서 온 기준값(주의·위험·겹침 수)만 받아 지금 기준표에 얹은 사본을 돌려준다. 맞지 않으면 ValueError."""
    crit = copy.deepcopy(load())
    new = {i["key"]: i for i in (change or {}).get("items", [])}
    for c in crit["items"]:
        n = new.get(c["key"])
        if not n:
            continue
        c["caution"], c["danger"] = _num(n.get("caution"), True), _num(n.get("danger"))
        if c["caution"] is not None and c["caution"] >= c["danger"]:
            raise ValueError(f'{c["name"]}: 주의 기준값은 위험 기준값보다 작아야 함')
    if (change or {}).get("overlap") not in (None, ""):
        crit["overlap"] = _num(change["overlap"])
    return crit


def save(crit, user_id=None):
    """새 기준표를 한 줄 더한다. 이전 줄은 이력으로 남는다."""
    store.add_criteria(json.dumps(crit, ensure_ascii=False), user_id)
    _state["crit"] = None
    _state["version"] += 1
