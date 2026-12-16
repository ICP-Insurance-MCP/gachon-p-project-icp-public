import type { Evidence } from '../../api/types';
import { ym } from '../../lib/format';

/** 고른 지표의 근거 사고 표. 열 이름과 줄은 서버가 정해 준 대로 그린다. */
export default function EvidencePanel({ evi, onClose }: { evi: Evidence | null; onClose: () => void }) {
  return (
    <div className="evi">
      <div className="row">
        <b>{evi?.name ?? '근거 사고'}</b>
        {evi && <span className="small muted">{evi.what}{evi.period && ` · ${ym(evi.period.start)} ~ ${ym(evi.period.end)}`}</span>}
        <button className="btn sm push" onClick={onClose}>닫기</button>
      </div>
      {!evi ? <div className="skel" style={{ height: 60 }} /> : evi.rows.length === 0 ? <span className="muted">해당 사고 없음</span> : (
        <div className="scroll-x">
          <table className="tbl">
            <thead><tr>{evi.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
            <tbody>{evi.rows.map((r, k) => <tr key={k}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody>
          </table>
        </div>
      )}
    </div>
  );
}
