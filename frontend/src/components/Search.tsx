import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import type { Brief } from '../api/types';
import { hitText, Status } from './Status';

/** 차주번호 검색. 입력하면 미리보기가 뜨고, Enter 나 줄을 누르면 그 차주 조회로 간다. */
export function Search({ big, autoFocus, onMiss }: { big?: boolean; autoFocus?: boolean; onMiss?: (q: string) => void }) {
  const nav = useNavigate();
  const [q, setQ] = useState('');
  const [list, setList] = useState<Brief[] | null>(null);
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(0);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const v = q.trim();
    if (!v) { setList(null); return; }
    let live = true;
    const t = setTimeout(() => api.search(v).then((r) => { if (live) { setList(r); setAt(0); } }).catch(() => {}), 150);
    return () => { live = false; clearTimeout(t); };
  }, [q]);

  useEffect(() => {
    const away = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener('mousedown', away);
    return () => document.removeEventListener('mousedown', away);
  }, []);

  const go = (id: string) => { setOpen(false); setQ(''); nav(`/borrower/${id}`, { state: { trail: [id] } }); };
  const submit = () => {
    const v = q.trim();
    if (!v) return;
    const hit = list?.find((b) => b.id === v) ?? (open ? list?.[at] : undefined);
    if (hit) return go(hit.id);
    api.search(v).then((r) => {
      const exact = r.find((b) => b.id === v);
      if (exact) go(exact.id);
      else if (onMiss) { setOpen(false); onMiss(v); }
      else go(v); // 없는 번호도 조회 화면에서 '조회 결과 없음'으로 보여 준다
    });
  };

  return (
    <div className={`search${big ? ' big' : ''}`} ref={box}>
      <input
        aria-label="차주번호 검색" placeholder={big ? '차주번호 입력 (예: 9000001)' : '차주번호 검색'} inputMode="numeric" autoFocus={autoFocus}
        value={q} onChange={(e) => { setQ(e.target.value.replace(/\D/g, '')); setOpen(true); }} onFocus={() => setOpen(true)}
        onKeyDown={(e) => {
          if (e.key === 'Enter') submit();
          else if (e.key === 'Escape') setOpen(false);
          else if (e.key === 'ArrowDown' && list) { e.preventDefault(); setAt((a) => Math.min(a + 1, list.length - 1)); }
          else if (e.key === 'ArrowUp') { e.preventDefault(); setAt((a) => Math.max(a - 1, 0)); }
        }}
      />
      {open && list && q && (
        <div className="suggest" role="listbox">
          {list.length === 0 && <div className="empty">차주번호 {q} 조회 결과 없음</div>}
          {list.map((b, i) => (
            <button key={b.id} role="option" aria-selected={i === at} className={i === at ? 'on' : ''} onMouseEnter={() => setAt(i)} onClick={() => go(b.id)}>
              <b>{b.id}</b>
              <Status level={b.status} small />
              <span className="small muted">{hitText(b)} · 연결 {b.links}명</span>
            </button>
          ))}
        </div>
      )}
      {big && <button className="btn primary" style={{ position: 'absolute', right: 6, top: 6, height: 40 }} onClick={submit}>조회</button>}
    </div>
  );
}
