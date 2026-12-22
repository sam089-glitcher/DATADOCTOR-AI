'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { Activity, Database, RefreshCw } from 'lucide-react';
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { AppShell } from '@/components/layout/AppShell';
import { Badge, Button, Card, Input, Select } from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { apiFetch } from '@/lib/api';

const date = (v: string) => new Date(/Z$|[+-]\d\d:\d\d$/.test(v) ? v : v + 'Z');
const when = (v: string) => v ? date(v).toLocaleString() : '—';
const request = (url: string, body?: any, method = 'POST') =>
  apiFetch('/monitoring' + url, { method, body: body ? JSON.stringify(body) : undefined });
const checks = { not_null: 'Not null', unique: 'Unique', min: 'Minimum', max: 'Maximum',
  missing_pct: 'Maximum missing %', allowed: 'Allowed values', row_min: 'Minimum row count', row_max:'Maximum row count',
  mean_min:'Minimum mean',mean_max:'Maximum mean',fresh_hours:'Latest date within hours',
  less_equal:'Number ≤ other', date_before:'Date ≤ other', required_if:'Required when other matches',
  unique_pair:'Unique pair', member_of:'Value in other column (sample only)' };
const display = (v: any) => v === null ? 'Absent' : typeof v === 'object'
  ? v.type + (v.nullable ? ' nullable' : ' required') : String(v);

