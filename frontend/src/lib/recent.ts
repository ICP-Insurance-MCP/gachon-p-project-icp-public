// 최근 조회(이 브라우저에만 남는다)
const RECENT = 'icp_recent';
export const recent = {
  list: (): string[] => { try { return JSON.parse(localStorage.getItem(RECENT) || '[]'); } catch { return []; } },
  add: (id: string) => localStorage.setItem(RECENT, JSON.stringify([id, ...recent.list().filter((x) => x !== id)].slice(0, 8))),
};
