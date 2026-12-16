"""위험 지표 리포트 PDF. 화면과 같은 계산(app.domain)의 값을 그대로 쓴다.

HTML을 만든 뒤 설치된 Chrome 으로 PDF로 바꾼다(추가 설치 없음).
"""
import datetime
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict

from app import config
from app.domain.borrower import detail
from app.domain.graph import graph
from app.domain.history import history, pay_text
from app.domain.metrics import averages
from app.domain.status import STATUS, explain
from app.report.charts import bar, chart_compare, chart_network, chart_rank, e, rank_items, ymf

CHROME = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "",
]

CSS = """
@page{size:A4;margin:14mm 14mm 17mm;
@bottom-left{content:"조회 지표이며 보험사기 여부를 판단하지 않습니다. 사실관계 확인과 판단은 보험사 조사 부서의 일입니다.";font-family:Pretendard,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;font-size:8pt;color:#6e7078}
@bottom-right{content:counter(page) " / " counter(pages);font-family:Pretendard,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;font-size:8pt;color:#6e7078}}
*{box-sizing:border-box}
body{font-family:Pretendard,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;font-size:10pt;line-height:1.5;color:#1e1f22;margin:0}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:16pt;padding-bottom:8pt;border-bottom:1.5pt solid #1e1f22;margin-bottom:10pt}
h1{font-size:18pt;line-height:1.25;margin:0}
.who{font-size:10.5pt;margin-top:2pt}
.meta{display:grid;grid-template-columns:auto auto;gap:0 8pt;color:#6e7078;font-size:8.5pt;line-height:1.4}
.meta b{color:#1e1f22;font-weight:500}
h2{font-size:12pt;margin:13pt 0 5pt;break-after:avoid}
h3{font-size:9.5pt;margin:8pt 0 4pt;break-after:avoid}
.keep{break-inside:avoid}
.top{display:flex;gap:8pt}
.box{border:1pt solid #dee0e7;border-radius:6pt;padding:8pt 10pt;flex:1}
.box .lb{color:#6e7078;font-size:8.5pt}
.grade{font-size:20pt;font-weight:700;line-height:1.3}
.s2{color:#d21b1b}.s1{color:#8a6a00}.s0{color:#53545c}
.say{border-left:3pt solid #0c5dde;background:#f3f7fd;padding:7pt 10pt;margin-top:8pt;font-size:9.5pt}
.say p{margin:0 0 2pt}
table{width:100%;border-collapse:collapse;font-size:9.5pt}
thead{display:table-header-group}
th{background:#f1f2f6;text-align:left;padding:4pt 6pt;border-bottom:1pt solid #c5c7d2;font-weight:600;white-space:nowrap}
td{padding:3.5pt 6pt;border-bottom:.5pt solid #dee0e7;vertical-align:top}
tr{break-inside:avoid}
.n{text-align:right;white-space:nowrap}
.ind td{vertical-align:middle;padding:2.5pt 6pt;line-height:1.35}
.ind svg{display:block}
.what{color:#6e7078;font-size:8pt;line-height:1.3}
.hit{color:#d21b1b;font-weight:700}.warn{color:#7a5d00;font-weight:700}.none{color:#9a9ca5}
.fig{border:1pt solid #dee0e7;border-radius:6pt;padding:7pt 10pt;margin-bottom:6pt;break-inside:avoid}
.fig b{font-size:9.5pt}
.cap{color:#6e7078;font-size:8pt;margin-top:3pt}
.two{display:flex;gap:8pt}.two .fig{flex:1}
"""

won = lambda k: f"{(k or 0) * 1000:,}원"


def collect(join_sn):
    """리포트 한 부에 필요한 것 전부."""
    d = detail(join_sn)
    if not d:
        return None
    hist = history(join_sn)
    by = defaultdict(lambda: {"건수": 0, "지급액_천원": 0, "부지급": 0, "면책": 0})
    for x in hist["청구"]:
        if x["역할"] != "피보험자":
            continue
        b = by[x["보험종류"]]
        b["건수"] += 1
        b["지급액_천원"] += x["지급액_천원"]
        b["부지급"] += x["부지급"]
        b["면책"] += x["면책"]
    return {**d, "by_line": [{"보험종류": k, **v} for k, v in sorted(by.items(), key=lambda kv: -kv[1]["건수"])],
            "history": hist["청구"], "graph": graph(join_sn), "explain": explain(join_sn), "avg": averages()}


