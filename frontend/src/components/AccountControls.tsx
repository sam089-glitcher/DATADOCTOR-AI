'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { apiFetch } from '@/lib/api';
import { Button, Input } from '@/components/ui/primitives';

type Account = {email: boolean; verified?: boolean; deletion_requested?: boolean};

export function AccountControls({ recovery = false }: { recovery?: boolean }) {
  const [state, setState] = useState<Account>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const load = useCallback(async () => {
    setError('');
    try { setState(await apiFetch<Account>(recovery ? '/auth/options' : '/account')); }
    catch { setError('Account options unavailable.'); }
  }, [recovery]);
  useEffect(() => { load(); }, [load]);

  async function submit(event: React.FormEvent<HTMLFormElement>, path: string, success: string) {
    event.preventDefault();
    const form = event.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    if (path === '/account/deletion' && !confirm(state?.deletion_requested ?
      'Withdraw your deletion request?' : 'Submit the request for review? This does not immediately remove your account.')) return;
    setBusy(true);
    setMessage('');
    setError('');
    try {
      await apiFetch(path, {method:'POST', body:JSON.stringify({...body,
        request_deletion: path === '/account/deletion' ? !state?.deletion_requested : undefined})});
      form.reset();
      setMessage(success);
      if (!recovery) await load();
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  if (!state) return <p className="mt-4 text-sm">{error ?
    <button className="underline" onClick={load}>Retry loading account options</button> : 'Loading account options…'}</p>;
  if (recovery && !state.email) return null;
  return <div className="mt-5 space-y-4 text-sm">
    {state.verified && <p>Email verified</p>}
    {state.email && !state.verified && <details className="space-y-3">
      <summary className="cursor-pointer font-semibold">{recovery ? 'Forgot password?' : 'Verify your email'}</summary>
      <form className="space-y-3" onSubmit={e => submit(e, recovery ? '/auth/recovery' : '/account/verification',
        'If the address is registered, check your inbox. Codes expire after 15 minutes.')}>
        {recovery && <label className="block">Recovery email<Input type="email" name="email" required autoComplete="email"/></label>}
        <Button size="sm" disabled={busy} variant="outline">Request code</Button>
      </form>
      <form className="space-y-3" onSubmit={e => submit(e, recovery ? '/auth/reset' : '/account/verify',
        recovery ? 'Password updated. Sign in with the new password.' : 'Verification complete.')}>
        <label className="block">Email code<Input name="code" autoComplete="one-time-code" required minLength={32} maxLength={100}/></label>
        {recovery && <label className="block">New password<Input name="password" type="password" required minLength={8} maxLength={128} autoComplete="new-password"/></label>}
        <Button size="sm" disabled={busy}>{recovery ? 'Reset password' : 'Confirm email'}</Button>
      </form>
    </details>}
    {!recovery && <details className="space-y-3">
      <summary className="cursor-pointer font-semibold">{state.deletion_requested ? 'Deletion pending review' : 'Request account deletion'}</summary>
      <p>Your request goes to the server administrator for review. Your account stays active until that review. You can withdraw the request here.</p>
      <form className="space-y-3" onSubmit={e => submit(e, '/account/deletion',
        state.deletion_requested ? 'Request withdrawn.' : 'Request recorded for review.')}>
        <label className="block">Current password<Input name="password" type="password" autoComplete="current-password" required /></label>
        <Button variant="danger" disabled={busy} size="sm">{state.deletion_requested ? 'Withdraw request' : 'Submit for review'}</Button>
      </form>
    </details>}
    {error && <p role="alert" className="text-red-800">{error}</p>}
    {message && <p role="status">{message}</p>}
  </div>;
}
