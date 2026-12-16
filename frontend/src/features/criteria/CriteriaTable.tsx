import type { Stats } from '../../api/types';
import { num } from '../../lib/format';
import type { Form } from './useCriteriaForm';

// 미리보기 값(b)이 있고 지금 값(a)과 다르면 '47 → 154명'처럼 변동을 같이 보여 준다
const hit = (a: number | null, b: number | null | undefined) => (a === null && (b === undefined || b === null) ? '-' : b !== undefined && b !== a ? `${a === null ? '-' : num(a)} → ${b === null ? '-' : num(b)}명` : `${num(a ?? 0)}명`);

interface Props {
  saved: Stats;
  form: Form;
  base: Form;
  after: Stats | null;
  onEdit: (key: string, field: 'caution' | 'danger', v: string) => void;
}

/** 지표별 기준값 표: 주의·위험 기준값 입력과 해당 인원. */
export default function CriteriaTable({ saved, form, base, after, onEdit }: Props) {
  return (
    <div className="scroll-x">
      <table className="tbl" style={{ minWidth: 860 }}>
        <thead><tr><th>지표</th><th>집계 대상</th><th>주의 기준값</th><th>위험 기준값</th><th className="num">주의 인원</th><th className="num">위험 인원</th><th>기준값별 해당 인원</th></tr></thead>
        <tbody>
          {saved.items.map((i) => {
            const f = form.items[i.key], b = base.items[i.key], a = after?.items.find((x) => x.key === i.key);
            const bad = f.danger === '' || (f.caution !== '' && Number(f.caution) >= Number(f.danger));
            return (
              <tr key={i.key}>
                <td style={{ fontWeight: 600 }}>{i.name}</td>
                <td className="small muted">{i.what}</td>
                <td><input className={`inp${f.caution !== b.caution ? ' changed' : ''}${bad ? ' bad' : ''}`} inputMode="numeric" aria-label={`${i.name} 주의 기준값`} placeholder="없음" value={f.caution} onChange={(e) => onEdit(i.key, 'caution', e.target.value)} /> <span className="muted">{i.unit}</span></td>
                <td><input className={`inp${f.danger !== b.danger ? ' changed' : ''}${bad ? ' bad' : ''}`} inputMode="numeric" aria-label={`${i.name} 위험 기준값`} value={f.danger} onChange={(e) => onEdit(i.key, 'danger', e.target.value)} /> <span className="muted">{i.unit}</span></td>
                <td className="num" style={{ fontWeight: 700, color: 'var(--amber-ink)' }}>{hit(i.caution_n, a?.caution_n)}</td>
                <td className="num" style={{ fontWeight: 700, color: 'var(--red-ink)' }}>{hit(i.danger_n, a?.danger_n)}</td>
                <td className="small muted">{Object.entries(i.dist).filter(([t]) => i.key !== 'loop' || Number(t) > 1).slice(0, 6).map(([t, n]) => `${t}${i.unit} ${num(n)}`).join(' · ')}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
