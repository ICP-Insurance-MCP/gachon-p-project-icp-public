import { toast } from '@plaidlabs/ui';
import type { Detail } from '../../api/types';
import { Reasons, Status } from '../../components/Status';
import { copy } from '../../lib/clipboard';

/** 화면 위에 붙어 있는 머리 영역: 조회 경로, 차주 요약, 질문 복사·PDF, 구역 이동. */
export default function Summary({ id, d, trail, onGo }: { id: string; d: Detail | null; trail: string[]; onGo: (id: string) => void }) {
  const ask = async () => {
    const ok = await copy(`차주 ${id}의 상태와 해당 지표를 근거 사고와 함께 설명하고, PDF 리포트를 만들어 줘.`);
    ok ? toast.success({ title: '질문 복사됨', description: 'AI 도구 입력창에 붙여 넣기' }) : toast.error({ title: '복사 실패' });
  };
  return (
    <div className="sticky">
      <div className="in">
        {trail.length > 1 && (
          <nav className="trail" aria-label="조회 경로">
            <span>조회 경로</span>
            {trail.map((t, i) => (i < trail.length - 1
              ? <span key={i}><button onClick={() => onGo(t)}>{t}</button> ›</span>
              : <span key={i} className="now">{t}</span>))}
          </nav>
        )}
        <div className="row">
          <b style={{ fontSize: 20, lineHeight: '28px' }}>차주 {id}</b>
          {d ? (
            <>
              <span className="muted">{[d.birth_yr && `${d.birth_yr}년생`, d.gender].filter(Boolean).join(' · ')}</span>
              <Status level={d.status} />
              {d.reasons.length ? <Reasons list={d.reasons} /> : <span className="muted">해당 지표 없음</span>}
              <span className="muted">{d.links.total ? `연결 ${d.links.total}명 (${d.links.depth}단계까지)` : '연결 인원 없음'}</span>
            </>
          ) : <><span className="skel" style={{ width: 56, height: 28 }} /><span className="skel" style={{ width: 200, height: 16 }} /></>}
          <span className="push row">
            <button className="btn sm" onClick={ask}>질문 복사</button>
            <a className="btn sm primary" href={`/api/borrowers/${id}/report.pdf`}>PDF</a>
          </span>
        </div>
        <div className="row">
          <nav className="anchors" aria-label="구역">
            <a href="#sec-criteria">기준별 데이터</a><a href="#sec-links">연결 관계</a><a href="#sec-history">사고 이력</a>
          </nav>
        </div>
      </div>
    </div>
  );
}