def build_html(join_sn, viewer="test"):
    d = collect(join_sn)
    if not d:
        return None
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    crit = lambda i: (f'{i["caution"]}{e(i["unit"])}' if i["caution"] is not None else "-", f'{i["danger"]}{e(i["unit"])}')
    level = {"위험": '<span class="hit">위험</span>', "주의": '<span class="warn">주의</span>', "정상": '<span class="none">해당 없음</span>'}
    rows_ind = "".join(
        f'<tr><td>{e(i["name"])}<div class="what">{e(i["what"])}</div></td><td class="n"><b>{i["value"]}{e(i["unit"])}</b></td><td>{bar(i)}</td>'
        f'<td class="n">{crit(i)[0]}</td><td class="n">{crit(i)[1]}</td><td>{level[i["level"]]}</td></tr>'
        for i in d["items"])
    rows_line = "".join(
        f'<tr><td>{e(b["보험종류"])}</td><td class="n">{b["건수"]}</td><td class="n">{won(b["지급액_천원"])}</td>'
        f'<td class="n">{b["부지급"] or "-"}</td><td class="n">{b["면책"] or "-"}</td></tr>' for b in d["by_line"])
    g = d["graph"]
    rel = ""
    if g["total"]:
        cnt = " · ".join(f"{k}단계 {v}명" for k, v in g["counts"].items() if v) + f' · {g["depth"]}단계까지 합계 {g["total"]}명'
        near = [x for ed in g["edges"] if ed["hop"] <= 1 for x in ed["accidents"]]
        rel = (f'<div class="keep"><h2>연결 관계</h2><p style="margin:0 0 6pt">연결 인원 {e(cnt)}</p><div class="fig">{chart_network(g, join_sn)}'
               '<div class="cap">1단계 연결. 화살표는 피보험자에서 피해자 방향, 글자는 사고월. 빨간 선은 반복 관계, 파란 테두리는 조회 대상.</div></div></div>'
               '<table><thead><tr><th>사고월</th><th>피보험자</th><th>피해자</th><th>사고번호</th><th>반복 관계</th></tr></thead>' +
               "".join(f'<tr><td>{ymf(x["accd_dt"])}</td><td>{e(x["src"])}</td><td>{e(x["dst"])}</td><td>{e(x["accd_sn"])}</td><td>{"해당" if x["loop"] else "-"}</td></tr>'
                       for x in sorted(near, key=lambda x: x["accd_dt"])) + "</table>")
    hist = d["history"][:30]
    avg, top3 = d["avg"], rank_items(d["items"])
    cnt1 = lambda v: f"{v:.1f}건" if v % 1 else f"{v:.0f}건"
    man = lambda v: f"{v / 10:,.0f}만원"
    compare = chart_compare([("자동차 사고", d["auto_acc"], avg["auto_acc"], cnt1), ("전체 사고", d["acc_all"], avg["acc_all"], cnt1),
                             ("지급액 합계", d["paid"] or 0, avg["paid"], man)])
    rank = (chart_rank(top3) + '<div class="cap">색 부분은 조회 대상보다 값이 작은 사람의 비율. 많이 찰수록 드문 값.</div>') if top3 else "<p class='cap'>값이 있는 지표 없음</p>"

    def mark(h):
        t = []
        if h["미수선수리비"]:
            t.append("미수선")
        if (h["접수지연개월"] or 0) >= config.LATE_MONTHS:
            t.append(f'접수 {h["접수지연개월"]}개월 뒤')
        if h["연체중"]:
            t.append("연체 중")
        return ", ".join(t) or "-"

    rows_hist = "".join(
        f'<tr><td>{ymf(h["사고월"])}</td><td>{e(h["역할"])}</td><td>{e(h["보험종류"])}</td><td>{e(pay_text(h))}</td>'
        f'<td class="n">{won(h["지급액_천원"])}</td><td>{e(mark(h))}</td></tr>' for h in hist)
    more = f'<p class="meta">전체 {len(d["history"])}건 중 최근 30건 수록</p>' if len(d["history"]) > 30 else ""
    hits = f'위험 지표 {d["n_danger"]}개 · 주의 지표 {d["n_caution"]}개' if d["n_danger"] + d["n_caution"] else "해당 지표 없음"
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>위험 지표 리포트 {e(join_sn)}</title><style>{CSS}</style></head><body>
<div class="head">
  <div><h1>위험 지표 리포트</h1><div class="who">차주 <b>{e(join_sn)}</b></div></div>
  <div class="meta"><span>작성</span><b>{now} · {e(viewer)}</b><span>지표 기간</span><b>{ymf(d["window"]["start"])} ~ {ymf(d["window"]["end"])} (기준월 {ymf(d["base_ym"])})</b></div>
