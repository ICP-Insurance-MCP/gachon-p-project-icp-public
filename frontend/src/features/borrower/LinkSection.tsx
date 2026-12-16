import { useEffect, useState } from 'react';
import { Checkbox } from '@plaidlabs/ui';
import type { GEdge, Graph } from '../../api/types';
import { Status } from '../../components/Status';
import GraphView from '../graph/GraphView';
import Legend from '../graph/Legend';
import { edgeKey } from '../graph/layout';
import AccidentList from './AccidentList';

const DEPTH = 'icp_depth';   // 조회 깊이는 차주를 옮겨 다녀도 유지한다

interface Props {
  id: string;
  g: Graph | null;
  arrows: boolean;
  onArrows: (v: boolean) => void;
  onGo: (id: string) => void;
}

/** 연결 관계 구역: 깊이·표시 선택, 그래프, 오른쪽 인원 목록. */
export default function LinkSection({ id, g, arrows, onArrows, onGo }: Props) {
  const [depth, setDepthRaw] = useState(() => Number(sessionStorage.getItem(DEPTH)) || 3);
  const [loopOnly, setLoopOnly] = useState(false);
  const [edge, setEdge] = useState<GEdge | null>(null);     // 고른 선
  const [who, setWho] = useState<string | null>(null);      // 고른 1단계 인원
  const setDepth = (v: number) => { sessionStorage.setItem(DEPTH, String(v)); setDepthRaw(v); setEdge(null); };

  useEffect(() => { setEdge(null); setWho(null); setLoopOnly(false); }, [id]);

  const d1 = g?.nodes.filter((n) => n.hop === 1) ?? [];
  const shown = g ? g.nodes.filter((n) => n.hop >= 1 && n.hop <= depth).length : 0;
  const pairOf = (other: string) => g?.edges.find((e) => (e.a === id && e.b === other) || (e.b === id && e.a === other));

  return (
    <section className="card" id="sec-links" style={{ scrollMarginTop: 150 }}>
      {!g ? <><h2>연결 관계</h2><div className="skel" style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><span className="muted">연결 관계 불러오는 중</span></div></>
        : g.total === 0 ? <div className="row"><h2>연결 관계</h2><span className="muted">연결 인원 없음</span></div> : (
          <>
            <div className="row">
              <h2>연결 관계</h2>
              <span className="muted">{depth}단계까지 {shown}명</span>
              <span className="push row" style={{ gap: 16 }}>
                <label className="row" style={{ gap: 8 }}>깊이
                  <input type="range" min={1} max={3} step={1} value={depth} onChange={(e) => setDepth(Number(e.target.value))} aria-label="조회 깊이" style={{ width: 96 }} />
                  <b>{depth}단계</b>
                </label>
                <Checkbox size="20" color="blue_1000" isSelected={arrows} onChange={onArrows}>화살표</Checkbox>
                <Checkbox size="20" color="blue_1000" isSelected={loopOnly} onChange={(v: boolean) => { setLoopOnly(v); setEdge(null); }}>반복 관계만</Checkbox>
              </span>
            </div>
            <div className="net">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, minWidth: 0 }}>
                <GraphView graph={g} depth={depth} arrows={arrows} loopOnly={loopOnly} selected={edge ? edgeKey(edge) : null} marked={who}
                  onEdge={(e) => { setEdge(e); setWho(null); }} onNode={onGo} />
                <Legend arrows={arrows} />
              </div>
              <aside className="side">
                {edge && <AccidentList title={`${edge.a} · ${edge.b}`} edge={edge} onClose={() => setEdge(null)} />}
                <div className="box">
                  <div className="row"><b>1단계</b><span className="muted">{d1.length}명</span></div>
                  {d1.map((n) => (
                    <div key={n.id} style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                      <button className={`who${who === n.id ? ' on' : ''}`} aria-expanded={who === n.id} onClick={() => { setWho(who === n.id ? null : n.id); setEdge(null); }}>
                        <b>{n.id}</b><Status level={n.status} small />
                        <span className="push small muted">공통 사고 {pairOf(n.id)?.accidents.length ?? 0}건</span>
                      </button>
                      {who === n.id && pairOf(n.id) && <AccidentList edge={pairOf(n.id)!} action={<button className="btn sm primary" onClick={() => onGo(n.id)}>해당 차주 조회</button>} />}
                    </div>
                  ))}
                </div>
                <div className="box">
                  {[2, 3].map((k) => (
                    <div key={k} className="row"><b>{k}단계</b><span className="muted">{g.counts[String(k)] ?? 0}명</span>
                      {k > depth && !!g.counts[String(k)] && <button className="btn sm push" onClick={() => setDepth(k)}>표시</button>}</div>
                  ))}
                </div>
              </aside>
            </div>
          </>
        )}
    </section>
  );
}
