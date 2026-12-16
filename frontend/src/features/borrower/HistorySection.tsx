import { Fragment, useState } from 'react';
import type { Claim, History } from '../../api/types';
import { won, ym } from '../../lib/format';
import MonthlyChart from './MonthlyChart';

const PERIODS: [number, string][] = [[5, '최근 5년'], [3, '최근 3년'], [1, '최근 1년'], [0, '전체 기간']];

/** 용어에 뜻이 있으면 점선 밑줄과 도움말을 붙인다. '종결·미결'처럼 함께 적힌 것은 낱말마다. */
function Term({ text, terms }: { text: string; terms: Record<string, string> }) {
  const parts = text.split('·');
  return <>{parts.map((t, k) => <Fragment key={k}>{k > 0 && '·'}{terms[t] ? <span className="term" title={terms[t]}>{t}</span> : t}</Fragment>)}</>;
}

/** 지급 내역 요약: 같은 지급사유·심사결과는 한 번만, 여러 줄이면 ×n. */
function summary(c: Claim) {
  const seen = new Map<string, { resn: string; judg: string; n: number }>();
  for (const p of c.지급내역) {
    const k = `${p.지급사유}|${p.심사결과}`;
    const x = seen.get(k);
    if (x) x.n += 1; else seen.set(k, { resn: p.지급사유, judg: p.심사결과, n: 1 });
  }
  return [...seen.values()];
}

/** 사고 이력 구역: 기간 선택, 월별 지급액, 전체 이력 표. 청구 줄을 누르면 지급 내역이 펼쳐진다. */
export default function HistorySection({ h, years, onYears }: { h: History | null; years: number; onYears: (v: number) => void }) {
  const [open, setOpen] = useState<string | null>(null);
  const terms = h?.용어 ?? {};
  return (
    <section className="card" id="sec-history" style={{ scrollMarginTop: 150 }}>
      <div className="row">
        <h2>사고 이력</h2>
        {h && <span className="muted">{h.건수}건 · {ym(h.월별[0]?.ym)} ~ {ym(h.조회기간.끝)}</span>}
        <select className="sel push" aria-label="조회 기간" value={years} onChange={(e) => onYears(Number(e.target.value))}>
          {PERIODS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </div>
      {!h ? <div className="skel" style={{ height: 160 }} /> : h.건수 === 0 ? <span className="muted">해당 기간 사고 없음</span> : (
        <>
          <MonthlyChart rows={h.월별} />
          <div className="scroll-x">
            <table className="tbl" style={{ minWidth: 760 }}>
              <thead><tr><th>사고월</th><th>역할</th><th>보험종류</th><th>지급 내역</th><th className="num">지급액</th><th>표시</th></tr></thead>
              <tbody>
                {h.청구.map((c) => {
                  const key = `${c.사고번호}-${c.청구번호}-${c.역할}`;
                  const on = open === key;
                  const marks = [c.미수선수리비 ? '미수선수리비' : '', (c.접수지연개월 ?? 0) >= 3 ? '접수 지연' : '', c.연체중 ? '연체 중' : ''].filter(Boolean);
                  return (
                    <Fragment key={key}>
                      <tr className={`link${on ? ' open' : ''}`} onClick={() => setOpen(on ? null : key)} aria-expanded={on}>
                        <td>{ym(c.사고월)}</td><td><Term text={c.역할} terms={terms} /></td><td>{c.보험종류}</td>
                        <td>{c.지급내역.length ? summary(c).map((x, k) => (
                          <Fragment key={k}>{k > 0 && ', '}{x.resn} <Term text={x.judg} terms={terms} />{x.n > 1 && ` ×${x.n}`}</Fragment>
                        )) : '-'}</td>
                        <td className="num">{won(c.지급액_천원)}</td>
                        <td className="muted">{marks.length ? marks.map((m, k) => (
                          <Fragment key={k}>{k > 0 && ' · '}<Term text={m} terms={terms} />{m === '접수 지연' && ` ${c.접수지연개월}개월`}</Fragment>
                        )) : '-'}</td>
                      </tr>
                      {on && (
                        <tr className="sub"><td colSpan={6}>
                          {c.지급내역.length ? (
                            <table className="tbl">
                              <thead><tr><th>증권번호</th><th>보험종류</th><th>지급대상</th><th>지급사유</th><th>심사결과</th><th>지급월</th><th className="num">지급액</th></tr></thead>
                              <tbody>
                                {c.지급내역.map((p, k) => (
                                  <tr key={k}>
                                    <td>{p.증권번호}</td><td>{p.보험종류}</td><td>{p.지급대상}</td><td>{p.지급사유}</td>
                                    <td><Term text={p.심사결과} terms={terms} />{p.미수선수리비 ? <> · <Term text="미수선수리비" terms={terms} /></> : null}</td>
                                    <td>{p.지급월.split('~').map(ym).join(' ~ ')}</td><td className="num">{won(p.지급액_천원)}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          ) : <span className="muted">지급 내역 없음</span>}
                        </td></tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}
