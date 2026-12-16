"""반복 관계 찾기: 같은 사람들이 다른 사고로 다시 만난 묶음."""
from collections import defaultdict


def blocks(adj):
    """그래프를 '점 하나를 지워도 끊기지 않는 덩어리'로 나눈다(이중연결 성분). 덩어리마다 선 목록을 돌려준다.

    선이 2개 이상인 덩어리에는 닫힌 길이 있다. 사람-사고 그래프에서는 같은 사람들이 다른 사고로 다시 만났다는 뜻이다.
    """
    disc, low, out, es, t = {}, {}, [], [], 0
    for root in adj:
        if root in disc:
            continue
        disc[root] = low[root] = t
        t += 1
        stack = [(root, None, iter(sorted(adj[root])))]
        while stack:
            v, parent, it = stack[-1]
            pushed = False
            for w in it:
                if w == parent:
                    continue
                if w not in disc:
                    es.append((v, w))
                    disc[w] = low[w] = t
                    t += 1
                    stack.append((w, v, iter(sorted(adj[w]))))
                    pushed = True
                    break
                if disc[w] < disc[v]:
                    es.append((v, w))
                    low[v] = min(low[v], disc[w])
            if pushed:
                continue
            stack.pop()
            if stack:
                u = stack[-1][0]
                low[u] = min(low[u], low[v])
                if low[v] >= disc[u]:
                    comp = []
                    while True:
                        e = es.pop()
                        comp.append(e)
                        if e == (u, v):
                            break
                    out.append(comp)
    return out


def find_loops(edges):
    """edges: (피보험자, 피해자, 사고번호, ...) 묶음. 돌려주는 것: (묶음 번호 -> 구성 인원, 사람-사고 선 -> 묶음 번호).

    사람과 사고를 두 종류 점으로 놓고 잇는다. 닫힌 길이 있는 덩어리가 반복 관계 한 묶음이다.
    2명이면 같은 상대와 반복, 3명 이상이면 순환(가피공모 싸이클 대응). 묶음끼리 선 하나로만 이어져 있으면 따로 센다.
    """
    adj = defaultdict(set)
    for s, d, a, *_ in edges:
        for p in (s, d):
            adj["p" + p].add("a" + a)
            adj["a" + a].add("p" + p)
    found = [(sorted({n[1:] for ln in lines for n in ln if n[0] == "p"}), lines) for lines in blocks(adj) if len(lines) >= 2]
    found.sort(key=lambda f: f[0])   # 묶음 번호가 만들 때마다 같게 구성 인원 순으로 매긴다
    loop_of_line, loop_people = {}, {}
    for lid, (people, lines) in enumerate(found, 1):
        loop_people[lid] = people
        for x, y in lines:
            loop_of_line[frozenset((x, y))] = lid
    return loop_people, loop_of_line


def groups(edges):
    """이어진 사람끼리 묶은 관계 그룹. 사람 -> 그룹 번호."""
    adj = defaultdict(set)
    for s, d, *_ in edges:
        adj[s].add(d)
        adj[d].add(s)
    comp, gid = {}, 0
    for n in sorted(adj):
        if n in comp:
            continue
        gid += 1
        comp[n] = gid
        st = [n]
        while st:
            x = st.pop()
            for y in adj[x]:
                if y not in comp:
                    comp[y] = gid
                    st.append(y)
    return comp
