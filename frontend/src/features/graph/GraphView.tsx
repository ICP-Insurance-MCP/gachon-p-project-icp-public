import { useEffect, useMemo, useRef, useState } from 'react';
import type { GEdge, GNode, Graph } from '../../api/types';
import { edgeKey, FILL, layout, R, R0, STROKE } from './layout';

interface Props {
  graph: Graph;
  depth: number;
  arrows: boolean;
  loopOnly: boolean;
  selected: string | null;            // 고른 선
  marked: string | null;              // 오른쪽 목록에서 고른 사람
  onEdge: (e: GEdge | null) => void;
  onNode: (id: string) => void;
}

export default function GraphView({ graph, depth, arrows, loopOnly, selected, marked, onEdge, onNode }: Props) {
  const nodes = useMemo(() => graph.nodes.filter((n) => n.hop <= depth), [graph, depth]);
  const edges = useMemo(() => graph.edges.filter((e) => e.hop <= depth), [graph, depth]);
  const pos = useMemo(() => layout(nodes, edges, graph.id), [nodes, edges, graph.id]);
  const shownEdges = loopOnly ? edges.filter((e) => e.loop) : edges;
  const onLoop = new Set(shownEdges.flatMap((e) => [e.a, e.b]));
  const shownNodes = loopOnly ? nodes.filter((n) => n.id === graph.id || onLoop.has(n.id)) : nodes;

  const box = useMemo(() => {
    const xs = [...pos.values()].map((p) => p.x), ys = [...pos.values()].map((p) => p.y);
    const x0 = Math.min(...xs) - 70, x1 = Math.max(...xs) + 70, y0 = Math.min(...ys) - 60, y1 = Math.max(...ys) + 70;
    const w = Math.max(x1 - x0, 520), h = Math.max(y1 - y0, 340);
    return { x: (x0 + x1) / 2 - w / 2, y: (y0 + y1) / 2 - h / 2, w, h };
  }, [pos]);

  const [view, setView] = useState({ k: 1, x: 0, y: 0 });
  const [tip, setTip] = useState<{ n: GNode; x: number; y: number } | null>(null);
  const [drag, setDrag] = useState(false);
  const svg = useRef<SVGSVGElement>(null);
  const moved = useRef(false);
  const start = useRef<{ x: number; y: number; id: number } | null>(null);
  useEffect(() => setView({ k: 1, x: 0, y: 0 }), [graph.id, depth]);

  const unit = () => {            // 화면 1px 이 그림 좌표로 얼마인지
    const el = svg.current;
    return el ? Math.max(box.w / el.clientWidth, box.h / el.clientHeight) : 1;
  };
  const zoom = (f: number) => setView((v) => ({ ...v, k: Math.min(4, Math.max(0.4, v.k * f)) }));
  useEffect(() => {
    const el = svg.current;
    if (!el) return;
    const wheel = (e: WheelEvent) => { e.preventDefault(); zoom(e.deltaY < 0 ? 1.12 : 1 / 1.12); };
    el.addEventListener('wheel', wheel, { passive: false });
    return () => el.removeEventListener('wheel', wheel);
  }, []);

  const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
  const line = (e: GEdge) => {
    const a = pos.get(e.a)!, b = pos.get(e.b)!;
    const d = Math.hypot(b.x - a.x, b.y - a.y) || 1, ux = (b.x - a.x) / d, uy = (b.y - a.y) / d;
    const ra = (e.a === graph.id ? R0 : R) + 4, rb = (e.b === graph.id ? R0 : R) + 4;
    return { x1: a.x + ux * ra, y1: a.y + uy * ra, x2: b.x - ux * rb, y2: b.y - uy * rb, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2 };
  };

  return (
    <div className="canvas">
      <svg
        ref={svg} className={drag ? 'drag' : ''} viewBox={`${box.x} ${box.y} ${box.w} ${box.h}`} role="img"
        aria-label={`차주 ${graph.id} 연결 관계 그래프, ${depth}단계까지 ${shownNodes.length - 1}명`}
        onPointerDown={(e) => { moved.current = false; start.current = { x: e.clientX, y: e.clientY, id: e.pointerId }; }}
        onPointerMove={(e) => {
          const s0 = start.current;
          if (!s0) return;
          if (!moved.current) {     // 조금이라도 끌었을 때만 이동으로 본다(그냥 누른 것은 점·선 선택)
            if (Math.hypot(e.clientX - s0.x, e.clientY - s0.y) < 4) return;
            moved.current = true;
            setDrag(true);
            setTip(null);
            e.currentTarget.setPointerCapture(s0.id);
          }
          const u = unit();
          setView((v) => ({ ...v, x: v.x + e.movementX * u, y: v.y + e.movementY * u }));
        }}
        onPointerUp={() => { start.current = null; setDrag(false); }}
        onPointerCancel={() => { start.current = null; setDrag(false); }}
        onClick={() => { if (!moved.current) onEdge(null); }}
      >
        <defs>
          {[['g', '#989aa4'], ['r', '#d21b1b'], ['b', '#0c5dde']].map(([id, c]) => (
            <marker key={id} id={`arrow-${id}`} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
              <path d="M0,1 L10,5 L0,9 z" fill={c} />
            </marker>
          ))}
        </defs>
        <g transform={`translate(${cx + view.x} ${cy + view.y}) scale(${view.k}) translate(${-cx} ${-cy})`}>
          {Array.from({ length: depth }, (_, i) => {
            const far = Math.max(...nodes.filter((n) => n.hop === i + 1).map((n) => Math.hypot(pos.get(n.id)!.x, pos.get(n.id)!.y)), 0);
            return far ? <circle key={i} cx={0} cy={0} r={far} fill="none" stroke="#eceef3" strokeDasharray="4 6" /> : null;
          })}
          {shownEdges.map((e) => {
            const l = line(e), key = edgeKey(e), on = selected === key;
            const c = on ? 'b' : e.loop ? 'r' : 'g';
            const color = on ? '#0c5dde' : e.loop ? '#d21b1b' : '#989aa4';
            const toB = e.accidents.some((x) => x.dst === e.b), toA = e.accidents.some((x) => x.dst === e.a);
            return (
              <g key={key} style={{ cursor: 'pointer' }} onClick={(ev) => { ev.stopPropagation(); if (!moved.current) onEdge(on ? null : e); }}>
                <line {...l} stroke={color} strokeWidth={(on ? 3 : e.loop ? 2 : 1.5) + (e.accidents.length - 1)}
                  markerEnd={arrows && toB ? `url(#arrow-${c})` : undefined} markerStart={arrows && toA ? `url(#arrow-${c})` : undefined} />
                <line {...l} stroke="transparent" strokeWidth={16} />
                {e.accidents.length > 1 && (
                  <text x={l.mx} y={l.my + 4} fontSize="13" fontWeight="700" textAnchor="middle" fill={color} stroke="#fcfcfd" strokeWidth="4" paintOrder="stroke">{e.accidents.length}건</text>
                )}
              </g>
            );
          })}
          {shownNodes.map((n) => {
            const p = pos.get(n.id)!, me = n.id === graph.id, r = me ? R0 : R;
            return (
              <g key={n.id} transform={`translate(${p.x} ${p.y})`} style={{ cursor: me ? 'default' : 'pointer' }} tabIndex={me ? -1 : 0} role={me ? undefined : 'button'}
                aria-label={me ? undefined : `차주 ${n.id} ${n.status}, 조회`}
                onClick={(ev) => { ev.stopPropagation(); if (!me && !moved.current) onNode(n.id); }}
                onKeyDown={(ev) => { if (!me && ev.key === 'Enter') onNode(n.id); }}
                onMouseEnter={(ev) => { const b = ev.currentTarget.ownerSVGElement!.parentElement!.getBoundingClientRect(), c = ev.currentTarget.getBoundingClientRect(); setTip({ n, x: c.left + c.width / 2 - b.left, y: c.top - b.top }); }}
                onMouseLeave={() => setTip(null)}>
                {(me || marked === n.id) && <circle r={r + 6} fill="none" stroke="#0c5dde" strokeWidth={me ? 3 : 2} strokeDasharray={me ? undefined : '4 3'} />}
                <circle r={r} fill={FILL[n.status]} stroke={STROKE[n.status]} strokeWidth="2.5" />
                <circle r={r + 8} fill="transparent" />
                <text y={r + 18} fontSize="14" fontWeight={me ? 700 : 600} textAnchor="middle" fill="#1e1f22" stroke="#fcfcfd" strokeWidth="4" paintOrder="stroke">{n.id}</text>
              </g>
            );
          })}
        </g>
      </svg>
      <div className="zoom">
        <button className="btn icon" aria-label="확대" onClick={() => zoom(1.25)}>+</button>
        <button className="btn icon" aria-label="축소" onClick={() => zoom(0.8)}>−</button>
        <button className="btn sm" onClick={() => setView({ k: 1, x: 0, y: 0 })}>맞춤</button>
      </div>
      {tip && !drag && (
        <div className="tip" style={{ left: tip.x, top: tip.y }}>
          <b>{tip.n.id} · {tip.n.status}</b><br />
          자동차 사고 {tip.n.auto_acc}건 · 연결 {tip.n.links}명
          {tip.n.id !== graph.id && <><br />클릭: 해당 차주 조회</>}
        </div>
      )}
    </div>
  );
}
