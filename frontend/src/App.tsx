import { useCallback, useEffect, useState } from 'react';
import { Navigate, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { Loading } from '@plaidlabs/ui';
import { api } from './api/client';
import type { Me } from './api/types';
import { Header } from './components/Header';
import Login from './pages/Login';
import Home from './pages/Home';
import Borrower from './pages/Borrower';
import Criteria from './pages/Criteria';
import AiTools from './pages/AiTools';
import Connect from './pages/Connect';

/** 로그인 여부를 확인해 로그인 화면이나 본 화면으로 보낸다. 본 화면은 머리 메뉴 아래에 라우트별로 붙는다. */
export default function App() {
  const [me, setMe] = useState<Me | null | undefined>(undefined); // undefined: 확인 중, null: 로그인 전
  const nav = useNavigate();
  const loc = useLocation();

  const load = useCallback(() => api.me().then(setMe).catch(() => setMe(null)), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    const out = () => setMe(null);
    window.addEventListener('icp:unauth', out);
    return () => window.removeEventListener('icp:unauth', out);
  }, []);

  if (me === undefined) return <div className="login"><Loading size="lg" color="blue" aria-label="불러오는 중" /></div>;
  if (me === null) return loc.pathname === '/login' ? <Login onDone={load} /> : <Navigate to="/login" replace state={{ from: loc.pathname + loc.search }} />;
  if (loc.pathname === '/login') {
    const next = new URLSearchParams(loc.search).get('next') ?? '';
    if (next.startsWith('/reports/')) { window.location.replace(next); return null; } // 로그인 전에 열려던 PDF 로 돌아간다
    return <Navigate to={(loc.state as { from?: string } | null)?.from ?? '/'} replace />;
  }
  if (loc.pathname === '/connect') return <Connect user={me.id} />;

  const logout = () => api.logout().finally(() => { setMe(null); nav('/login'); });
  return (
    <Routes>
      <Route element={<><Header user={me.id} onLogout={logout} search={loc.pathname !== '/'} /><Outlet context={me} /></>}>
        <Route path="/" element={<Home />} />
        <Route path="/borrower/:id" element={<Borrower />} />
        <Route path="/criteria" element={<Criteria />} />
        <Route path="/ai" element={<AiTools />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
