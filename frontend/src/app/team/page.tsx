'use client';

import React, { useState } from 'react';
import { AppShell } from '@/components/layout/AppShell';
import { Badge, Button, Card, Input, Select } from '@/components/ui/primitives';
import { api, apiFetch, switchWorkspace } from '@/lib/api';
import { useWorkspace } from '@/context/workspace-context';

export default function Team() {
  const { scope, user, refreshUser } = useWorkspace();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [code, setCode] = useState('');
  const active = scope?.items.find((w: any) => w.id === scope.active);
  const owner = scope?.role === 'owner';

  async function run(action: () => Promise<void>) {
    setError('');
    setBusy(true);
    try { await action(); }
    catch (e) { setError(e instanceof Error ? e.message : 'Request failed. Please retry.'); }
    finally { setBusy(false); }
  }

  function form(label: string, action: (value: string, role: string) => Promise<void>, invite = false) {
    return <form className="space-y-3" onSubmit={e => {
      e.preventDefault();
      const data = new FormData(e.currentTarget);
      run(() => action(String(data.get('value')).trim(), String(data.get('role'))));
    }}>
      <label className="block text-sm font-semibold">{label}
        <Input name="value" required type={invite ? 'email' : 'text'} className="mt-1" maxLength={invite ? 255 : 100} />
      </label>
      {invite && <Select name="role" aria-label="Invitation role">
        <option value="viewer">Viewer</option><option value="analyst">Analyst</option>
        <option value="data_engineer">Data engineer</option>{owner && <option value="administrator">Administrator</option>}
      </Select>}
      <Button disabled={busy} size="sm">{invite ? 'Generate invitation' : label === 'Invitation code' ? 'Join workspace' : 'Create ' + label.toLowerCase()}</Button>
    </form>;
  }

  return <AppShell title="Workspaces & team" subtitle="Manage access for the selected workspace">
    {scope && <div className="space-y-5">
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="space-y-4 p-5">
          <h2 className="text-lg font-bold">{active.organization} / {active.name}</h2>
          {scope.members.map((m: any) => <div className="flex flex-wrap items-center gap-3 border-t pt-3 text-sm" key={m.id}>
            <span className="mr-auto font-semibold">{m.full_name}</span><Badge>{m.role.replace('_', ' ')}</Badge>
            {owner && m.role !== 'owner' && <label className="text-xs">Change role for {m.full_name}
              <Select value={m.role} disabled={busy} onChange={e=>{
                const role=e.target.value;
                if(confirm('Change this member’s access now and revoke their outstanding invitations?')){
                  run(async()=>{
                    await apiFetch('/workspaces/members/'+m.id,{method:'PATCH',body:JSON.stringify({role})});
                    await refreshUser();
                  });
                }
              }}>
                <option value="viewer">Viewer</option><option value="analyst">Analyst</option>
                <option value="data_engineer">Data engineer</option><option value="administrator">Administrator</option>
              </Select>
            </label>}
            {owner && m.role !== 'owner' && <Button variant="danger" size="sm" disabled={busy} onClick={() => {
              if (confirm('Remove this member’s workspace access?')) run(async () => { await api.removeMember(m.id); await refreshUser(); });
            }}>Remove</Button>}
          </div>)}
          {(owner || scope.role === 'administrator') && <>
            {form('Teammate email', async (email, role) => { setCode(''); setCode((await api.invite(email, role)).code); }, true)}
            {code && <div role="status" className="rounded-xl bg-subtle p-3 text-sm">Share privately with the recipient. This code expires in 48 hours.
              <code className="mt-2 block select-all break-all">{code}</code></div>}
          </>}
        </Card>
        <Card className="space-y-5 p-5">
          {form('Organization', async name => switchWorkspace((await api.createOrganization(name)).id))}
          {owner && form('Workspace', async name => switchWorkspace((await api.createWorkspace(name)).id))}
          {form('Invitation code', async value => switchWorkspace((await api.join(value)).id))}
        </Card>
      </div>
      {owner && active.organization_id !== user?.id && <details className="rounded-xl border p-4 text-sm">
        <summary className="cursor-pointer font-bold">Organization deletion {scope.closure_requested && '· Review requested'}</summary>
        <p className="my-3">Requests go to an operator for review. Export files and reports before permanent removal. This request leaves all workspaces, subscriptions and backups unchanged.</p>
        <Button size="sm" variant="outline" disabled={busy} onClick={()=>{
          if(confirm((scope.closure_requested?'Withdraw deletion request for ':'Request deletion review for ')+active.organization+'?')){
            run(async()=>{
              await apiFetch('/organizations/closure',{method:'POST',body:JSON.stringify({organization_id:active.organization_id,request:!scope.closure_requested})});
              await refreshUser();
            });
          }
        }}>{scope.closure_requested?'Withdraw deletion request':'Request deletion review'}</Button>
      </details>}
      <Card className="p-5">
        <h2 className="mb-3 font-bold">Recent activity</h2>
        {scope.events.length === 0 && <p className="text-sm text-muted">No activity recorded yet.</p>}
        {scope.events.map((e: any, i: number) => <div key={i} className="flex flex-wrap justify-between gap-2 border-t py-3 text-sm">
          <span>{e.action} · {scope.members.find((m: any) => m.id === e.actor_id)?.full_name || 'Former member'}</span>
          <time className="text-muted">{new Date(e.at).toLocaleString()}</time>
        </div>)}
      </Card>
    </div>}
  </AppShell>;
}
