'use client';

import { useState, useEffect, useCallback } from 'react';
import { AppShell } from '@/components/layout/AppShell';
import { Button, Card, Input, Select } from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { apiFetch } from '@/lib/api';
import { formatBytes } from '@/lib/utils';

export default function Platform() {
  const {scope}=useWorkspace();
  const [offset,page]=useState(0);
  const [data,show]=useState<any>();
  const [error,fail]=useState('');
  const [busy,wait]=useState(false);
  const load=useCallback(async()=>{
    try {show(await apiFetch('/platform?offset='+offset));fail('');}
    catch(e){show(undefined);fail((e as Error).message);}
  },[offset]);
  useEffect(()=>{if(scope?.operator)void load();},[load,scope]);
  return <AppShell title="Platform administration" subtitle="Operator access is audited. Metrics exclude customer records.">
    <div className="space-y-4 text-sm">
      {scope && !scope.operator && <p role="alert">Authorized platform operators only.</p>}
      {error && <p role="alert">{error}</p>}
      {scope?.operator && <Button variant="outline" onClick={load}>Refresh platform</Button>}
      {scope?.operator && data && <>
        <Card className="space-y-2 p-5">
          <h2 className="font-bold">{data.organizations} organizations · API {data.health}</h2>
          <p>{data.unhealthy} of {data.sources} connections unhealthy · {data.delivery_failures} failed deliveries</p>
          <p>{data.pending_cleanup} private objects awaiting removal</p>
          <details><summary>Organization deletion requests (up to 100)</summary>
            {data.closures.map((c:any)=><p key={c.organization_id}>{c.organization_id} · {c.at}</p>)}
          </details>
          <p>Jobs · {Object.entries(data.jobs).map(([k,v])=>k+' '+v).join(' · ') || 'No jobs'}</p>
          <p>Server errors since process start · {Object.entries(data.api_errors).map(([k,v])=>k+' × '+v).join(', ') || 'None recorded'}</p>
          <details><summary>Recent failed jobs</summary>{data.failed_jobs.map((j:any)=><p key={j.id}>{j.kind} · {j.id} · {j.at}</p>)}</details>
          <details><summary>Deletion requests (up to 50)</summary>{data.deletion_requests.map((a:any)=><p key={a.user}>{a.user} · {a.at}</p>)}</details>
        </Card>
        <Card className="space-y-3 p-5">
          <h2 className="font-bold">Pending access requests</h2>
          {!data.pending.length && <p>None pending</p>}
          {data.pending.map((p:any)=><form className="space-y-2 break-all border-t py-3" key={p.id} onSubmit={async e=>{
            e.preventDefault();const form=e.currentTarget;const fields=new FormData(form);
            const approve=fields.get('decision')==='grant';
            if(!confirm(approve?'Start a new term now and reset term usage? No payment will be made.':'Decline this request?'))return;
            wait(true);form.reset();
            try{await apiFetch('/platform/requests/'+p.id,{method:'POST',body:JSON.stringify({approve,password:fields.get('password')})});await load();}
            catch(e){fail((e as Error).message);}finally{wait(false);}
          }}>
            <p>{p.organization} · {p.plan} · {p.period}</p>
            <label>Decision<Select name="decision" defaultValue="" required><option value="">Choose…</option>
              <option value="grant">Grant access</option><option value="decline">Decline</option></Select></label>
            <label>Confirm operator password<Input name="password" type="password" required autoComplete="current-password"/></label>
            <Button disabled={busy}>Record decision</Button>
          </form>)}
        </Card>
        <Card className="space-y-3 p-5">
          <h2 className="font-bold">Organization usage</h2>
          {data.accounts.map((r:any)=><div className="break-words border-t pt-3" key={r.id}>
            <b>{r.name} · {r.plan} · {r.status}</b><p>{r.id} · Ends {new Date(r.ends).toLocaleDateString()}</p>
            <p>{formatBytes(r.usage.stored_bytes)} measured storage · {r.usage.training_jobs} training requests · {r.usage.monitors} monitors</p>
          </div>)}
          {offset>0 && <Button onClick={()=>page(offset-25)}>Previous</Button>}
          {data.more && <Button onClick={()=>page(offset+25)}>Next</Button>}
        </Card>
        <Card className="space-y-2 p-5"><h2 className="font-bold">Effective plan limits and features</h2>
          <p>Configured through the server environment.</p>
          {Object.entries(data.plans).map(([k,p]:[string,any])=><p key={k}>
            {k} · {p.storage_mb} MiB · {p.training_jobs} training jobs · {p.monitors} monitors · Rules {p.rules?'on':'off'} · Teams {p.teams?'on':'off'}</p>)}
        </Card>
      </>}
    </div>
  </AppShell>;
}
