import { NavLink, Link } from 'react-router-dom';
import { Logo } from './Logo';
import { Search } from './Search';

export function Header({ user, onLogout, search = true }: { user: string; onLogout: () => void; search?: boolean }) {
  const cls = ({ isActive }: { isActive: boolean }) => (isActive ? 'on' : '');
  return (
    <header className="top">
      <Link to="/" className="brand"><Logo /><b>ICP</b><span>보험 위험 지표 조회</span></Link>
      <nav className="gnb" aria-label="주 메뉴">
        <NavLink to="/" end className={cls}>홈</NavLink>
        <NavLink to="/criteria" className={cls}>기준표</NavLink>
        <NavLink to="/ai" className={cls}>AI 도구 연결</NavLink>
      </nav>
      {search ? <div className="push" style={{ display: 'flex', flex: '1 1 240px', justifyContent: 'flex-end' }}><Search /></div> : <span className="push" />}
      <div className="gnb">
        <span className="muted">{user}</span>
        <button onClick={onLogout}>로그아웃</button>
      </div>
    </header>
  );
}
