import { useState, type FormEvent } from 'react';
import { Button, TextField } from '@plaidlabs/ui';
import { api } from '../api/client';
import { Logo } from '../components/Logo';

export default function Login({ onDone }: { onDone: () => void }) {
  const [id, setId] = useState('');
  const [pw, setPw] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErr('');
    api.login(id.trim(), pw).then(onDone).catch((x: Error) => setErr(x.message)).finally(() => setBusy(false));
  };

  return (
    <div className="login">
      <form onSubmit={submit}>
        <div className="brand"><Logo /><b>ICP</b><span>보험 위험 지표 조회</span></div>
        <h1>로그인</h1>
        <TextField label="아이디" value={id} onChange={(e) => setId(e.target.value)} autoComplete="username" autoFocus />
        <TextField label="비밀번호" type="password" value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="current-password"
          state={err ? 'error' : 'default'} guideText={err || undefined} />
        <Button type="submit" variant="filled" color="blue" size="lg" loading={busy} isDisabled={!id || !pw}>로그인</Button>
      </form>
    </div>
  );
}
