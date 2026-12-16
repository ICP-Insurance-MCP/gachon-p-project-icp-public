import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { McpInfo } from '../api/types';
import CallLog from '../features/plugin/CallLog';
import PluginSettings from '../features/plugin/PluginSettings';

export default function AiTools() {
  const [m, setM] = useState<McpInfo | null>(null);

  useEffect(() => {
    const load = () => api.mcp().then(setM).catch(() => {});
    load();
    const t = setInterval(load, 5000); // 최근 호출 내역을 새로 읽는다
    return () => clearInterval(t);
  }, []);

  if (!m) return <main className="page"><h1>AI 도구 연결</h1><div className="card"><div className="skel" style={{ height: 320 }} /></div></main>;

  return (
    <main className="page">
      <div className="row">
        <h1>AI 도구 연결</h1>
        {m.connections.length > 0 && <span className="ok">연결됨</span>}
      </div>
      <div className="two">
        <PluginSettings m={m} onChange={setM} />
        <CallLog calls={m.calls} />
      </div>
    </main>
  );
}
