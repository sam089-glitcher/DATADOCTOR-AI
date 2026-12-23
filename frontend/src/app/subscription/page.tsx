'use client';

import { useEffect, useState } from 'react';
import { AppShell } from '@/components/layout/AppShell';
import { Card, Button, Select } from '@/components/ui/primitives';
import { PlanList, type Limits } from '@/components/PlanList';
import { useWorkspace } from '@/context/workspace-context';
import { apiFetch } from '@/lib/api';
import { formatBytes } from '@/lib/utils';

type Subscription = {
  id: string; plan: string; status: string; ends: string; period: string; limits: Limits;
  pending?: {plan:string;period:string}; warnings:string[];
  usage: { datasets:number; workspaces:number; members:number; stored_bytes: number; unmeasured_versions:number; raw_bytes: number; monitors: number; sources: number; training_jobs: number };
  history: { action: string; plan: string; period: string; at: string }[];
};

export default function SubscriptionPage() {
  const { scope } = useWorkspace();
  const [data, setData] = useState<Subscription>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function refresh(cancel = false) {
    if (cancel && !confirm('End access at the end of this period? If you are in grace, access will end now.')) return;
    setBusy(true);
    setError('');
    try {
      if (cancel) await apiFetch('/subscription/cancel', { method: 'POST' });
      setData(await apiFetch<Subscription>('/subscription'));
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  async function change(body:Record<string,unknown>) {
    setBusy(true);
    try {
      await apiFetch('/subscription/request',{method:'POST',body:JSON.stringify(body)});
      await refresh();
    } catch(e){setError((e as Error).message);setBusy(false);}
  }
  useEffect(() => { if (scope) refresh(); }, [scope]);
  const owner = scope?.role === 'owner';
  return <AppShell title="Usage & subscription" subtitle="Limits apply across the organization">
    <div className="space-y-6 text-sm">
      {error && <p role="alert">{error} <button className="underline" onClick={() => refresh()}>Retry</button></p>}
      {busy && <p role="status">Checking access…</p>}
      {data && <>
        <Card className="space-y-4 p-6">
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="mr-auto font-display text-xl font-bold capitalize">{data.plan} · {data.status}</h2>
            <p>Period ends {new Date(data.ends).toLocaleDateString()}</p>
            {owner && data.plan !== 'trial' && ['active', 'grace'].includes(data.status) &&
              <Button size="sm" variant="outline" disabled={busy} onClick={() => refresh(true)}>Cancel subscription</Button>}
          </div>
          {data.status === 'expired' && <p role="alert">Access has expired. Owners can still download existing files.</p>}
          {data.warnings.length>0 && <p role="alert" className="text-amber-900">At least 80% used or over limit · {data.warnings.join(', ')}</p>}
          {!!data.usage.unmeasured_versions && <p role="alert">Storage excludes {data.usage.unmeasured_versions} older versions awaiting measurement.</p>}
          <dl className="grid gap-4 border-t pt-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              ['Measured storage', formatBytes(data.usage.stored_bytes) + ' / ' + data.limits.storage_mb + ' MiB'],
              ['Connections', data.usage.sources + ' / ' + data.limits.monitors],
              ['Monitors', data.usage.monitors + ' / ' + data.limits.monitors],
              ['Datasets', data.usage.datasets + ' / ' + data.limits.datasets],
              ['Workspaces', data.usage.workspaces + ' / ' + data.limits.workspaces],
              ['Team seats', data.usage.members + ' / ' + data.limits.members],
              ['Monitoring history', data.limits.monitors ? data.limits.history_days + ' days' : 'No monitoring'],
              ['Training jobs this term', data.usage.training_jobs + ' / ' + data.limits.training_jobs],
            ].map(([label, value]) => <div key={label}><dt className="text-xs text-muted">{label}</dt>
              <dd className="mt-1 text-base font-bold tabular-nums">{value}</dd></div>)}
          </dl>
        </Card>
        <h2 className="font-display text-xl font-bold">Plans</h2>
        <PlanList />
        {owner && <Card className="space-y-3 p-5">
          <h3 className="font-bold">Request a plan change</h3>
          <p>Access stays unchanged until an operator approves the request. A lower limit may pause monitors. Files are preserved.</p>
          {data.pending ? <div className="flex flex-wrap items-center gap-3">Pending · {data.pending.plan} · {data.pending.period}
            <Button variant="outline" disabled={busy} onClick={()=>change({})}>Withdraw plan request</Button></div> :
            <form className="flex flex-wrap items-end gap-3" onSubmit={e=>{e.preventDefault();change(Object.fromEntries(new FormData(e.currentTarget)));}}>
              <label>Plan<Select name="plan">{['starter','professional','business','enterprise'].map(p=><option key={p}>{p}</option>)}</Select></label>
              <label>Term<Select name="period"><option>monthly</option><option>annual</option></Select></label>
              <Button disabled={busy} variant="lime">Submit request</Button>
            </form>}
        </Card>}
        <p className="break-words text-muted"> No payments are processed here. Organization ID <code className="break-all">{data.id}</code></p>
        {owner && <Card className="space-y-3 p-5">
          <h2 className="font-bold">Access history</h2>
          {!data.history.length && <p>No changes recorded.</p>}
          {data.history.map((event, i) => <p key={i} className="flex flex-wrap justify-between gap-2 border-t pt-3">
            <span>{event.action} · {event.plan} · {event.period}</span>
            <time>{new Date(event.at).toLocaleString()}</time>
          </p>)}
        </Card>}
      </>}
    </div>
  </AppShell>;
}
