import type { Item } from '../../api/types';
import { num } from '../../lib/format';

/** 지표 카드 9장. 카드를 누르면 그 지표의 근거 사고를 펼친다. */
export default function MetricGrid({ items, open, onToggle }: { items: Item[] | null; open: string | null; onToggle: (key: string) => void }) {
  if (!items) return <div className="grid3">{Array.from({ length: 9 }, (_, i) => <div key={i} className="skel" style={{ height: 112 }} />)}</div>;
  return (
    <div className="grid3">
      {items.map((i) => <Metric key={i.key} i={i} on={open === i.key} onClick={() => onToggle(i.key)} />)}
    </div>
  );
}

function Metric({ i, on, onClick }: { i: Item; on: boolean; onClick: () => void }) {
  const crit = [i.caution !== null && `주의 ${i.caution}`, `위험 ${i.danger}`].filter(Boolean).join(' · ');
  return (
    <button className={`metric ${i.level}${on ? ' on' : ''}${i.value ? '' : ' zero'}`} aria-expanded={on} onClick={onClick}>
      <div className="row" style={{ gap: 8 }}>
        <b>{i.name}</b>
        {i.level !== '정상' && <span className={`tag ${i.level}`}>{i.level}</span>}
      </div>
      <div className="v">{i.value}<small>{i.unit}</small></div>
      <div className="small muted">{crit}{i.unit} 이상</div>
      <div className="small muted">{i.ge !== null ? `${i.base_name} ${num(i.base)}명 중 ${i.value}${i.unit} 이상 ${num(i.ge)}명` : i.what}</div>
    </button>
  );
}
