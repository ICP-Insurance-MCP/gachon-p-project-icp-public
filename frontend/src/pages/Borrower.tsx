import { useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { hitText } from '../components/Status';
import EvidencePanel from '../features/borrower/EvidencePanel';
import HistorySection from '../features/borrower/HistorySection';
import LinkSection from '../features/borrower/LinkSection';
import MetricGrid from '../features/borrower/MetricGrid';
import Summary from '../features/borrower/Summary';
import { useBorrower } from '../features/borrower/useBorrower';

export default function Borrower() {
  const { id = '' } = useParams();
  const nav = useNavigate();
  const loc = useLocation();
  const given = (loc.state as { trail?: string[] } | null)?.trail;
  const trail = given && given[given.length - 1] === id ? given : [id];
  const { d, g, missing, open, setOpen, evi, years, setYears, h } = useBorrower(id);
  const [arrows, setArrows] = useState(true);   // 없는 번호 화면을 거쳐도 유지되게 여기 둔다

  // 조회 경로에 이미 있는 차주면 그 자리까지 되돌리고, 아니면 뒤에 붙인다
  const go = (to: string) => {
    const at = trail.indexOf(to);
    nav(`/borrower/${to}`, { state: { trail: at >= 0 ? trail.slice(0, at + 1) : [...trail, to] } });
  };

  if (missing) {
    return (
      <main className="page">
        <div className="card">
          <div className="empty">
            <b style={{ fontSize: 16 }}>차주번호 {id} 조회 결과 없음</b>
          </div>
        </div>
      </main>
    );
  }

  return (
    <>
      <Summary id={id} d={d} trail={trail} onGo={go} />
      <main className="page">
        <section className="card" id="sec-criteria" style={{ scrollMarginTop: 150 }}>
          <div className="row">
            <h2>기준별 데이터</h2>
            {d && <span className="muted">{hitText(d)} / {d.items.length}</span>}
            <span className="push small muted">지표 선택: 근거 사고</span>
          </div>
          <MetricGrid items={d?.items ?? null} open={open} onToggle={(key) => setOpen(open === key ? null : key)} />
          {open && <EvidencePanel evi={evi} onClose={() => setOpen(null)} />}
        </section>
        <LinkSection id={id} g={g} arrows={arrows} onArrows={setArrows} onGo={go} />
        <HistorySection h={h} years={years} onYears={setYears} />
        <span className="small muted">조회 지표이며 보험사기 여부를 판단하지 않습니다.</span>
      </main>
    </>
  );
}