export default function Monitoring() {
  const { scope } = useWorkspace();
  const [data, setData] = useState<any>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [endpoint, setEndpoint] = useState("");
  const [source, setSource] = useState('');
  const [tables, setTables] = useState<any>({});
  const [table, setTable] = useState('');
  const [rules, setRules] = useState<any[]>([]);
  const manage = ['owner', 'administrator', 'data_engineer'].includes(scope?.role);
  const load = useCallback(async () => {
    try { setData(await apiFetch('/monitoring')); setError(''); }
    catch (e) { setError((e as Error).message); }
  }, []);
  useEffect(() => {
    if (!scope) return;
    load();
    const timer = setInterval(() => { if (!document.hidden) load(); }, 15000);
    return () => clearInterval(timer);
  }, [scope, load]);

  async function act(fn: () => Promise<unknown>) {
    setError(''); setBusy(true);
    try { await fn(); await load(); }
    catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  function select(id: string, catalog: any) {
    setSource(id); setTables(catalog); setTable(Object.keys(catalog)[0] || ''); setRules([]);
  }
  const columns = tables[table]?.columns || {};
  const current = data?.sources.find((s: any) => s.id === source);
  const field = 'block space-y-1 text-xs font-semibold text-muted';
  return <AppShell title="Monitoring & incidents" subtitle="Read-only scans · Times shown in your local time">
    <div className="space-y-5 text-sm">
      {error && <div role="alert" className="rounded-xl bg-red-50 p-4 text-red-800">{error} <button onClick={load} className="underline">Retry</button></div>}
      {!data && !error && <p role="status">Loading monitoring history…</p>}
      {data && <>
        <Card className="space-y-4 rounded-xl p-5">
          <div className="flex items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-lg font-bold"><Database size={18}/> Connections</h2>
            <Button variant="outline" size="sm" disabled={busy} onClick={load}><RefreshCw size={14}/> Refresh</Button>
          </div>
          {data.sources.map((s: any) => <div key={s.id} className="flex flex-wrap items-center gap-3 border-t pt-3">
            <strong>{s.name}</strong><Badge variant={s.healthy ? 'success' : 'danger'}>{s.healthy ? 'Connected' : 'Check failed'}</Badge>
            <span className="mr-auto text-xs text-muted">{when(s.checked_at)}</span>
            {manage && <>
              <Button disabled={busy} size="sm" onClick={() => act(async () => select(s.id, (await request('/sources/' + s.id + '/discover')).tables))}>Test & discover</Button>
              <Button disabled={busy} size="sm" variant="outline" onClick={() => {
                if (confirm('Disconnect this source and remove the stored credential?')) act(async () => {
                  await request('/sources/' + s.id, null, 'DELETE'); select('', {});
                });
              }}>Disconnect</Button>
            </>}
          </div>)}
          {!data.sources.length && <p className="text-muted">No sources connected in this workspace.</p>}
          {manage && (!data.endpoints.length ? <p className="text-muted">Ask the server operator to approve a read-only endpoint for this workspace. Your database can stay on a private network.</p> :
            <form className="grid items-end gap-3 md:grid-cols-2 xl:grid-cols-4" onSubmit={e => {
              e.preventDefault();
              const form = e.currentTarget;
              const body = Object.fromEntries(new FormData(form));
              form.reset(); setEndpoint("");
              act(async () => { const res = await request('/sources', body); select(res.id, res.tables); });
            }}>
              <label className={field}>Connection name<Input name="name" required maxLength={100} /></label>
              <label className={field}>Approved endpoint<Select name="endpoint" value={endpoint || data.endpoints[0]} onChange={e=>setEndpoint(e.target.value)}>{data.endpoints.map((s: string) => <option key={s} value={s}>{s} · {data.engines[s]}</option>)}</Select></label>
              {data.engines[endpoint || data.endpoints[0]] === 'File' ?
                <p className="text-xs">Scans the approved CSV or Excel file. Only metadata is retained.</p> :
                <label className={field}>Reader password<Input required name="password" type="password" autoComplete="new-password" /></label>}
              <Button disabled={busy} variant="lime">Test & connect</Button>
            </form>)}
        </Card>
        {manage && current && <Card className="space-y-4 rounded-xl p-5">
          <h2 className="text-lg font-bold">Monitor {current.name}</h2>
          {!table ? <p>No readable tables found in the approved schema.</p> : <>
            <label className={field}>Table<Select value={table} onChange={e => { setTable(e.target.value); setRules([]); }}>
              {Object.keys(tables).map(t => <option key={t}>{t}</option>)}</Select></label>
            <p className="break-words text-xs text-muted">{tables[table].estimate ?? 'Unknown'} estimated rows · {Object.keys(columns).map(k => k + ' (' + columns[k].type + ')').join(', ')}</p>
            <RuleBuilder columns={columns} rules={rules} setRules={setRules}/>
            <form className="grid items-end gap-3 md:grid-cols-2 xl:grid-cols-5" onSubmit={e => {
              e.preventDefault(); const f = new FormData(e.currentTarget);
              act(async () => {
                await request('/monitors', {source_id: source, relation:table, mode:f.get('mode'), interval:Number(f.get('interval')),
                  threshold:Number(f.get('threshold'))/100, row_limit:Number(f.get('rows')), rules});
                select('', {});
              });
            }}>
              <label className={field}>Frequency<Select name="interval" defaultValue="1440">
                <option value="0">Manual</option><option value="15">15 minutes</option><option value="60">Hourly</option>
                <option value="1440">Daily</option><option value="10080">Weekly</option></Select></label>
              <label className={field}>Reference<Select name="mode"><option value="fixed">First scan</option><option value="rolling">Previous scan</option></Select></label>
              <label className={field}>Rows per sample<Input name="rows" type="number" required min={1} max={2000} defaultValue={500}/></label>
              <label className={field}>Change threshold (%)<Input name="threshold" type="number" required min={1} max={100} defaultValue={20}/></label>
              <Button variant="lime" disabled={busy}>Start monitoring</Button>
            </form>
            <p className="text-xs leading-relaxed text-muted">Row counts cover the configured scan window or full table. Other checks use the first available rows and supported fields capped at 256 characters. The threshold applies to relative counts, changes in fractions and distribution distances. A 20% threshold means 0.2. Distribution checks require at least 30 observations per scan.</p>
          </>}
        </Card>}
        {!data.monitors.length && <Card className="rounded-xl p-6"><Activity className="mb-3"/><h2 className="font-bold">No scans scheduled</h2><p className="mt-1 text-muted">Connect a source and choose a table to record a baseline.</p></Card>}
        {data.monitors.map((m: any) => <Monitor key={m.id} m={m} busy={busy} manage={manage} role={scope.role}
          source={data.sources.find((s: any) => s.id === m.source_id)?.name} act={act}/>)}
      </>}
    </div>
  </AppShell>;
}

function Monitor({m, source, busy, manage, act, role}: any) {
  const [comparison, setComparison] = useState<any>();
  const successful = m.scans.filter((s:any) => s.status === 'success');
  const last = m.scans.find((s: any) => s.status === 'success');
  const points = [...m.scans].reverse().map(s => ({time:when(s.at), score:s.quality}));
  const base = '/monitors/' + m.id;
  const status = m.paused ? 'Paused' : m.running ? 'Scanning' : m.due && date(m.due).getTime() <= Date.now() ? 'Queued' : m.interval ? 'Scheduled' : 'Manual';
  return <Card className="space-y-4 rounded-xl p-5">
    <div className="flex flex-wrap items-center gap-3">
      <h2 className="break-all text-lg font-bold">{source} / {m.relation}</h2>
      <Badge>{status}</Badge><span className="mr-auto text-xs text-muted">{m.mode} baseline · {m.interval ? 'Every ' + m.interval + ' min' : 'On demand'}</span>
      {manage && <>
        <Button size="sm" disabled={busy || m.paused || m.running} onClick={() => act(() => request(base + '/scan'))}>Scan now</Button>
        <Button size="sm" variant="outline" disabled={busy} onClick={() => act(() => request(base + (m.paused ? '/resume' : '/pause')))}>{m.paused ? 'Resume' : 'Pause'}</Button>
        {m.paused && <Button size="sm" variant="danger" disabled={busy} onClick={() => {
          if (confirm('Delete this monitor, all its snapshots and incident history?')) act(() => request(base, null, 'DELETE'));
        }}>Delete monitor</Button>}
      </>}
    </div>
    <p className="text-xs text-muted">Last success {when(last?.at)} · Next scan {when(m.due)} · {m.rules.length} rules</p>
    {last?.window && <p>Window · {last.window.kind} on {last.window.column} · {last.window.hours ? last.window.hours + ' hours' : 'Through key ' + (last.window.through ?? 'none')} · Counts refer to the eligible window.</p>}
    {manage && <EditRules m={m} act={act} busy={busy}/>}
    {m.incidents.map((i: any) => <details key={i.id} open={!i.resolved} className={i.resolved ? 'rounded-lg bg-subtle p-4' : 'rounded-lg border border-amber-300 bg-amber-50 p-4'}>
      <summary className="cursor-pointer font-bold">{i.resolved ? 'Recovered ' + when(i.resolved) : i.acknowledged ? 'Acknowledged' : 'Open incident'} · Data Autopsy</summary>
      <p className="mt-3 text-xs">First seen {when(i.first)} · Last seen {when(i.last)} · {i.occurrences} affected scans</p>
      {i.findings.map((f: any, j: number) => <div key={j} className="mt-3 space-y-1 border-t pt-3">
        <strong>{f.severity} · {f.column} {f.metric}</strong>
        <p>Observed {display(f.before)} → {display(f.after)}</p>
        <p>Possible cause · {f.possible}</p><p>Investigate · {f.next_step}</p>
      </div>)}
      <Button size="sm" className="mr-2 mt-4" variant="outline" disabled={busy} onClick={() => act(async () => {
        const report = await apiFetch('/monitoring/incidents/' + i.id + '/report');
        const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }));
        const link = document.createElement('a');
        link.href = url;
        link.download = 'data-autopsy-' + i.id + '.json';
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      })}>Download investigation</Button>
      {!i.resolved && !i.acknowledged && role !== 'viewer' && <Button className="mt-4" size="sm" disabled={busy} onClick={() => act(() => request('/incidents/' + i.id + '/acknowledge'))}>Acknowledge</Button>}
    </details>)}
    {last && <p><strong>{last.rows.toLocaleString()} rows</strong> · {last.observed} checked · {last.duplicates} repeats · Scan quality {last.quality ?? 'N/A'}</p>}
    {points.length > 1 && <div className="h-40"><ResponsiveContainer width="100%" height="100%"><LineChart data={points}>
      <XAxis dataKey="time" hide/><YAxis width={35} domain={[0,100]} fontSize={11}/><Tooltip/>
      <Line type="linear" dataKey="score" stroke="#497100" strokeWidth={2} isAnimationActive={false}/>
    </LineChart></ResponsiveContainer></div>}
    <p className="text-xs leading-relaxed text-muted">Scan quality is 100 × fraction of filled cells × fraction of distinct rows in the sample. Empty scans have no score. A clean scan resolves an open incident.</p>
    {successful.length >= 2 && <details className="space-y-3">
      <summary className="cursor-pointer font-semibold">Compare snapshots</summary>
      <form className="grid items-end gap-3 md:grid-cols-3" onChange={() => setComparison(undefined)}
        onSubmit={e => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          const query = new URLSearchParams({before:String(form.get('before')), after:String(form.get('after'))});
          setComparison(undefined);
          act(async () => setComparison(await apiFetch('/monitoring' + base + '/compare?' + query)));
        }}>
        {['before', 'after'].map(name => <label key={name} className="text-xs font-semibold capitalize">{name}
          <Select name={name} defaultValue={successful[name === 'before' ? 1 : 0].id}>
            {successful.map((s:any) => <option value={s.id} key={s.id}>{when(s.at)}</option>)}
          </Select></label>)}
        <Button disabled={busy} variant="outline">Compare scans</Button>
      </form>
      {comparison && <div role="status" className="space-y-2 rounded-xl bg-subtle p-4 text-sm">
        <p>{when(comparison.before.at)} → {when(comparison.after.at)}</p>
        <p>Quality {comparison.before.quality ?? '—'} → {comparison.after.quality ?? '—'} · Rows {comparison.before.rows} → {comparison.after.rows}</p>
        <p>{comparison.rules_changed ? 'Rules changed' : 'Same rules'} · {comparison.changes.length} findings at the configured threshold</p>
        {comparison.changes.map((f:any, j:number) => <p key={j}>{f.column} {f.metric} · {display(f.before)} → {display(f.after)}</p>)}
      </div>}
    </details>}
    <details><summary className="cursor-pointer font-semibold">Scan history ({m.scans.length})</summary>
      {m.scans.map((s: any) => <div key={s.id} className="mt-3 border-t pt-3 text-xs">
        {when(s.at)} · {s.status} · {s.observed ?? '—'} rows checked · Quality {s.quality ?? '—'}
        {s.changes.map((f: any, i: number) => <p className="mt-1" key={i}>{f.column} {f.metric} · {display(f.before)} → {display(f.after)}</p>)}
      </div>)}
    </details>
  </Card>;
}

