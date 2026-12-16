import { useState } from 'react';
import { toast } from '@plaidlabs/ui';
import { api } from '../../api/client';
import type { McpInfo } from '../../api/types';
import { say } from './say';

/** 연결 카드: AI 도구에 붙여 넣는 프롬프트와 이 계정으로 연결된 AI 도구. */
export default function PluginSettings({ m, onChange }: { m: McpInfo; onChange: (m: McpInfo) => void }) {
  const [open, setOpen] = useState(false);
  const cut = (id: string, client: string) => {
    if (!window.confirm(`${client} 연결을 해제할까요? 다시 쓰려면 AI 도구에서 로그인해야 합니다.`)) return;
    api.disconnect(id).then((x) => { onChange(x); toast.success({ title: '연결 해제됨' }); }).catch((e: Error) => toast.error({ title: '연결 해제 실패', description: e.message }));
  };

  return (
    <section className="card">
      <h2>연결 방법</h2>
      <ol className="flow">
        <li>
          <b>프롬프트를 복사해 AI 도구에 붙여 넣기</b>
          <span className="muted">Claude Code나 Codex에 붙여 넣으면 AI가 연결을 진행합니다.</span>
          <pre className={open ? 'code prompt open' : 'code prompt'}>{m.prompt}</pre>
          <div className="row">
            <button className="btn sm primary" onClick={() => say(m.prompt, '프롬프트')}>프롬프트 복사</button>
            <button className="btn sm" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? '접기' : '전체 보기'}</button>
          </div>
        </li>
        <li>
          <b>브라우저에서 로그인하기</b>
          <span className="muted">브라우저가 열리면 ICP 계정으로 로그인하고 허용합니다.</span>
        </li>
        <li>
          <b>새 세션을 열고 사용하기</b>
          <span className="muted">AI 도구의 새 세션에서 차주번호로 질문합니다.</span>
        </li>
      </ol>
      <div className="row"><h2>연결된 AI 도구</h2><span className="muted">{m.connections.length}개</span></div>
      {m.connections.length === 0 ? <span className="muted">연결된 AI 도구 없음</span> : (
        <table className="tbl">
          <thead><tr><th>AI 도구</th><th>연결 시각</th><th /></tr></thead>
          <tbody>{m.connections.map((c) => (
            <tr key={c.id}><td>{c.client}</td><td>{c.since}</td><td className="num"><button className="btn sm" onClick={() => cut(c.id, c.client)}>연결 해제</button></td></tr>
          ))}</tbody>
        </table>
      )}
    </section>
  );
}
