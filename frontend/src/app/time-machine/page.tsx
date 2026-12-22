'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { AppShell } from '@/components/layout/AppShell';
import { Button, Card, Input, Select } from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { apiFetch } from '@/lib/api';

const stamp = (at:string) => new Date(/Z$|[+-]\d\d:\d\d$/.test(at) ? at : at+'Z').toISOString().slice(0,19).replace('T',' ');
const value = (n:number|null) => n == null ? '—' : Number(n.toFixed(3)).toLocaleString();
function stats(s:any) {
  if (!s) return 'Absent';
  return <><b>{s.schema.type}</b> · {s.schema.nullable?'nullable':'required'}<br/>
    {s.missing_fraction == null?'Missing rate unavailable':value(s.missing_fraction*100)+'% missing'} · {value(s.distinct)} distinct<br/>
    {s.quartiles ? 'Quartiles ' + s.quartiles.map(value).join(' / ') : 'Quartiles unavailable'}</>;
}

function Report({result:r}:{result:any}) {
  const fields = Array.from(new Set([...Object.keys(r.before.fields),...Object.keys(r.after.fields)]));
  const exportReport = () => {
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));
    a.download='monitor-comparison.json'; a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  return <Card className="min-w-0 space-y-4 p-5">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-lg font-bold">Snapshot comparison</h2>
      <Button variant="outline" onClick={exportReport}>Export JSON</Button></div>
    <p>{r.scope} {r.rules_changed?'Validation rules changed. Interpret the results separately.':'Same rules.'}</p>
    <div className="grid gap-3 sm:grid-cols-2">{[r.before,r.after].map((s:any)=><div key={s.id} className="rounded-2xl bg-canvas p-4">
      <b>{stamp(s.at)} UTC</b><p>{value(s.rows)} rows · {value(s.observed)} observed</p>
      <p>Quality {value(s.quality)} / 100 · {value(s.duplicates)} observed duplicates</p>
      <h3 className="mt-3 font-semibold">Validation failures</h3>
      {!s.validation.length && <p>No active checks</p>}
      {s.validation.map((check:any,i:number)=><p key={i}>{check.name} ({check.column || 'table'}) · {check.failures ?? 'Unavailable'}</p>)}
    </div>)}</div>
    <div className="overflow-x-auto"><table className="w-full min-w-[550px] text-left text-xs">
      <caption className="mb-3 text-left">Numeric quartiles require 30 finite observations per column.</caption>
      <thead><tr><th>Column</th><th>Earlier</th><th>Later</th></tr></thead>
      <tbody>{fields.map(f=><tr className="border-t" key={f}><th className="max-w-48 break-words py-3 pr-2">{f}</th>
        <td>{stats(r.before.fields[f])}</td><td>{stats(r.after.fields[f])}</td></tr>)}</tbody>
    </table></div>
    <h3 className="font-semibold">Rule failures and changes above threshold</h3>
    {!r.changes.length && <p>No findings at this threshold.</p>}
    {r.changes.map((f:any,i:number)=><p key={i}>{f.column} · {f.metric} · {f.severity} · {JSON.stringify(f.before)} → {JSON.stringify(f.after)}</p>)}
  </Card>;
}

