'use client';

import { useState, useEffect, useCallback } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/layout/AppShell';
import { Button, Card, Select } from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { apiFetch } from '@/lib/api';

const channels = { inbox: 'In-app history', email: 'Email', webhook: 'Workspace webhook',
  daily: 'Daily summary', weekly: 'Weekly health report' };
const base = '/notifications';

export default function Notifications() {
  const { scope } = useWorkspace();
  const [offset, page] = useState(0);
  const [data, show] = useState<any>();
  const [error, fail] = useState('');
  const [note, announce] = useState('');
  const [busy, setBusy] = useState(false);
  const refresh = useCallback(async () => {
    try { show(await apiFetch(base + '?offset=' + offset)); fail(''); }
    catch (e) { fail((e as Error).message); }
  }, [offset]);
  useEffect(() => { if (scope) void refresh(); }, [scope, refresh]);
  async function update(values?: FormData) {
    announce(''); setBusy(true);
    try {
      const body: Record<string, unknown> = {};
      if (values) {
        for (const key of Object.keys(channels)) body[key] = values.has(key);
        body.minimum = values.get('minimum');
        for (const key of ['quiet_from', 'quiet_until']) body[key] = values.get(key) ? Number(values.get(key)) : null;
        if ((body.quiet_from === null) !== (body.quiet_until === null)) throw Error('Select both hours or leave both off.');
      }
      await apiFetch(base + (values ? '/preferences' : '/read'), values ?
        {method:'PUT', body:JSON.stringify(body)} : {method:'POST'});
      announce(values ? 'Preferences saved.' : 'Inbox marked as read.');
      await refresh();
    } catch (e) { fail((e as Error).message); }
    finally { setBusy(false); }
  }
  return <AppShell title="Notifications" subtitle="Your alerts and delivery history in this workspace">
    {error && <p role="alert" className="mb-4 text-red-800">{error} <button className="underline" onClick={refresh}>Retry</button></p>}
    {!data && !error && <p role="status">Loading alerts…</p>}
    {data && <div className="grid gap-5 text-sm xl:grid-cols-[1fr_320px]">
      <section className="min-w-0 space-y-3">
        <div className="flex flex-wrap items-center gap-3"><h2 className="mr-auto font-bold">{data.unread} unread</h2>
          <Button variant="outline" onClick={refresh}>Refresh</Button>
          <Button disabled={!data.unread || busy} onClick={()=>update()}>Mark all read</Button></div>
        {!data.items.length && <Card className="p-6">No alerts yet. <Link href="/monitoring" className="underline">View your monitors</Link></Card>}
        {data.items.map((i:any) => <Card key={i.id} className="space-y-2 break-words p-5">
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
            <strong className={i.severity === 'critical' ? 'text-red-800' : 'text-ink'}>{i.severity.toUpperCase()}</strong>
            {i.channel} · {i.status} {i.channel === 'inbox' ? (!i.seen && ' · New') : ' · Attempts ' + i.attempts}
            <time className="ml-auto">{new Date(i.created).toLocaleString()}</time>
          </div>
          <p>{i.message}</p>
          {i.diagnostic && <p className="text-xs text-red-800">{i.diagnostic}</p>}
          {i.due && <p className="text-xs">Next attempt {new Date(i.due).toLocaleString()}</p>}
        </Card>)}
        {(offset > 0 || data.more) && <div className="flex gap-2">
          <Button disabled={!offset} onClick={()=>page(offset-50)}>Newer</Button>
          <Button disabled={!data.more} onClick={()=>page(offset+50)}>Older</Button></div>}
      </section>
      <Card className="h-fit p-5"><form className="space-y-4" key={JSON.stringify(data.preferences)}
        onSubmit={e=>{e.preventDefault(); update(new FormData(e.currentTarget));}}>
        <h2 className="font-bold">Delivery preferences</h2>
        {Object.entries(channels).map(([key,label])=><label key={key} className="flex items-center gap-2">
          <input name={key} type="checkbox" defaultChecked={data.preferences[key]} disabled={data.available[key] === false}/>
          {label}</label>)}
        <p className="text-xs text-muted">Email requires configured SMTP and a verified address. Only owners can enable an operator-configured webhook. Summaries use Info severity.</p>
        <label className="block">Minimum severity<Select name="minimum" defaultValue={data.preferences.minimum}>
          <option value="info">Info and above</option><option value="warning">Warning and above</option><option value="critical">Critical only</option>
        </Select></label>
        <p>Quiet hours for email and webhooks (UTC)</p>
        <div className="grid grid-cols-2 gap-2">{['quiet_from','quiet_until'].map((key,index)=><label key={key}>{index?'Until':'From'}
          <Select name={key} defaultValue={data.preferences[key] ?? ''}><option value="">Off</option>
          {Array.from({length:24},(_,i)=><option key={i} value={i}>{i}:00</option>)}</Select></label>)}</div>
        <Button variant="lime" disabled={busy}>Save preferences</Button>
        <p role="status">{note}</p>
      </form></Card>
    </div>}
  </AppShell>;
}
