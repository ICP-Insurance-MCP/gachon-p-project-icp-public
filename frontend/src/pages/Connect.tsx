import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Button, Loading } from '@plaidlabs/ui';
import { api } from '../api/client';
import type { ConnectRequest } from '../api/types';
import { Logo } from '../components/Logo';

/** AI 도구가 연결을 요청했을 때 뜨는 허용 화면. 허용하거나 취소하면 AI 도구로 돌아간다. */
export default function Connect({ user }: { user: string }) {
  const req = useSearchParams()[0].get('req') ?? '';
  const [info, setInfo] = useState<ConnectRequest | null | undefined>(undefined); // undefined: 확인 중, null: 없는 요청
  const [busy, setBusy] = useState<'allow' | 'deny' | null>(null);

  useEffect(() => { api.connectRequest(req).then(setInfo).catch(() => setInfo(null)); }, [req]);

  const decide = (allow: boolean) => {
    setBusy(allow ? 'allow' : 'deny');
    api.decide(req, allow).then((r) => window.location.assign(r.url)).catch(() => { setInfo(null); setBusy(null); });
  };

  return (
    <div className="login">
      <div className="consent">
        <div className="brand"><Logo /><b>ICP</b><span>보험 위험 지표 조회</span></div>
        {info === undefined && <Loading size="lg" color="blue" aria-label="불러오는 중" />}
        {info === null && (
          <>
            <h1>연결 요청 만료</h1>
            <span className="muted">AI 도구에서 다시 연결해 주세요.</span>
          </>
        )}
        {info && (
          <>
            <h1>AI 도구 연결</h1>
            <p><b>{info.client}</b>에서 ICP 조회 연결을 요청했습니다.</p>
            <div className="kv">
              <span className="muted">계정</span><b>{user}</b>
              <span className="muted">허용 범위</span><span>차주 조회, PDF 리포트, 기준값 변경</span>
              <span className="muted">돌아갈 곳</span><code>{info.back}</code>
            </div>
            <div className="row">
              <Button variant="outline" color="gray" size="lg" loading={busy === 'deny'} isDisabled={busy !== null} onClick={() => decide(false)}>취소</Button>
              <Button variant="filled" color="blue" size="lg" loading={busy === 'allow'} isDisabled={busy !== null} onClick={() => decide(true)}>허용</Button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
