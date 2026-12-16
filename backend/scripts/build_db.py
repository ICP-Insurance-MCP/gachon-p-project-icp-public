"""모의DB(CSV) -> 조회용 SQLite(data/app.db).

사용: uv run python -m scripts.build_db [모의DB 폴더]
표준 라이브러리만 쓴다. 원본 CSV는 바꾸지 않는다.

조회용 테이블
  person     사람(출생연도·성별·보유 증권 수·관계 그룹·합성 여부: 1 합성 인물, 2 합성 사고가 붙은 모의DB 인물)
  claim      사람-청구 한 줄(역할, 사고월, 보험종류, 심사결과, 지급액 등)
  claim_pol  청구에 걸린 증권별 가입~사고 간격(조기 청구 기준용)
  pay        청구의 지급 내역. 증권·피해자·지급사유·심사결과마다 한 줄(지급월이 여러 번이면 건수·첫·끝 지급월·금액 합).
             같은 지급월에 심사결과가 둘 이상이면 금액을 나눌 수 없어 심사결과를 함께 적는다(judg='11,12')
  edge       사고로 이어진 사람 쌍(피보험자 -> 피해자). loop_id 가 있으면 반복 관계에 든 선
  loop_member 반복 관계(같은 사람들이 다른 사고로 다시 만난 묶음)별 구성 인원
"""
import csv
import os
import sqlite3
import sys
from collections import defaultdict

from app import config
from scripts.loops import find_loops, groups
try:
    from scripts.synthetic import add_synthetic   # 합성 사례(이 저장소에는 없다). 있으면 끼워 넣는다
except ImportError:
    add_synthetic = None

SRC = sys.argv[1] if len(sys.argv) > 1 else str(config.SOURCE_DIR)
OUT = str(config.DB)

RAW = {
    "accd": "SDB1_I_PT_ACCD.csv",
    "cont": "SDB1_I_PT_CONT.csv",
    "pmnt": "SDB1_I_PT_PMNT.csv",
    "dtl": "SDB1_I_PT_PMNTDTL.csv",
    "vctm": "SDB1_I_PT_VCTM.csv",
    "rlps": "SDB1_I_CT_RLPS.csv",
    "pid": "SDB1_A_ID.csv",
    "dlq": "SDB1_A_DLQ.csv",
}


def load(con, name, fname):
    with open(os.path.join(SRC, fname), encoding="utf-8-sig", newline="") as f:
        rd = csv.reader(f)
        cols = next(rd)
        con.execute(f"create table raw_{name} ({','.join(c + ' text' for c in cols)})")
        con.executemany(f"insert into raw_{name} values ({','.join('?' * len(cols))})", rd)
    con.execute(f"alter table raw_{name} add column synthetic int default 0")


def ym(s):
    """YYYYMM -> 개월 수. 특수값은 None."""
    if not s or len(s) != 6 or not s.isdigit():
        return None
    y, m = int(s[:4]), int(s[4:])
    if y < 1950 or y > 2030 or not 1 <= m <= 12:
        return None
    return y * 12 + m


