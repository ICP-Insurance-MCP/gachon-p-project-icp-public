import { useEffect, useMemo, useState } from 'react';
import { toast } from '@plaidlabs/ui';
import { api } from '../../api/client';
import type { CritChange, Stats } from '../../api/types';
import { num } from '../../lib/format';
import { useDebounced } from '../../lib/useDebounced';

// 입력칸 값은 글자로 들고 있다(빈칸 = 주의 기준값 없음)
export type Form = { items: Record<string, { caution: string; danger: string }>; overlap: string };
const toForm = (s: Stats): Form => ({
  overlap: String(s.overlap),
  items: Object.fromEntries(s.items.map((i) => [i.key, { caution: i.caution === null ? '' : String(i.caution), danger: String(i.danger) }])),
});

/** 기준표 입력값, 저장본과 달라진 목록, 적용 전 인원 미리보기, 적용·되돌리기. */
export function useCriteriaForm() {
  const [saved, setSaved] = useState<Stats | null>(null);
  const [form, setForm] = useState<Form | null>(null);
  const [after, setAfter] = useState<Stats | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => { api.criteria().then((s) => { setSaved(s); setForm(toForm(s)); }).catch(() => {}); }, []);

  const base = useMemo(() => (saved ? toForm(saved) : null), [saved]);
  const changes = useMemo(() => {
    if (!saved || !form || !base) return [];
    const out: string[] = [];
    saved.items.forEach((i) => {
      const a = base.items[i.key], b = form.items[i.key];
      const part = [a.caution !== b.caution && `주의 ${a.caution || '없음'} → ${b.caution || '없음'}${i.unit}`, a.danger !== b.danger && `위험 ${a.danger} → ${b.danger}${i.unit}`].filter(Boolean);
      if (part.length) out.push(`${i.name} · ${part.join(' · ')}`);
    });
    if (base.overlap !== form.overlap) out.push(`위험 전환 주의 지표 수 · ${base.overlap} → ${form.overlap}개`);
    return out;
  }, [saved, form, base]);
  const changed = changes.length > 0;

  const body = useMemo<CritChange | null>(() => form && {
    overlap: form.overlap,
    items: Object.entries(form.items).map(([key, v]) => ({ key, caution: v.caution === '' ? null : v.caution, danger: v.danger })),
  }, [form]);
  const slow = useDebounced(body, 300);

  useEffect(() => {
    if (!slow || !changed) { setAfter(null); setError(''); return; }
    let live = true;
    api.preview(slow).then((r) => { if (live) { setAfter(r.after); setError(''); } }).catch((e: Error) => { if (live) { setAfter(null); setError(e.message); } });
    return () => { live = false; };
  }, [slow, changed]);

  const edit = (key: string, field: 'caution' | 'danger', v: string) =>
    form && setForm({ ...form, items: { ...form.items, [key]: { ...form.items[key], [field]: v.replace(/\D/g, '') } } });
  const setOverlap = (v: string) => form && setForm({ ...form, overlap: v.replace(/\D/g, '') });
  const revert = () => saved && setForm(toForm(saved));
  const apply = () => {
    if (!body) return;
    setBusy(true);
    api.saveCriteria(body)
      .then((s) => { setSaved(s); setForm(toForm(s)); setAfter(null); toast.success({ title: '기준값 적용됨', description: `위험 ${num(s.counts.위험)}명 · 주의 ${num(s.counts.주의)}명` }); })
      .catch((e: Error) => toast.error({ title: '적용 실패', description: e.message }))
      .finally(() => setBusy(false));
  };

  return { saved, form, base, after, error, busy, changes, changed, edit, setOverlap, revert, apply };
}