function RuleBuilder({columns,rules,setRules}:{columns:Record<string,unknown>,rules:any[],setRules:(v:any[])=>void}) {
  const [kind,setKind]=useState("not_null");
  const [error,fail]=useState("");
  const field="block text-xs font-semibold";
  const download=()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(rules,null,2)],{type:"application/json"}));
    a.download="rules.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  return (
            <details className="border-y py-3">
              <summary className="cursor-pointer font-semibold">Validation rules ({rules.length})</summary>
              <p className="my-3 text-xs">Checks use bounded observations. Duplicate keys and references cover only the sample. Unparseable dates are unavailable. Date values without an offset use UTC.</p>
              <div className="flex flex-wrap gap-3 text-xs">
                <button className="underline" onClick={()=>setRules(rules.map(r=>({...r,active:true})))}>Activate all</button>
                <button className="underline" onClick={()=>setRules(rules.map(r=>({...r,active:false})))}>Disable all</button>
                <button className="underline" onClick={download}>Export rules</button>
                <button className="underline" disabled={rules.length>23 || !Object.keys(columns).length} onClick={()=>setRules([...rules,
                  ...['not_null','unique'].map(kind=>({name:'Key '+kind,kind,column:Object.keys(columns)[0],allowed:[],severity:'critical'}))])}>Add key template</button>
                <label className="min-w-0">Import JSON<input className="block max-w-full" type="file" accept=".json" onChange={async e=>{
                  const file=e.target.files?.[0]; if(!file)return;
                  try{
                    if(file.size>100000)throw Error();
                    const list=JSON.parse(await file.text());
                    if(!Array.isArray(list)||list.length>25||list.some(r=>!r||typeof r.name!=='string'||!Object.prototype.hasOwnProperty.call(checks,r.kind)
                       || ['column','kind','severity','other'].some(k=>r[k]!=null&&typeof r[k]!=='string')||
                       (r.limit!=null&&typeof r.limit!=='number')||(r.allowed!=null&&(!Array.isArray(r.allowed)||r.allowed.some((v:any)=>typeof v!=='string')))))throw Error();
                    setRules(list);fail('');
                  }catch{fail('Choose a valid rules JSON list under 100 KB with up to 25 checks.');}
                }}/></label>
              </div>
              {error && <p role="alert">{error}</p>}
              {rules.map((r, i) => <p className="mt-3" key={i}>{r.name} · {r.column} · {r.kind} {r.limit ?? (r.allowed || []).join(', ')} · {r.severity}
                {r.other} {r.active===false?' · inactive':''}
                <button className="ml-3 underline" disabled={rules.length>=25} onClick={()=>setRules([...rules,{...r,name:(r.name.slice(0,74)+' copy')}])}>Duplicate</button>
                <button className="ml-3 underline" onClick={()=>setRules(rules.map((v,j)=>i===j?{...v,active:v.active===false}:v))}>{r.active===false?'Activate':'Disable'}</button>
                <button className="ml-3 underline" onClick={() => setRules(rules.filter((_, j) => i !== j))}>Remove</button></p>)}
              <form className="mt-3 grid items-end gap-3 md:grid-cols-3" onSubmit={e => {
                e.preventDefault(); const f = new FormData(e.currentTarget);
                setRules([...rules, {name:f.get('name'), kind, other:f.get('other') || '', column:f.get('column') || '', severity:f.get('severity'),
                  limit:f.has('limit') ? Number(f.get('limit')) : null, allowed:String(f.get('allowed') || '').split(',').map(s => s.trim()).filter(Boolean)}]);
              }}>
                <label className={field}>Rule name<Input name="name" required maxLength={80}/></label>
                <label className={field}>Check<Select value={kind} onChange={e => setKind(e.target.value)}>{Object.entries(checks).map(([k,v]) => <option key={k} value={k}>{v}</option>)}</Select></label>
                {!['row_min','row_max'].includes(kind) && <label className={field}>Column<Select name="column">{Object.keys(columns).map(k => <option key={k}>{k}</option>)}</Select></label>}
                {['required_if','less_equal','date_before','unique_pair','member_of'].includes(kind) && <label className={field}>Other column<Select name="other">{Object.keys(columns).map(k=><option key={k}>{k}</option>)}</Select></label>}
                {['min','max','missing_pct','row_min','row_max','mean_min','mean_max','fresh_hours'].includes(kind) && <label className={field}>Limit<Input name="limit" type="number" step="any" required /></label>}
                {['allowed','required_if'].includes(kind) && <label className={field}>Allowed values, comma separated<Input name="allowed" required /></label>}
                <label className={field}>Severity<Select name="severity"><option>warning</option><option>critical</option></Select></label>
                <Button variant="outline" disabled={rules.length >= 25}>Add rule</Button>
              </form>
            </details>
  );
}

