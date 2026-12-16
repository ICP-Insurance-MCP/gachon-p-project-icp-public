import type { Level, Stats } from '../../api/types';
import { num } from '../../lib/format';

export const LEVELS: Level[] = ['위험', '주의', '정상'];
const diff = (a: number, b: number) => (b === a ? '(변동 없음)' : `(${b > a ? '+' : '−'}${num(Math.abs(b - a))})`);

interface Props { saved: Stats; after: Stats | null; error: string; changes: string[]; onRevert: () => void }

/** 변경 미리보기 띠: 바꾼 기준값과, 적용하면 달라질 상태별 인원. */
export default function PreviewBand({ saved, after, error, changes, onRevert }: Props) {
  return (
    <div className={`preview${error ? ' bad' : ''}`} role="status">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        <b>변경 미리보기</b>
        {changes.map((c) => <span key={c} className="small muted">{c}</span>)}
      </div>
      {error ? <span className="err">{error}</span> : after ? (
        <div className="row" style={{ gap: '8px 20px' }}>
          {LEVELS.map((l) => (
            <span key={l}><b style={{ color: l === '위험' ? 'var(--red-ink)' : l === '주의' ? 'var(--amber-ink)' : 'var(--ink2)' }}>{l}</b>{' '}
              {num(saved.counts[l])} → <b>{num(after.counts[l])}명</b> <span className="muted">{diff(saved.counts[l], after.counts[l])}</span></span>
          ))}
        </div>
      ) : <span className="muted">인원 계산 중</span>}
      <button className="btn push" onClick={onRevert}>되돌리기</button>
    </div>
  );
}
