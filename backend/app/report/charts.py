"""PDF 리포트에 넣는 그림(SVG)."""
import html
import math

INK, MUTED, GRID, BLUE, SOFT, RED, AMBER = "#1e1f22", "#6e7078", "#dee0e7", "#0c5dde", "#c5c7d2", "#d21b1b", "#f6bd00"
e = lambda s: html.escape(str(s if s is not None else ""))
ymf = lambda s: f"{s[:4]}-{s[4:]}" if s and len(s) == 6 else (s or "")


def bar(i):
    """지표 한 줄의 막대. 값은 위험 기준값 대비 길이(2배까지), 점선이 위험 기준값, 짧은 눈금이 주의 기준값."""
    W, H, X1 = 150, 16, 75   # X1 = 위험 기준값 위치
    w = min(i["value"] / i["danger"], 2) * X1
    col = {"위험": RED, "주의": AMBER}.get(i["level"], BLUE)
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="위험 기준값 대비 {i["value"]}{e(i["unit"])}">',
           f'<rect x="0" y="4" width="{W}" height="8" rx="3" fill="#eceef3"/>']
    if w > 0:
        out.append(f'<rect x="0" y="4" width="{max(w, 3):.1f}" height="8" rx="3" fill="{col}"/>')
    if i["caution"] is not None:
        cx = i["caution"] / i["danger"] * X1
        out.append(f'<line x1="{cx:.1f}" y1="2" x2="{cx:.1f}" y2="14" stroke="{INK}" stroke-width="1"/>')
    out.append(f'<line x1="{X1}" y1="0" x2="{X1}" y2="{H}" stroke="{MUTED}" stroke-dasharray="2 2"/>')
    return "".join(out) + "</svg>"


def pct(share):
    """비율 글자. 작을수록 자릿수를 늘린다."""
    p = share * 100
    return f"{p:.0f}%" if p >= 10 else f"{p:.1f}%" if p >= 1 else f"{p:.2f}%"


def rank_items(items):
    """전체에서의 위치를 보여 줄 지표. 값이 있는 지표 가운데 단계가 높고 드문 순으로 세 개."""
    have = [i for i in items if i["value"] and i["ge"] and i["ge"] < i["base"]]   # 비교 대상 모두가 해당하는 값은 뺀다
    order = {"위험": 0, "주의": 1, "정상": 2}
    return sorted(have, key=lambda i: (order[i["level"]], i["ge"] / i["base"]))[:3]


def chart_rank(items):
    """원그래프: 비교 대상 가운데 조회 대상보다 값이 작은 사람의 비율을 채운다. 많이 찰수록 드문 값이다."""
    W, H, R, SW = 250, 94, 23, 8
    cell = W / 3
    x0 = (W - cell * len(items)) / 2
    C = 2 * math.pi * R
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="전체에서의 위치">']
    for k, i in enumerate(items):
        cx, cy = x0 + cell * (k + .5), 30
        share = i["ge"] / i["base"]
        col = {"위험": RED, "주의": AMBER}.get(i["level"], BLUE)
        out.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="{R}" fill="none" stroke="#eceef3" stroke-width="{SW}"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="{R}" fill="none" stroke="{col}" stroke-width="{SW}" '
                   f'stroke-dasharray="{(1 - share) * C:.2f} {C:.2f}" transform="rotate(-90 {cx:.1f} {cy})"/>')
        out.append(f'<text x="{cx:.1f}" y="{cy - 4}" font-size="6.5" fill="{MUTED}" text-anchor="middle">상위</text>')
        out.append(f'<text x="{cx:.1f}" y="{cy + 8}" font-size="10.5" font-weight="700" fill="{INK}" text-anchor="middle">{pct(share)}</text>')
        name = i["name"].split("(")[0].split("·")[0].strip()
        out.append(f'<text x="{cx:.1f}" y="69" font-size="8.5" font-weight="700" fill="{INK}" text-anchor="middle">{e(name)}</text>')
        out.append(f'<text x="{cx:.1f}" y="80" font-size="8" fill="{INK}" text-anchor="middle">{i["value"]}{e(i["unit"])} 이상 {i["ge"]:,}명</text>')
        out.append(f'<text x="{cx:.1f}" y="90" font-size="7.5" fill="{MUTED}" text-anchor="middle">{i["base"]:,}명 중</text>')
    return "".join(out) + "</svg>"


