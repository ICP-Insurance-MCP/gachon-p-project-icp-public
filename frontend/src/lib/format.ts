// 화면 표기: 연월, 숫자, 금액(천원 단위 값을 원으로)
export const ym = (s?: string) => (s && s.length === 6 ? `${s.slice(0, 4)}-${s.slice(4)}` : s ?? '');
export const num = (n: number) => n.toLocaleString('ko-KR');
export const won = (k: number) => `${num((k || 0) * 1000)}원`;
