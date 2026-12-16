import type { History } from '../../api/types';
import { won, ym } from '../../lib/format';

/** 월별 지급액 막대. 지급액이 0원인 사고가 있는 달은 빈 원으로 표시한다. */
export default function MonthlyChart({ rows }: { rows: History['월별'] }) {
  const W = 1000, H = 150, B = 24, T = 22, L = 8;
  const top = Math.max(...rows.map((r) => r.paid), 1);
  const bw = (W - L * 2) / rows.length;
  const peak = rows.reduce((a, b) => (b.paid > a.paid ? b : a), rows[0]);
  const every = rows.length > 40 ? 12 : 6;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="월별 지급액" style={{ maxHeight: 180 }}>
      <line x1={L} y1={H - B} x2={W - L} y2={H - B} stroke="#dee0e7" />
      {rows.map((r, k) => {
        const x = L + k * bw, hgt = Math.max((r.paid / top) * (H - B - T), 2);
        return (
          <g key={r.ym}>
            {r.paid > 0 ? <rect x={x + bw * 0.15} y={H - B - hgt} width={bw * 0.7} height={hgt} rx="2" fill="#0c5dde"><title>{`${ym(r.ym)} · ${won(r.paid)} · ${r.count}건`}</title></rect>
              : r.count > 0 ? <circle cx={x + bw / 2} cy={H - B - 5} r="3" fill="none" stroke="#53545c"><title>{`${ym(r.ym)} · 지급액 0원 · ${r.count}건`}</title></circle> : null}
            {r === peak && r.paid > 0 && <text x={Math.min(Math.max(x + bw / 2, 50), W - 50)} y={H - B - hgt - 6} fontSize="12" textAnchor="middle" fill="#1e1f22">{won(r.paid)}</text>}
            {(Number(r.ym.slice(4)) % every === 0 || k === 0) && <text x={x + bw / 2} y={H - 6} fontSize="11" textAnchor="middle" fill="#53545c">{ym(r.ym)}</text>}
          </g>
        );
      })}
    </svg>
  );
}