function Timeline({id}:{id:string}) {
  const [forecast,project]=useState<any>();
  const [offset,setOffset]=useState(0);
  const [start,setStart]=useState('');
  const [end,setEnd]=useState('');
  const [rows,setRows]=useState<any>();
  const [left,chooseLeft]=useState<any>();
  const [right,chooseRight]=useState<any>();
  const [error,fail]=useState('');
  const [report,show]=useState<any>();
  const [busy,setBusy]=useState(false);
  const path='/monitoring/monitors/'+id;
  useEffect(()=>{
    let active=true;
    const q=new URLSearchParams({offset:String(offset)});
    if(start) q.set('start',start);
    if(end) q.set('end',end);
    setRows(undefined); fail('');
    apiFetch(path+'/timeline?'+q).then(r=>{if(active) setRows(r);}).catch(e=>{if(active) fail(e.message);});
    return ()=>{active=false;};
  },[path,start,end,offset]);
  function reset() {setOffset(0); chooseLeft(undefined); chooseRight(undefined); show(undefined);}
  async function compare(){
    setBusy(true); fail('');
    try {show(await apiFetch(path+'/compare?'+new URLSearchParams({before:left.id,after:right.id})));}
    catch(e){fail((e as Error).message);}
    finally {setBusy(false);}
  }
  return <>
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-center gap-3">
        <label>From (UTC)<Input type="date" disabled={busy} value={start} onChange={e=>{reset();setStart(e.target.value);}}/></label>
        <label>Through (UTC)<Input type="date" disabled={busy} value={end} onChange={e=>{reset();setEnd(e.target.value);}}/></label>
      </div>
      {error && <p role="alert" className="text-red-800">{error}</p>}
      {!rows && !error && <p role="status">Loading snapshot history…</p>}
      {rows && <>
        <p>History window · {rows.days} days. First observed finding in range · {rows.first_anomaly?stamp(rows.first_anomaly.at)+' UTC':'None'}</p>
        <div className="flex flex-wrap items-center gap-3 rounded-2xl bg-canvas p-4">
          <span>{left?stamp(left.at):'Choose earlier'} → {right?stamp(right.at):'Choose later'}</span>
          <Button variant="lime" disabled={busy || !left || !right || new Date(left.at)>=new Date(right.at)} onClick={compare}>Compare selected</Button>
          {left && right && new Date(left.at)>=new Date(right.at) && <p role="alert">Choose two different scans in chronological order.</p>}
        </div>
        {!rows.items.length && <p>No scans in this range.</p>}
        <ol>{rows.items.map((s:any)=><li key={s.id} className="flex flex-wrap items-center gap-3 border-l-2 border-[#D8DBD2] py-3 pl-4">
          <div className="min-w-0 flex-1 basis-56"><b>{stamp(s.at)} UTC</b>
            {s.findings>0 && <span className={s.critical?'text-red-800':'text-amber-800'}> · {s.critical?'Critical incident':'Incident'} · {s.findings} findings</span>}
            {s.status==='success'?<><p>{value(s.rows)} rows · {s.failed_rules} failed checks · Quality {value(s.quality)}</p>
              {s.quality!=null && <meter aria-label="Observed quality" className="w-full" value={s.quality} max={100}/>}</>:<p>Scan failed</p>}
          </div>
          {s.status==='success' && <div className="flex gap-4">{['Earlier','Later'].map((label,i)=>
            <label className="flex items-center gap-2" key={label}><input type="radio" name={label} disabled={busy}
              checked={(i?right:left)?.id===s.id} onChange={()=>{show(undefined);(i?chooseRight:chooseLeft)(s);}}/>{label}</label>)}</div>}
        </li>)}</ol>
        <div className="flex gap-2">{offset>0 && <Button onClick={()=>setOffset(offset-50)}>Newer</Button>}
          {rows.more && <Button onClick={()=>setOffset(offset+50)}>Older</Button>}</div>
      </>}
    </Card>
    {report && <Report result={report}/>}
    <Card className="space-y-3 p-5">
      <h2 className="text-lg font-bold">Next scan outlook</h2>
      <p>Uses the latest 24–60 comparable observations, independent of the date filter.</p>
      <Button variant="outline" onClick={async()=>{try{project(await apiFetch(path+'/forecast'));}catch(e){fail((e as Error).message);}}}>Check forecast</Button>
      {forecast?.reason && <p role="status">{forecast.reason}</p>}
      {forecast?.metrics && <>
        <p>{forecast.scans} scans · Median interval {value(forecast.seconds/60)} minutes. The range uses historical absolute errors on ten held-out scans. Future coverage is uncertain.</p>
        {Object.entries(forecast.metrics).map(([k,m]:[string,any])=><div className="border-t pt-2" key={k}>
          <b>{k.replace('_pct',' %')} · {value(m.next)} ({value(m.lower)} – {value(m.upper)})</b>
          <p>{m.method} · MAE {value(m.mae)} · RMSE {value(m.rmse)} · Last-value baseline MAE {value(m.baseline_mae)}</p>
        </div>)}
      </>}
    </Card>
  </>;
}

export default function TimeMachine() {
  const {scope}=useWorkspace();
  const [data,setData]=useState<any>();
  const [monitor,select]=useState('');
  const [error,fail]=useState('');
  useEffect(()=>{
    let active=true;
    if(scope) apiFetch('/monitoring').then(d=>{if(active){setData(d); select(d.monitors[0]?.id || '');}})
      .catch(e=>{if(active)fail(e.message);});
    return ()=>{active=false;};
  },[scope]);
  return <AppShell title="Data Time Machine" subtitle="Monitoring snapshots store metadata only. Historical rows cannot be restored.">
    <div className="min-w-0 space-y-5 text-sm">
      <p>For saved dataset versions, use <Link href="/optimization" className="underline">Optimization Studio</Link>.</p>
      {error && <p role="alert">{error}</p>}
      {!data && !error && <p role="status">Loading monitors…</p>}
      {data && (!monitor?<Link className="underline" href="/monitoring">Set up your first monitor</Link>:<>
        <label className="block max-w-md">Monitor<Select value={monitor} onChange={e=>select(e.target.value)}>
          {data.monitors.map((m:any)=><option key={m.id} value={m.id}>{data.sources.find((s:any)=>s.id===m.source_id)?.name} / {m.relation}</option>)}
        </Select></label><Timeline key={monitor} id={monitor}/></>)}
    </div>
  </AppShell>;
}
