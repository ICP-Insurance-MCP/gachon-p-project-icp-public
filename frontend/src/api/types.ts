// 조회 서버(backend)와 주고받는 값의 모양.
export type Level = '정상' | '주의' | '위험';

export interface Reason { key: string; name: string; value: number; unit: string; level: Level }
export interface Brief {
  id: string; birth_yr: string; gender: string; status: Level;
  n_danger: number; n_caution: number; reasons: Reason[]; acc_all: number; auto_acc: number; links: number;
}
export interface Item {
  key: string; name: string; what: string; unit: string; caution: number | null; danger: number;
  value: number; level: Level; ge: number | null; base: number; base_name: string;
}
export interface Detail extends Omit<Brief, 'links'> {
  policies: number; items: Item[]; overlap: number; acc_ins: number; paid: number;
  links: { d1: number; total: number; depth: number };
  base_ym: string; window: { start: string; end: string };
}
export interface Accident { accd_sn: string; accd_dt: string; src: string; dst: string; loop: boolean }
export interface GNode { id: string; hop: number; status: Level; auto_acc: number; links: number; loop: number }
export interface GEdge { a: string; b: string; hop: number; loop: boolean; accidents: Accident[] }
export interface Graph { id: string; depth: number; nodes: GNode[]; edges: GEdge[]; counts: Record<string, number>; total: number }
export interface Evidence { key: string; name: string; what: string; columns: string[]; rows: string[][]; period: { start: string; end: string } | null }
export interface Pay {
  증권번호: string; 보험종류: string; 지급대상: string; 지급사유: string; 심사결과: string; 지급월: string; 지급액_천원: number; 미수선수리비: number;
}
export interface Claim {
  사고번호: string; 청구번호: string; 역할: string; 사고월: string; 접수월: string; 접수지연개월: number | null; 보험종류: string;
  자동차: number; 지급내역: Pay[]; 지급액_천원: number; 미수선수리비: number; 연체중: number;
}
export interface History {
  조회기간: { 시작: string; 끝: string; 지정: string }; 자료범위: { 시작: string; 끝: string }; 건수: number; 청구: Claim[];
  월별: { ym: string; paid: number; count: number }[]; 용어: Record<string, string>;
}
export interface Targets {
  counts: { all: number; 위험: number; 주의: number }; total: number; page: number; pages: number; size: number;
  rows: Brief[]; metrics: { key: string; name: string }[];
}
export interface CritItem {
  key: string; name: string; what: string; unit: string; caution: number | null; danger: number;
  caution_n: number | null; danger_n: number; dist: Record<string, number>;
}
export interface Stats {
  total: number; counts: Record<Level, number>; overlap: number; items: CritItem[];
  base_ym: string; window: { start: string; end: string };
}
export interface CritChange { items: { key: string; caution: string | number | null; danger: string | number }[]; overlap: string | number }
export interface McpInfo {
  name: string; url: string; prompt: string; tools: { name: string; summary: string }[];
  connections: { id: string; client: string; since: string }[];
  calls: { time: string; tool: string; id: string }[];
}
export interface ConnectRequest { client: string; back: string }
export interface Me { id: string; total: number; base_ym: string }
