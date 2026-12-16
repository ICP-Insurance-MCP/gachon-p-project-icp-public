import { useEffect, useState } from 'react';
import { Pagination } from '@plaidlabs/ui';
import { api } from '../../api/client';
import type { Targets } from '../../api/types';
import { Reasons, Status } from '../../components/Status';
import { num } from '../../lib/format';

const SORTS = [['status', '상태순'], ['acc', '사고 건수순'], ['links', '연결 인원순'], ['id', '차주번호순']];
const SIZE = 10;

/** 대상 목록: 상태가 위험·주의인 차주를 상태·지표로 거르고 정렬해 쪽 단위로 본다. */
export default function TargetList({ onOpen }: { onOpen: (id: string) => void }) {
  const [status, setStatus] = useState('all');
  const [metric, setMetric] = useState('');
  const [sort, setSort] = useState('status');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Targets | null>(null);

  useEffect(() => {
    let live = true;
    api.targets({ status, metric, sort, page, size: SIZE }).then((d) => live && setData(d)).catch(() => {});
    return () => { live = false; };
  }, [status, metric, sort, page]);

  const tabs: [string, string, number | undefined][] = [['all', '전체', data?.counts.all], ['위험', '위험', data?.counts.위험], ['주의', '주의', data?.counts.주의]];
  const from = data && data.total ? (data.page - 1) * data.size + 1 : 0;
  const to = data ? Math.min(data.page * data.size, data.total) : 0;

  return (
    <section className="card">
      <div className="row">
        <h2>대상 목록</h2>
        <span className="small muted">상태가 위험·주의인 차주</span>
      </div>
      <div className="row">
        <div className="seg" role="tablist" aria-label="상태">
          {tabs.map(([k, label, n]) => (
            <button key={k} role="tab" aria-selected={status === k} className={status === k ? 'on' : ''} onClick={() => { setStatus(k); setPage(1); }}>
              {label} {n !== undefined && num(n)}
            </button>
          ))}
        </div>
        <select className="sel push" aria-label="지표" value={metric} onChange={(e) => { setMetric(e.target.value); setPage(1); }}>
          <option value="">지표 전체</option>
          {data?.metrics.map((m) => <option key={m.key} value={m.key}>{m.name}</option>)}
        </select>
        <select className="sel" aria-label="정렬" value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }}>
          {SORTS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>
      <div className="scroll-x">
        <table className="tbl" style={{ minWidth: 720 }}>
          <thead><tr><th>차주번호</th><th>상태</th><th>해당 지표</th><th className="num">사고</th><th className="num">연결 인원</th></tr></thead>
          <tbody>
            {data?.rows.map((b) => (
              <tr key={b.id} className="link" tabIndex={0} onClick={() => onOpen(b.id)} onKeyDown={(e) => e.key === 'Enter' && onOpen(b.id)}>
                <td><b>{b.id}</b></td>
                <td><Status level={b.status} small /></td>
                <td><div className="row" style={{ gap: 6 }}><Reasons list={b.reasons} max={4} /></div></td>
                <td className="num">{b.acc_all}건</td>
                <td className="num">{b.links ? `${b.links}명` : '-'}</td>
              </tr>
            ))}
            {data && data.rows.length === 0 && <tr><td colSpan={5} className="muted" style={{ textAlign: 'center', padding: 28 }}>해당 차주 없음</td></tr>}
            {!data && Array.from({ length: 6 }, (_, i) => <tr key={i}><td colSpan={5}><div className="skel" style={{ height: 20 }} /></td></tr>)}
          </tbody>
        </table>
      </div>
      {data && data.total > 0 && (
        <div className="row">
          <span className="small muted">{num(from)}–{num(to)} / {num(data.total)}명</span>
          <div className="push"><Pagination currentPage={data.page} totalPages={data.pages} onPageChange={setPage} maxVisiblePages={5} /></div>
        </div>
      )}
    </section>
  );
}
