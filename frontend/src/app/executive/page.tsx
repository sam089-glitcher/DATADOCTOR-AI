'use client';

import {useState,useEffect} from 'react';
import { AppShell } from '@/components/layout/AppShell';
import { Button, Card, Input, Select } from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { apiFetch } from '@/lib/api';

export default function Executive(){
  const {scope,activeDataset:ds}=useWorkspace();
  const [days,range]=useState('30');
  const [report,show]=useState<any>();
  const [error,fail]=useState('');
  const [metric,measure]=useState<any>();
  const [busy,wait]=useState(false);
  useEffect(()=>{
    let active=true;
    show(undefined);fail('');
    if(scope)apiFetch('/executive?days='+days).then(r=>{if(active)show(r);}).catch(e=>{if(active) fail(e.message);});
    return ()=>{active=false;};
  },[scope,days]);
  const current=metric && metric.version===ds?.active_version_id?metric:undefined;
  return <AppShell title="Executive report" subtitle="Owned workspaces in this organization · Daily observations in UTC">
    <div className="space-y-4 text-sm">
      <div className="flex flex-wrap items-end gap-3">
        <label>Review period<Select value={days} onChange={e=>range(e.target.value)}>
          {['7','30','90','180'].map(d=><option key={d} value={d}>{d} days</option>)}</Select></label>
        <Button disabled={!report} variant="outline" onClick={()=>{
          const a=document.createElement('a');
          a.href=URL.createObjectURL(new Blob([JSON.stringify({...report,metric:current},null,2)],{type:'application/json'}));
          a.download='quality-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
        }}>Export report</Button>
      </div>
      {error && <p role="alert">{error}</p>}
      {!report && !error && <p role="status">Calculating report…</p>}
      {report && <>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            ['Mean profile health',report.mean_health ?? '—',report.profiled+' of '+report.datasets+' datasets scored'],
            ['Open incidents',report.open,report.critical+' critical'],
            ['Mean resolution',report.mean_resolution_hours==null?'—':report.mean_resolution_hours+' h',report.resolved+' closed during period'],
            ['Scheduled sources',report.scheduled_sources,report.sources+' connected']
          ].map(([name,value,detail])=><Card key={name} className="space-y-2 p-5"><h2>{name}</h2>
            <p className="text-2xl font-bold">{value}</p><p className="text-xs text-muted">{detail}</p></Card>)}
        </div>
        <Card className="space-y-3 p-5">
          <h2 className="font-bold">Monitoring reliability · {report.period_days} days</h2>
          <p>{report.scans} scans · {report.failed} failed · {report.passed} of {report.checks} evaluated checks passed
          {report.pass_rate!=null && ' ('+report.pass_rate+'%)'} · {report.unavailable} unavailable</p>
          {report.truncated && <p>Scan metrics cover only the latest 1,000 runs.</p>}
          <h3 className="font-semibold">Mean daily scan quality</h3>
          {!report.daily.length && <p>No measured scores in this period.</p>}
          <div className="max-h-72 space-y-2 overflow-auto">{report.daily.map((d:any)=><div className="flex items-center gap-3" key={d.day}>
            <span>{d.day}</span><meter className="min-w-0 flex-1" value={d.score} max={100} aria-label={d.day}/><span>{d.score} · n={d.observations}</span>
          </div>)}</div>
          <h3 className="font-semibold">Recurring findings</h3>
          {report.recurring.map((p:any)=><p key={p.metric}>{p.metric} · {p.scans} scans</p>)}
          {!report.recurring.length && <p>No repeated findings in the observed scans.</p>}
        </Card>
        <Card className="space-y-4 p-5">
          <h2 className="font-bold">Business metric · {ds?.name || 'Select a dataset'}</h2>
          {ds && <form key={ds.active_version_id} className="grid gap-3 sm:grid-cols-2" onChange={()=>measure(undefined)}
            onSubmit={async e=>{
              e.preventDefault();const body=Object.fromEntries(new FormData(e.currentTarget));
              fail('');wait(true);
              try {measure(await apiFetch('/executive/metric',{method:'POST',body:JSON.stringify({...body,dataset:ds.id,version:ds.active_version_id})}));}
              catch(e){fail((e as Error).message);}finally{wait(false);}
            }}>
            <label>Field<Select name="column">{ds.schema_json.map((c:any)=><option key={c.name}>{c.name}</option>)}</Select></label>
            <label>Calculation<Select name="operation">{['mean','sum','median','count','missing_pct'].map(k=><option value={k} key={k}>{k.replace('missing_pct','missing %')}</option>)}</Select></label>
            <label>Goal<Select name="comparison"><option value="at_least">At least</option><option value="at_most">At most</option></Select></label>
            <label>Threshold<Input type="number" name="threshold" step="any" required/></label>
            <Button disabled={busy} variant="lime">Measure metric</Button>
          </form>}
          <p>Count uses nonmissing records. Missing percentage uses every row. Other calculations exclude missing values.</p>
          {current && <p role="status">{current.column} · {current.operation} = {current.value} · {current.passed?'Goal met':'Outside goal'} · {current.observed} observed</p>}
        </Card>
      </>}
    </div>
  </AppShell>;
}
