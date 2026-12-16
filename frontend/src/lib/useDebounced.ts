import { useEffect, useState } from 'react';

/** 값이 바뀌면 조금 기다렸다가 돌려준다(입력 중 요청을 줄인다). */
export function useDebounced<T>(value: T, ms: number) {
  const [v, setV] = useState(value);
  useEffect(() => { const t = setTimeout(() => setV(value), ms); return () => clearTimeout(t); }, [value, ms]);
  return v;
}