function EditRules({m,act,busy}:any){
  const [versions,load]=useState<any[]>([]);
  const [rules,set]=useState<any[]>([]);
  const [columns,fields]=useState({});
  const [tested,report]=useState<any>();
  function change(next:any[]){set(next);report(undefined);}
  const path='/monitors/'+m.id+'/rules';
  if(!versions.length) return <Button size="sm" variant="outline" disabled={busy} onClick={()=>act(async()=>{
    const versions=await request(path,null,'GET');
    const data=await request('/sources/'+m.source_id+'/discover');
    fields(data.tables[m.relation]?.columns || {});change(versions[0].rules);load(versions);
  })}>Review validation rules</Button>;
  const body={revision:versions[0].revision,rules};
  return <div className="space-y-3 rounded-2xl bg-canvas p-4">
    <label>Start from revision<Select onChange={e=>change(versions[Number(e.target.value)].rules)}>
      {versions.map((v,i)=><option key={v.revision} value={i}>Revision {v.revision}</option>)}</Select></label>
    <RuleBuilder columns={columns} rules={rules} setRules={change}/>
    <div className="flex flex-wrap gap-3">
      <Button variant="outline" disabled={busy} onClick={()=>act(async()=>report(await request('/validate/'+m.id,body)))}>Test rules</Button>
      <Button disabled={busy} onClick={()=>act(async()=>{await request(path,body,'PUT');load([]);})}>Save new revision</Button>
      <Button variant="outline" onClick={()=>load([])}>Close editor</Button>
    </div>
    {tested && <p role="status">{tested.observed} observed · {tested.results.map((r:any)=>r.name+' failures '+(r.failures ?? 'unknown')).join(' · ') || 'No active rules'}</p>}
  </div>;
}