# ---------------------------------------------------------------- 조회용 테이블
def build(con):
    cur = con.cursor()
    # 청구별 계약: 자동차 여부, 대표 보험종류
    contd = defaultdict(list)
    for a, r, pol, gbn, cncls in cur.execute("select ACCD_SN,REQ_SN,POL_SN,INS_GBN_CD,CT_CNCLS_DT from raw_cont"):
        contd[(a, r)].append((pol, gbn, cncls))
    # 청구별 심사결과·지급사유
    judg, resn = defaultdict(set), defaultdict(set)
    for a, r, rc, jc in cur.execute("select ACCD_SN,REQ_SN,PMNT_RESN_CD,PMNT_JDGMNT_CD from raw_pmnt"):
        judg[(a, r)].add(jc)
        resn[(a, r)].add(rc)
    # 청구별 지급액(양수 합), 미수선수리비 여부
    paid, unrep = defaultdict(int), set()
    for a, r, dcd, amt in cur.execute("select ACCD_SN,REQ_SN,PMNT_RESN_DTL_CD,PMNT_AMT from raw_dtl"):
        try:
            v = int(float(amt))
        except ValueError:
            v = 0
        if v > 0:
            paid[(a, r)] += v
            if dcd == "15":
                unrep.add((a, r))
    # 청구의 지급 내역: 원본 지급 줄은 청구 × 증권 × 피해자 × 지급사유 × 지급월 마다 심사결과 하나. 금액은 세부 표에서 같은 열로 잇는다
    amt, unrep_k = defaultdict(int), set()
    for a, r, pol, vsn, rc, dt, dcd, v in cur.execute("select ACCD_SN,REQ_SN,POL_SN,VCTM_SN,PMNT_RESN_CD,PMNT_DT,PMNT_RESN_DTL_CD,PMNT_AMT from raw_dtl"):
        try:
            v = int(float(v))
        except ValueError:
            v = 0
        if v > 0:
            amt[(a, r, pol, vsn, rc, dt)] += v
            if dcd == "15":
                unrep_k.add((a, r, pol, vsn, rc, dt))
    gbn_of = {(a, r, pol): g for a, r, pol, g in cur.execute("select ACCD_SN,REQ_SN,POL_SN,INS_GBN_CD from raw_cont")}
    victim = {(a, r, v): j for a, r, v, j in cur.execute("select ACCD_SN,REQ_SN,VCTM_SN,JOIN_SN from raw_vctm")}
    month = defaultdict(set)   # (청구, 증권, 피해자, 지급사유, 지급월) -> 심사결과들. 같은 달에 둘 이상이면 금액을 나눌 수 없어 함께 둔다
    syn_of = {}
    for a, r, pol, vsn, rc, dt, jc, syn in cur.execute("select ACCD_SN,REQ_SN,POL_SN,VCTM_SN,PMNT_RESN_CD,PMNT_DT,PMNT_JDGMNT_CD,synthetic from raw_pmnt"):
        month[(a, r, pol, vsn, rc, dt)].add(jc)
        syn_of[(a, r)] = syn
    pay = {}
    for (a, r, pol, vsn, rc, dt), js in month.items():
        x = pay.setdefault((a, r, pol, vsn, rc, ",".join(sorted(js))), {"n": 0, "lo": dt, "hi": dt, "amt": 0, "unrep": 0, "syn": syn_of[(a, r)]})
        x["n"] += 1
        x["lo"], x["hi"] = min(x["lo"], dt), max(x["hi"], dt)
        x["amt"] += amt.get((a, r, pol, vsn, rc, dt), 0)
        x["unrep"] |= int((a, r, pol, vsn, rc, dt) in unrep_k)
    cur.execute("create table pay (accd_sn text, req_sn text, pol_sn text, ins_gbn text, victim text, resn text, judg text, "
                "n int, first_dt text, last_dt text, amt int, unrepaired int, synthetic int)")
    cur.executemany("insert into pay values (" + ",".join("?" * 13) + ")",
                    [(a, r, pol, gbn_of.get((a, r, pol), ""), victim.get((a, r, vsn), "0"), rc, jc, x["n"], x["lo"], x["hi"], x["amt"], x["unrep"], x["syn"])
                     for (a, r, pol, vsn, rc, jc), x in sorted(pay.items())])
    # 사고 전 카드 연체(카드대금 0104, 카드론 0103): 등록월 < 사고월, 해제 전
    dlq = defaultdict(set)
    for j, cd, rg, rl in cur.execute("select distinct JOIN_SN,DLQ_CD_1,DLQ_RGST_DT,RLS_DT from raw_dlq where DLQ_CD_1 in ('0103','0104')"):
        dlq[j].add((ym(rg), ym(rl)))

    cur.execute("""create table claim (join_sn text, role text, accd_sn text, req_sn text, sctr text,
        accd_dt text, rpt_dt text, lag int, ins_gbn text, is_auto int, drv_rltn text, resn text, judg text,
        denied int, exempt int, paid int, unrepaired int, dlq_before int, synthetic int)""")
    cur.execute("create table claim_pol (join_sn text, accd_sn text, req_sn text, pol_sn text, ins_gbn text, cncls_dt text, gap int)")
    cur.execute("create table edge (src text, dst text, accd_sn text, accd_dt text, synthetic int, loop_id int)")
    cur.execute("create table loop_member (loop_id int, join_sn text)")

    insured = defaultdict(set)   # 청구 -> 피보험자
    meta = {}
    rows, pols = [], []
    for j, sctr, a, r, adt, rdt, drv, syn in cur.execute(
            "select JOIN_SN,SCTR_CD,ACCD_SN,REQ_SN,ACCD_DT,FST_RPT_DT,IN_DRV_RLTN_CD,synthetic from raw_accd where JOIN_SN<>'0'").fetchall():
        k = (a, r)
        cs = contd.get(k, [])
        gbns = {c[1] for c in cs}
        is_auto = 1 if "17" in gbns else 0
        gbn = "17" if is_auto else (min(gbns) if gbns else "99")
        am, rm = ym(adt), ym(rdt)
        lag = (rm - am) if am and rm else None
        js = judg.get(k, set())
        d = 0
        if paid.get(k, 0) > 0 and am:
            d = 1 if any(rg and rg < am and (rl is None or rl >= am) for rg, rl in dlq.get(j, ())) else 0
        rows.append((j, "피보험자", a, r, sctr, adt, rdt, lag, gbn, is_auto, drv, ",".join(sorted(resn.get(k, ()))),
                     ",".join(sorted(js)), int("03" in js), int("13" in js), paid.get(k, 0), int(k in unrep), d, syn))
        insured[k].add(j)
        meta[k] = (adt, gbn, is_auto, sctr, syn)
        for pol, g, cn in cs:
            cm = ym(cn)
            pols.append((j, a, r, pol, g, cn, (am - cm) if am and cm else None))
    # 피해자 역할(식별되는 사람, 본인 제외) + 관계
    edges = set()
    for a, r, j, syn in cur.execute("select distinct ACCD_SN,REQ_SN,JOIN_SN,synthetic from raw_vctm where JOIN_SN<>'0'").fetchall():
        k = (a, r)
        if k not in meta or j in insured[k]:
            continue
        adt, gbn, is_auto, sctr, _ = meta[k]
        js = judg.get(k, set())
        rows.append((j, "피해자", a, r, sctr, adt, adt, 0, gbn, is_auto, "", ",".join(sorted(resn.get(k, ()))),
                     ",".join(sorted(js)), 0, 0, paid.get(k, 0), 0, 0, syn))
        if is_auto:
            for i in insured[k]:
                edges.add((i, j, a, adt, syn))
    cur.executemany("insert into claim values (" + ",".join("?" * 19) + ")", rows)
    cur.executemany("insert into claim_pol values (?,?,?,?,?,?,?)", pols)

    comp = groups(edges)                         # 사람 -> 관계 그룹 번호
    loop_people, loop_of_line = find_loops(edges)   # 반복 관계 묶음
    loop_size = defaultdict(int)
    for i, ps in loop_people.items():
        for j in ps:
            loop_size[j] = max(loop_size[j], len(ps))
    erow = []
    for s, d, a, adt, syn in sorted(edges):
        l1, l2 = loop_of_line.get(frozenset(("p" + s, "a" + a))), loop_of_line.get(frozenset(("p" + d, "a" + a)))
        erow.append((s, d, a, adt, syn, l1 if l1 and l1 == l2 else None))
    cur.executemany("insert into edge values (?,?,?,?,?,?)", erow)
    cur.executemany("insert into loop_member values (?,?)", [(i, j) for i, ps in loop_people.items() for j in ps])

    owned = dict(cur.execute("select JOIN_SN,count(distinct POL_SN) from raw_rlps where CT_RLPS_GBN_CD='I' and JOIN_SN<>'0' group by 1"))
    ident = {j: (b, g, s) for j, b, g, s in cur.execute("select JOIN_SN,BTH_YR,GENDER,synthetic from raw_pid")}
    cur.execute("create table person (join_sn text primary key, birth_yr text, gender text, policies int, group_id int, group_size int, loop_size int, synthetic int)")
    gsize = defaultdict(int)
    for g in comp.values():
        gsize[g] += 1
    prow = []
    mixed = {j for (j,) in cur.execute("select distinct join_sn from claim where synthetic=1")}   # 합성 사고에 나오는 사람
    for (j,) in cur.execute("select distinct join_sn from claim").fetchall():
        b, g, s = ident.get(j, ("", "", 0))
        gi = comp.get(j)
        prow.append((j, b, g, owned.get(j, 0), gi, gsize.get(gi, 0), loop_size.get(j, 0), 1 if int(s or 0) else (2 if j in mixed else 0)))
    cur.executemany("insert into person values (?,?,?,?,?,?,?,?)", prow)
    for t, c in (("claim", "join_sn"), ("claim", "accd_sn"), ("pay", "accd_sn"), ("claim_pol", "join_sn"), ("edge", "src"), ("edge", "dst"), ("person", "group_id"), ("loop_member", "join_sn")):
        cur.execute(f"create index ix_{t}_{c} on {t}({c})")
    for name in RAW:
        cur.execute(f"drop table raw_{name}")
    con.commit()
    con.execute("vacuum")


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)
    con = sqlite3.connect(OUT)
    for name, fname in RAW.items():
        load(con, name, fname)
        print("읽음", fname)
    if add_synthetic:
        add_synthetic(con)
    build(con)
    for t in ("person", "claim", "claim_pol", "pay", "edge", "loop_member"):
        print(t, con.execute(f"select count(*) from {t}").fetchone()[0])
    print("합성 인물", con.execute("select count(*) from person where synthetic=1").fetchone()[0],
          "/ 합성 사고가 붙은 모의DB 인물", con.execute("select count(*) from person where synthetic=2").fetchone()[0],
          "/ 합성 사고", con.execute("select count(distinct accd_sn) from claim where synthetic=1").fetchone()[0])
    print("순환(3명 이상)", con.execute("select count(*) from person where loop_size>=3").fetchone()[0],
          "/ 반복 쌍", con.execute("select count(*) from person where loop_size=2").fetchone()[0])
    print("만듦", OUT)


if __name__ == "__main__":
    main()
