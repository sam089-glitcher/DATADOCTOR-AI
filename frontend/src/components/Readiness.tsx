'use client';
import { useState } from 'react';
import { apiFetch } from '@/lib/api';
import { Button, Card, Select } from '@/components/ui/primitives';

const purposes = {bi:'Business intelligence',classification:'Classification',regression:'Regression',
  clustering:'Clustering',forecasting:'Time-series forecasting',reporting:'General reporting'};
export function Readiness({dataset,columns}:{dataset:any;columns:string[]}) {
  const [purpose,choose]=useState('bi');
  const [result,show]=useState<any>();
  const [error,fail]=useState('');
  const [busy,wait]=useState(false);
  return <Card className="space-y-4 p-5 text-sm">
    <h2 className="text-lg font-bold">Dataset readiness</h2>
    <form className="flex flex-wrap items-end gap-4" onChange={()=>show(undefined)} onSubmit={async e=>{
      e.preventDefault(); const q=new URLSearchParams();
      new FormData(e.currentTarget).forEach((v,k)=>{if(v)q.set(k,String(v));});
      q.set('version_id',dataset.active_version_id);
      wait(true); fail('');
      try {show(await apiFetch('/datasets/'+dataset.id+'/readiness?'+q));}
      catch(e){fail((e as Error).message);} finally {wait(false);}
    }}>
      <label className="max-w-full">Purpose<Select name="purpose" disabled={busy} value={purpose} onChange={e=>choose(e.target.value)}>
        {Object.entries(purposes).map(([k,v])=><option key={k} value={k}>{v}</option>)}</Select></label>
      {['classification','regression','forecasting'].includes(purpose) && ['target',...(purpose==='forecasting'?['timestamp']:[])].map(k=>
        <label key={k} className="max-w-full">{k==='target'?'Prediction target':'Time column'}
          <Select name={k} defaultValue={k==='target'?dataset.default_target_column || '':''} disabled={busy}>
          <option value="">Unspecified</option>{columns.map(c=><option key={c}>{c}</option>)}</Select></label>)}
      <Button variant="lime" disabled={busy}>{busy?'Assessing…':'Assess readiness'}</Button>
    </form>
    {error && <p role="alert">{error}</p>}
    {result && <div className="space-y-3" aria-live="polite"><p>{result.method}</p>
      {result.checks.map((c:any)=><div key={c.name} className="border-t pt-3">
        <strong className={c.status==='pass'?'text-green-800':'text-amber-900'}>{c.status.toUpperCase()} · {c.name}</strong>
        <p className="break-words">{c.evidence}</p>{c.suggestion && <p>{c.suggestion}</p>}
      </div>)}</div>}
  </Card>;
}
