"""조회용 SQLite(data/app.db) 접근. SQL은 이 파일에만 둔다.

표는 scripts/build_db.py 가 만든다: person, claim, claim_pol, edge, loop_member.
바뀌지 않는 자료(사람, 연결선)는 한 번 읽어 메모리에 둔다.
"""
import sqlite3
from collections import defaultdict
from functools import lru_cache

from app import config


def connect():
    c = sqlite3.connect(config.DB)
    c.row_factory = sqlite3.Row
    return c


def _rows(sql, args=()):
    c = connect()
    try:
        return [dict(r) for r in c.execute(sql, args)]
    finally:
        c.close()


def _marks(items):
    return ",".join("?" * len(items)) or "null"


@lru_cache(maxsize=None)
def data_range():
    """자료에 들어 있는 사고월의 (처음, 끝)."""
    r = _rows("select min(accd_dt) lo, max(accd_dt) hi from claim")[0]
    return r["lo"], r["hi"]


@lru_cache(maxsize=None)
def people():
    return {r["join_sn"]: r for r in _rows("select * from person")}


@lru_cache(maxsize=None)
def edges():
    """사고로 이어진 사람 쌍(피보험자 src -> 피해자 dst). 자동차 사고에서만 생긴다."""
    return _rows("select * from edge order by accd_dt, accd_sn")


def metric_counts(cut, late_months):
    """사람별 지표 집계(피보험자 청구). cut 보다 뒤 사고월만 지표 기간으로 센다."""
    return _rows("""select join_sn,
        count(distinct case when is_auto=1 and accd_dt>:cut then accd_sn end) auto_acc,
        count(distinct accd_sn) acc_ins,
        count(distinct case when exempt=1 and accd_dt>:cut then accd_sn||'-'||req_sn end) exempt,
        count(distinct case when denied=1 and accd_dt>:cut then accd_sn||'-'||req_sn end) denied,
        count(distinct case when is_auto=1 and lag>=:late and accd_dt>:cut then accd_sn end) late,
        count(distinct case when unrepaired=1 and accd_dt>:cut then accd_sn end) unrepaired,
        count(distinct case when dlq_before=1 and accd_dt>:cut then accd_sn end) dlq,
        sum(paid) paid
        from claim where role='피보험자' group by join_sn""", {"cut": cut, "late": late_months})


def accident_counts():
    """사람별 전체 사고 건수(역할 구분 없이)."""
    return {r["join_sn"]: r["n"] for r in _rows("select join_sn, count(distinct accd_sn) n from claim group by 1")}


def early_policy_counts(months):
    """가입 후 months 개월 안에 사고가 난 증권 수(자동차·여행자보험 제외)."""
    return {r["join_sn"]: r["n"] for r in _rows(
        "select join_sn, count(distinct pol_sn) n from claim_pol where ins_gbn not in ('17','14') and gap between 0 and ? group by 1", (months,))}


def early_policies(join_sn, months):
    out = _rows("""select pol_sn, ins_gbn, cncls_dt, min(accd_sn) accd_sn, min(gap) gap from claim_pol
        where join_sn=? and ins_gbn not in ('17','14') and gap between 0 and ? group by pol_sn order by cncls_dt""", (join_sn, months))
    for r in out:
        hit = _rows("select accd_dt from claim where accd_sn=? and join_sn=?", (r["accd_sn"], join_sn))
        r["accd_dt"] = hit[0]["accd_dt"] if hit else ""
    return out


def pays(keys):
    """청구들의 지급 내역. keys: (사고번호, 청구번호) 목록 -> {(사고번호, 청구번호): [줄]}."""
    out, accs = defaultdict(list), sorted({a for a, _ in keys})
    for i in range(0, len(accs), 500):
        part = accs[i:i + 500]
        for r in _rows(f"select * from pay where accd_sn in ({_marks(part)}) order by accd_sn, req_sn, first_dt, pol_sn, resn", part):
            out[(r["accd_sn"], r["req_sn"])].append(r)
    return out


def claims(join_sn, start="000000", end="999999"):
    return _rows("select * from claim where join_sn=? and accd_dt between ? and ? order by accd_dt desc, accd_sn", (join_sn, start, end))


def victims(join_sn):
    """이 사람이 피보험자인 사고별 피해자."""
    out = defaultdict(list)
    for r in _rows("select accd_sn, dst from edge where src=?", (join_sn,)):
        out[r["accd_sn"]].append(r["dst"])
    return out


def loops_of(ids):
    """ids 중 누구라도 든 반복 관계 묶음별 구성 인원."""
    ids = list(ids)
    out = defaultdict(list)
    for r in _rows(f"""select loop_id, join_sn from loop_member
        where loop_id in (select loop_id from loop_member where join_sn in ({_marks(ids)})) order by 1, 2""", ids):
        out[r["loop_id"]].append(r["join_sn"])
    return dict(out)


def loop_edges(join_sn):
    """이 사람이 든 반복 관계 묶음의 선."""
    loops = list(loops_of([join_sn]))
    return _rows(f"select * from edge where loop_id in ({_marks(loops)}) order by accd_dt", loops)
