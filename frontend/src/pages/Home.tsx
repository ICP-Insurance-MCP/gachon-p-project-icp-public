import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search } from '../components/Search';
import TargetList from '../features/home/TargetList';
import { recent } from '../lib/recent';

export default function Home() {
  const nav = useNavigate();
  const [miss, setMiss] = useState('');
  const open = (id: string) => nav(`/borrower/${id}`, { state: { trail: [id] } });

  return (
    <main className="page">
      <section className="hero">
        <h1>차주번호 조회</h1>
        <div className="row"><Search big autoFocus onMiss={setMiss} /></div>
        {miss && (
          <div className="empty">
            <b style={{ fontSize: 16 }}>차주번호 {miss} 조회 결과 없음</b>
          </div>
        )}
        {recent.list().length > 0 && (
          <div className="row">
            <span className="small muted">최근 조회</span>
            {recent.list().map((id) => <button key={id} className="pill" onClick={() => open(id)}>{id}</button>)}
          </div>
        )}
      </section>
      <TargetList onOpen={open} />
    </main>
  );
}
