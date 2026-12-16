import type { McpInfo } from '../../api/types';

export default function CallLog({ calls }: { calls: McpInfo['calls'] }) {
  return (
    <section className="card">
      <div className="row"><h2>최근 호출 내역</h2><span className="muted">{calls.length}건</span></div>
      {calls.length === 0 ? <span className="muted">호출 내역 없음</span> : (
        <table className="tbl">
          <thead><tr><th>시각</th><th>도구</th><th>대상</th></tr></thead>
          <tbody>{calls.map((c, k) => <tr key={k}><td>{c.time}</td><td><code>{c.tool}</code></td><td>{c.id}</td></tr>)}</tbody>
        </table>
      )}
    </section>
  );
}
