import type { ReactNode } from 'react';
import type { GEdge } from '../../api/types';
import { ym } from '../../lib/format';

/** 두 사람이 함께 걸린 사고 목록. 선을 골랐을 때와 1단계 인원을 골랐을 때 같이 쓴다. */
export default function AccidentList({ title, edge, onClose, action }: { title?: string; edge: GEdge; onClose?: () => void; action?: ReactNode }) {
  return (
    <div className="box picked">
      <div className="row">
        {title && <b>{title}</b>}
        <span className={title ? 'muted' : ''} style={title ? undefined : { fontWeight: 700 }}>공통 사고 {edge.accidents.length}건</span>
        {onClose && <button className="btn sm push" onClick={onClose}>닫기</button>}
      </div>
      <div>
        {edge.accidents.map((a) => (
          <div key={a.accd_sn + a.dst} className="acc">
            <b>{ym(a.accd_dt)}</b>
            <span>{a.src} → {a.dst}</span>
            {a.loop && <span className="tag 위험">반복 관계</span>}
          </div>
        ))}
      </div>
      <span className="small muted">피보험자 → 피해자</span>
      {action}
    </div>
  );
}