</div>
<div class="top">
  <div class="box"><div class="lb">상태</div><div class="grade s{STATUS.index(d["status"])}">{d["status"]}</div>{e(hits)}</div>
  <div class="box"><div class="lb">조회 대상</div>차주번호 {e(join_sn)}<br>출생연도 {e(d["birth_yr"] or "-")} · 성별 {e(d["gender"] or "-")}<br>보유 증권 {d["policies"]}개</div>
  <div class="box"><div class="lb">사고와 연결</div>사고 {d["acc_all"]}건 · 자동차(피보험자) {d["auto_acc"]}건<br>지급액 합계 {won(d["paid"])}<br>연결 인원 {str(g["total"]) + "명" if g["total"] else "없음"}</div>
</div>
<div class="say">{"".join(f"<p>{e(l)}</p>" for l in d["explain"])}</div>
<div class="keep"><h2>지표별 현황</h2>
<table class="ind"><thead><tr><th>지표</th><th class="n">값</th><th>위험 기준값 대비</th><th class="n">주의 기준값</th><th class="n">위험 기준값</th><th>상태</th></tr></thead>{rows_ind}</table>
<div class="cap">막대는 위험 기준값 대비 값(2배까지 표시). 점선은 위험 기준값, 짧은 눈금은 주의 기준값.
상태는 지표별 상태 중 최고 단계이며, 주의 지표가 {d["overlap"]}개 이상이면 위험입니다.</div></div>
<div class="keep"><h2>전체와 비교</h2>
<div class="two">
  <div class="fig"><b>전체에서의 위치</b>{rank}</div>
  <div class="fig"><b>평균과 비교</b>{compare}<div class="cap">평균은 자동차 사고 관계자 {avg["auto_n"]:,}명, 그 밖은 사고 관계자 {avg["all_n"]:,}명 기준.</div></div>
</div></div>
{rel}
<div class="keep"><h2>사고 이력</h2>
<h3>보험종류별 청구</h3>
{('<table><thead><tr><th>보험종류</th><th class="n">청구</th><th class="n">지급액</th><th class="n">부지급</th><th class="n">면책</th></tr></thead>' + rows_line + '</table>') if rows_line else '<p style="margin:0">피보험자 청구 기록 없음</p>'}</div>
<h3>사고별 내역</h3>
<table><thead><tr><th>사고월</th><th>역할</th><th>보험종류</th><th>지급 내역</th><th class="n">지급액</th><th>표시</th></tr></thead>{rows_hist}</table>{more}
</body></html>"""


def make_pdf(join_sn, viewer="test"):
    """PDF를 만들고 (파일 경로, 파일 이름)을 돌려준다. 대상이 없으면 None."""
    doc = build_html(join_sn, viewer)
    if doc is None:
        return None
    chrome = next((c for c in CHROME if c and os.path.exists(c)), None)
    if not chrome:
        raise RuntimeError("Chrome 을 찾지 못해 PDF로 바꾸지 못했습니다.")
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    name = f"위험지표리포트_{join_sn}_{datetime.datetime.now():%Y%m%d_%H%M%S}.pdf"
    out = str(config.REPORT_DIR / name)
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "report.html")
        with open(src, "w", encoding="utf-8") as f:
            f.write(doc)
        extra = ["--no-sandbox", "--disable-dev-shm-usage"] if config.CHROME_IN_CONTAINER else []
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", *extra, f"--user-data-dir={td}/p",
                        f"--print-to-pdf={out}", "file://" + src], check=True, timeout=90,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.path.exists(out):
        raise RuntimeError("PDF 파일이 만들어지지 않았습니다.")
    return out, name
