import type { Level, Reason } from '../api/types';

export const Status = ({ level, small }: { level: Level; small?: boolean }) => <span className={`st ${level}${small ? ' sm' : ''}`}>{level}</span>;

export const Reasons = ({ list, max = 9 }: { list: Reason[]; max?: number }) => (
  <>
    {list.slice(0, max).map((r) => (
      <span key={r.key} className={`tag ${r.level}`}>{shortName(r.name)} {r.value}{r.unit}</span>
    ))}
    {list.length > max && <span className="small muted">외 {list.length - max}</span>}
  </>
);

export const shortName = (n: string) => n.replace('(3인 이상 순환)', '').replace('·2인 양방향', '');

export const hitText = (b: { n_danger: number; n_caution: number }) =>
  b.n_danger + b.n_caution ? [b.n_danger && `위험 지표 ${b.n_danger}개`, b.n_caution && `주의 지표 ${b.n_caution}개`].filter(Boolean).join(' · ') : '해당 지표 없음';
