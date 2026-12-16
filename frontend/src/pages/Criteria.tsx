import CriteriaTable from '../features/criteria/CriteriaTable';
import PreviewBand, { LEVELS } from '../features/criteria/PreviewBand';
import { useCriteriaForm } from '../features/criteria/useCriteriaForm';
import { num } from '../lib/format';

export default function Criteria() {
  const { saved, form, base, after, error, busy, changes, changed, edit, setOverlap, revert, apply } = useCriteriaForm();

  if (!saved || !form || !base) return <main className="page"><h1>기준표</h1><div className="card"><div className="skel" style={{ height: 420 }} /></div></main>;

  return (
    <main className="page">
      <h1>기준표</h1>
      <section className="card">
        <div className="row">
          <h2>지표별 기준값</h2>
          <button className="btn primary push" disabled={!changed || !!error || busy} onClick={apply}>기준값 적용</button>
        </div>
        <div className="cnt4">
          <div><div className="k">사고 관계자</div><div className="n">{num(saved.total)}명</div></div>
          {LEVELS.map((l) => <div key={l} className={l}><div className="k">{l}</div><div className="n">{num(saved.counts[l])}명</div></div>)}
        </div>
        {changed && <PreviewBand saved={saved} after={after} error={error} changes={changes} onRevert={revert} />}
        <CriteriaTable saved={saved} form={form} base={base} after={after} onEdit={edit} />
        <div className="row" style={{ background: 'var(--bg)', borderRadius: 10, padding: '12px 14px' }}>
          <b>종합 상태</b><span style={{ color: 'var(--ink2)' }}>지표별 상태 중 최고 단계</span><span style={{ color: 'var(--faint)' }}>·</span>
          <label className="row" style={{ gap: 8, color: 'var(--ink2)' }}>주의 지표
            <input className={`inp${form.overlap !== base.overlap ? ' changed' : ''}`} style={{ width: 56 }} inputMode="numeric" aria-label="위험 전환 주의 지표 수" value={form.overlap}
              onChange={(e) => setOverlap(e.target.value)} />
            개 이상 시 위험</label>
        </div>
        <span className="small muted">기준값별 해당 인원은 그 값 이상인 인원. 조회 지표이며 보험사기 여부를 판단하지 않습니다.</span>
      </section>
    </main>
  );
}
