// 연결 관계 그래프의 배치 계산과 그림 상수. 화면 부품과 떼어 두어 계산만 따로 볼 수 있게 한다.
import type { GEdge, GNode, Level } from '../../api/types';

export const FILL: Record<Level, string> = { 위험: '#fae8e8', 주의: '#fef8e5', 정상: '#ffffff' };
export const STROKE: Record<Level, string> = { 위험: '#d21b1b', 주의: '#f6bd00', 정상: '#989aa4' };
const RING = 96;    // 단계 사이 거리
export const R = 19;       // 점 반지름
export const R0 = 26;      // 조회 대상 반지름
export const edgeKey = (e: { a: string; b: string }) => `${e.a}-${e.b}`;

/** 조회 대상을 가운데 두고 단계별로 둥글게 놓는다. 같은 자료면 늘 같은 자리. */
export function layout(nodes: GNode[], edges: GEdge[], root: string) {
  const hop = new Map(nodes.map((n) => [n.id, n.hop]));
  const adj = new Map<string, string[]>(nodes.map((n) => [n.id, []]));
  edges.forEach((e) => { adj.get(e.a)?.push(e.b); adj.get(e.b)?.push(e.a); });
  const kids = new Map<string, string[]>(nodes.map((n) => [n.id, []]));
  nodes.forEach((n) => {
    if (n.id === root) return;
    const up = (adj.get(n.id) ?? []).filter((v) => hop.get(v) === n.hop - 1).sort()[0];
    kids.get(up ?? root)?.push(n.id);
  });
  const weight = new Map<string, number>();
  const w = (id: string): number => {
    const v = Math.max(1, (kids.get(id) ?? []).reduce((s, k) => s + w(k), 0));
    weight.set(id, v);
    return v;
  };
  w(root);
  const perHop = new Map<number, number>();
  nodes.forEach((n) => perHop.set(n.hop, (perHop.get(n.hop) ?? 0) + 1));
  const radius = [0];
  for (let h = 1; h <= Math.max(...nodes.map((n) => n.hop)); h++) {
    radius[h] = Math.max(radius[h - 1] + RING, ((perHop.get(h) ?? 0) * 76) / (2 * Math.PI));
  }
  const pos = new Map<string, { x: number; y: number }>();
  const place = (id: string, from: number, sweep: number) => {
    const mid = from + sweep / 2;
    const r = radius[hop.get(id) ?? 0];
    pos.set(id, { x: r * Math.cos(mid), y: r * Math.sin(mid) });
    let at = from;
    const total = weight.get(id) ?? 1;
    (kids.get(id) ?? []).sort().forEach((k) => {
      const part = (sweep * (weight.get(k) ?? 1)) / total;
      place(k, at, part);
      at += part;
    });
  };
  place(root, -Math.PI / 2, 2 * Math.PI);
  pos.set(root, { x: 0, y: 0 });
  return pos;
}
