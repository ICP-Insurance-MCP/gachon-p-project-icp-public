import { useEffect, useState } from 'react';
import { api, ApiError } from '../../api/client';
import type { Detail, Evidence, Graph, History } from '../../api/types';
import { recent } from '../../lib/recent';

/** 차주 한 명의 조회 자료: 상세·연결 관계, 사고 이력(기간별), 펼친 지표의 근거 사고. */
export function useBorrower(id: string) {
  const [d, setD] = useState<Detail | null>(null);
  const [g, setG] = useState<Graph | null>(null);
  const [missing, setMissing] = useState(false);
  const [open, setOpen] = useState<string | null>(null);      // 근거 사고를 펼친 지표
  const [evi, setEvi] = useState<Evidence | null>(null);
  const [years, setYears] = useState(5);
  const [h, setH] = useState<History | null>(null);

  useEffect(() => {
    let live = true;
    setD(null); setG(null); setH(null); setMissing(false); setOpen(null); setEvi(null);
    window.scrollTo({ top: 0 });
    Promise.all([api.detail(id), api.graph(id)])
      .then(([dd, gg]) => { if (live) { setD(dd); setG(gg); recent.add(id); } })
      .catch((e) => { if (live && e instanceof ApiError && e.status === 404) setMissing(true); });
    return () => { live = false; };
  }, [id]);

  useEffect(() => {
    let live = true;
    setH(null);
    api.history(id, years).then((x) => live && setH(x)).catch(() => {});
    return () => { live = false; };
  }, [id, years]);

  useEffect(() => {
    if (!open) { setEvi(null); return; }
    let live = true;
    api.evidence(id, open).then((x) => live && setEvi(x)).catch(() => {});
    return () => { live = false; };
  }, [id, open]);

  return { d, g, missing, open, setOpen, evi, years, setYears, h };
}
