// 조회 서버 호출. 화면은 여기 함수만 쓴다.
import type { Brief, ConnectRequest, CritChange, Detail, Evidence, Graph, History, McpInfo, Me, Stats, Targets } from './types';

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

async function req<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const r = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: body === undefined ? undefined : { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const d = await r.json().catch(() => ({}));
  if (r.status === 401 && path !== '/api/login') window.dispatchEvent(new Event('icp:unauth'));
  if (!r.ok) throw new ApiError(d.error || `요청 실패 (${r.status})`, r.status);
  return d as T;
}

export const api = {
  me: () => req<Me>('/api/me'),
  login: (id: string, pw: string) => req<{ id: string }>('/api/login', 'POST', { id, pw }),
  logout: () => req('/api/logout', 'POST', {}),
  search: (q: string) => req<Brief[]>(`/api/search?q=${encodeURIComponent(q)}`),
  targets: (p: { status: string; metric: string; sort: string; page: number; size: number }) =>
    req<Targets>(`/api/borrowers?${new URLSearchParams(Object.entries(p).map(([k, v]) => [k, String(v)]))}`),
  detail: (id: string) => req<Detail>(`/api/borrowers/${id}`),
  graph: (id: string) => req<Graph>(`/api/borrowers/${id}/graph?depth=3`),
  evidence: (id: string, key: string) => req<Evidence>(`/api/borrowers/${id}/evidence/${key}`),
  history: (id: string, years: number) => req<History>(`/api/borrowers/${id}/history?years=${years}`),
  criteria: () => req<Stats>('/api/criteria'),
  preview: (c: CritChange) => req<{ before: Stats; after: Stats }>('/api/criteria/preview', 'POST', c),
  saveCriteria: (c: CritChange) => req<Stats>('/api/criteria', 'PUT', c),
  mcp: () => req<McpInfo>('/api/mcp'),
  disconnect: (id: string) => req<McpInfo>(`/api/mcp/connections/${encodeURIComponent(id)}`, 'DELETE'),
  connectRequest: (r: string) => req<ConnectRequest>(`/api/connect?req=${encodeURIComponent(r)}`),
  decide: (r: string, allow: boolean) => req<{ url: string }>('/api/connect', 'POST', { req: r, allow }),
};