def chart_compare(rows):
    """막대: 조회 대상과 평균. rows = [(이름, 조회 대상 값, 평균, 글자로 바꾸는 함수)]."""
    W, H, X0, BW = 250, 94, 6, 132
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="평균과 비교">']
    for k, (name, me, avg, fmt) in enumerate(rows):
        y = 1 + k * 31
        top = max(me, avg) or 1
        times = me / avg if avg else 0
        out.append(f'<text x="{X0}" y="{y + 9}" font-size="8.5" font-weight="700" fill="{INK}">{e(name)}</text>')
        if me:
            big = times >= 1.5
            label = f"{times:.0f}배" if times >= 10 else f"{times:.1f}배"
            out.append(f'<text x="{W - 6}" y="{y + 9}" font-size="{11 if big else 9}" font-weight="700" fill="{BLUE if big else MUTED}" text-anchor="end">평균의 {label}</text>')
            w = max(me / top * BW, 2)
            out.append(f'<rect x="{X0}" y="{y + 13}" width="{w:.1f}" height="7" rx="2" fill="{BLUE}"/>')
            out.append(f'<text x="{X0 + w + 4:.1f}" y="{y + 19.5}" font-size="7.5" font-weight="700" fill="{INK}">조회 대상 {e(fmt(me))}</text>')
        else:
            out.append(f'<text x="{X0}" y="{y + 19.5}" font-size="7.5" fill="{MUTED}">조회 대상 없음</text>')
        w = max(avg / top * BW, 2)
        out.append(f'<rect x="{X0}" y="{y + 22}" width="{w:.1f}" height="7" rx="2" fill="{SOFT}"/>')
        out.append(f'<text x="{X0 + w + 4:.1f}" y="{y + 28.5}" font-size="7.5" fill="{MUTED}">평균 {e(fmt(avg))}</text>')
    return "".join(out) + "</svg>"


def chart_network(g, me):
    """연결 관계(1단계). 화살표는 피보험자 -> 피해자. 사람이 많으면 앞에서 12명까지만 그린다."""
    W, H = 520, 212
    people = [n for n in g["nodes"] if n["hop"] <= 1][:13]
    ids = {n["id"] for n in people}
    order = sorted(people, key=lambda x: (x["id"] != me, -x["loop"], x["id"]))
    pos, ang = {}, {}
    for k, o in enumerate(order):
        a = 2 * math.pi * k / len(order) - math.pi / 2
        ang[o["id"]] = a
        pos[o["id"]] = (W / 2 + 185 * math.cos(a), H / 2 + 64 * math.sin(a))
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="연결 관계">',
           f'<defs><marker id="ar" viewBox="0 0 10 10" refX="27" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{RED}"/></marker>'
           f'<marker id="ag" viewBox="0 0 10 10" refX="27" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>']
    seen, labels = {}, []   # 글자는 선을 다 그린 뒤 위에 올린다
    for ed in g["edges"]:
        if ed["a"] not in ids or ed["b"] not in ids:
            continue
        for x in ed["accidents"]:
            (x1, y1), (x2, y2) = pos[x["src"]], pos[x["dst"]]
            key = (x["src"], x["dst"])   # 방향마다 따로 센다. 같은 방향 사고가 여럿이면 바깥으로 한 겹씩 더 휜다
            seen[key] = seen.get(key, 0) + 1
            dx, dy = x2 - x1, y2 - y1
            ln = math.hypot(dx, dy) or 1
            off = 16 + (seen[key] - 1) * 22
            qx, qy = (x1 + x2) / 2 - dy / ln * off, (y1 + y2) / 2 + dx / ln * off   # 가는 선과 오는 선이 서로 반대쪽으로 휜다
            t = 0.4   # 글자는 출발 쪽에 가깝게 놓아 오가는 두 선의 글자가 엇갈리게 한다
            tx = (1 - t) ** 2 * x1 + 2 * t * (1 - t) * qx + t * t * x2
            ty = (1 - t) ** 2 * y1 + 2 * t * (1 - t) * qy + t * t * y2
            col = RED if x["loop"] else MUTED
            out.append(f'<path d="M{x1:.0f},{y1:.0f} Q{qx:.0f},{qy:.0f} {x2:.0f},{y2:.0f}" fill="none" stroke="{col}" stroke-width="{1.6 if x["loop"] else 1.1}" marker-end="url(#{"ar" if x["loop"] else "ag"})"/>')
            labels.append(f'<rect x="{tx - 17:.0f}" y="{ty - 6:.0f}" width="34" height="11" rx="3" fill="#fff"/>'
                          f'<text x="{tx:.0f}" y="{ty + 2.5:.0f}" font-size="7.5" fill="{INK}" text-anchor="middle">{ymf(x["accd_dt"])}</text>')
    out += labels
    fill = {"위험": "#fae8e8", "주의": "#fef8e5", "정상": "#ffffff"}
    edge = {"위험": RED, "주의": AMBER, "정상": SOFT}
    for p in people:
        x, y = pos[p["id"]]
        mine = p["id"] == me
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{20 if mine else 16}" fill="{fill[p["status"]]}" stroke="{BLUE if mine else edge[p["status"]]}" stroke-width="{2.5 if mine else 1.8}"/>')
        out.append(f'<text x="{x:.0f}" y="{y + 3:.0f}" font-size="8.5" font-weight="700" fill="{INK}" text-anchor="middle">{p["status"]}</text>')
        lx, ly = x + 34 * math.cos(ang[p["id"]]) * 1.7, y + 30 * math.sin(ang[p["id"]]) + 3
        out.append(f'<text x="{lx:.0f}" y="{ly:.0f}" font-size="8" fill="{INK}" text-anchor="middle">{p["id"]}{" (조회)" if mine else ""}</text>')
    return "".join(out) + "</svg>"
