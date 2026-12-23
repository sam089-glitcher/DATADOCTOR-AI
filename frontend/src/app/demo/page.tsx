'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { apiFetch, apiDownload } from '@/lib/api';
import { Card, Button } from '@/components/ui/primitives';

export default function Demo(){
  const [delivery,select]=useState(false);
  if(delivery) return <Delivery back={()=>select(false)}/>;
  return <OrderDemo delivery={()=>select(true)}/>;
}

function Delivery({back}:{back:()=>void}){
  const [items,show]=useState<any[]>([]);
  const [index,choose]=useState(1);
  const [error,fail]=useState('');
  function load(){
    fail('');
    apiFetch('/demo').then(show).catch(e=>fail(e.message));
  }
  useEffect(load,[]);
  const row=items[index];
  return <main className="mx-auto max-w-5xl space-y-6 px-5 py-8 text-sm">
    <nav className="flex items-center justify-between"><Link className="font-display text-xl font-bold" href="/">DataDoctor AI</Link>
      <Link className="font-bold underline" href="/auth?mode=register">Create a workspace</Link></nav>
    <button className="underline" onClick={back}>Back to order monitoring</button>
    <section className="rounded-3xl bg-obsidian p-7 text-white md:p-10">
      <p className="font-bold uppercase tracking-widest text-limeAccent">Synthetic demo · Delivery times</p>
      <h1 className="my-4 text-3xl font-bold md:text-5xl">What changed in the import?</h1>
      <p className="max-w-2xl text-slate-200">Explore 180 generated deliveries across three snapshots. The second import loses distance readings and shifts item counts. The third reloads the original synthetic records. Nothing is saved to a workspace.</p>
    </section>
    {error && <p role="alert">{error} <button className="underline" onClick={load}>Retry</button></p>}
    {!row && !error && <p role="status">Profiling records and evaluating the model…</p>}
    {row && <>
      <h2 className="text-xl font-bold">Data Time Machine</h2>
      <div className="grid gap-3 sm:grid-cols-3">{items.map((s,i)=><button key={i} aria-pressed={index===i}
        className={'space-y-2 rounded-2xl border p-5 text-left '+(index===i?'border-obsidian bg-white ring-1 ring-obsidian':'bg-white')}
        onClick={()=>choose(i)}>
        <b>{i+1} · {s.name}</b><p>Scan quality {s.quality} / 100</p>
        <span className="block h-2 overflow-hidden rounded-full bg-canvas"><span className="block h-full bg-[#7CAC10]" style={{width:s.quality+'%'}}/></span>
      </button>)}</div>
      <div className="grid gap-4 md:grid-cols-2" aria-live="polite">
        <Card className="space-y-3 p-6"><h2 className="text-xl font-bold">Dataset profile</h2>
          <p>{row.rows} rows · {row.missing} missing cells · Profile health {row.health} / 100</p>
          <p>Scan quality measures completeness and uniqueness. The profile also checks consistency, outliers and structure.</p>
          {row.checks.map((c:any)=><p key={c.name} className="font-semibold">{c.name} · {c.failures} failures</p>)}</Card>
        <Card className="space-y-3 p-6"><h2 className="text-xl font-bold">ML diagnostics</h2>
          <p className="font-display text-3xl font-bold">{row.mae} min</p>
          <p>Mean absolute error in five validation folds. Ridge regression uses distance and item count with median imputation fitted inside each fold.</p></Card>
        <Card className="space-y-3 p-6"><h2 className="text-xl font-bold">Data Autopsy · Drift</h2>
          {!row.changes.length && <p>No findings against the baseline.</p>}
          {row.changes.map((c:any,i:number)=><div key={i} className="border-t pt-3">
            <b>{c.metric} · {c.column}</b><p>{c.before} → {c.after}</p><p>{c.possible} {c.next_step}</p></div>)}</Card>
        <Card className="space-y-3 p-6"><h2 className="text-xl font-bold">Smart Prescriptions</h2>
          {!row.advice.length && <p>No profile findings for this snapshot.</p>}
          {row.advice.map((a:any,i:number)=><div key={i} className="border-t pt-3"><b>{a.issue}</b><p>{a.evidence}</p>
            <p>{a.recommendation} {a.side_effect}</p></div>)}
          {index!==2 && <Button variant="lime" onClick={()=>choose(2)}>Inspect corrected import</Button>}</Card>
      </div>
    </>}
  </main>;
}

type OrderScan = {
  name:string;rows:number;quality:number;duplicates:number;
  checks:{name:string;failures:number}[];
  incident:null|{status:string;first_scan:number};
  advice:{issue:string;evidence:string;side_effect:string}[];
};

function OrderDemo({delivery}:{delivery:()=>void}){
  const [scans,setScans]=useState<OrderScan[]>([]);
  const [index,select]=useState(0);
  const [error,fail]=useState('');
  const [exporting, setExporting]=useState(false);
  async function report(){
    setExporting(true);
    fail('');
    try { await apiDownload('/demo/orders/report','synthetic-order-investigation.pdf'); }
    catch { fail('Report unavailable. Try the download again.'); }
    finally { setExporting(false); }
  }
  function load(){
    fail('');
    apiFetch('/demo/orders').then(setScans).catch(()=>fail('Could not load the sample orders.'));
  }
  useEffect(load,[]);
  const row=scans[index];
  return <main className="mx-auto max-w-5xl px-5 py-6 text-sm">
    <nav className="flex flex-wrap items-center justify-between gap-4 pb-6">
      <Link href="/" className="font-display text-xl font-bold">DataDoctor AI</Link>
      <Link href="/auth?mode=register" className="font-semibold underline">Create a workspace</Link>
    </nav>
    <section className="rounded-xl bg-obsidian p-6 text-white sm:p-9">
      <p className="text-xs font-bold uppercase tracking-wider text-limeAccent">Synthetic demo · Online orders</p>
      <h1 className="mt-3 text-3xl font-bold sm:text-4xl">Catch a broken order import</h1>
      <p className="mt-3 max-w-2xl leading-relaxed text-slate-200">A shop tracks customer IDs and repeated orders. Follow three scans to see what happens when an upstream change breaks the import. This demo reads and saves nothing in your workspace.</p>
    </section>
    {error && <p role="alert">{error} <button className="underline" onClick={load}>Retry</button></p>}
    {!row && !error && <p role="status">Checking synthetic orders…</p>}
    {row && <>
      <div className="my-5 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-bold">Data Time Machine</h2>
        <button className="font-semibold underline" onClick={()=>select(0)}>Reset demo</button>
      </div>
      <div className="grid gap-2 sm:grid-cols-3">{scans.map((s,i)=>
        <button key={s.name} aria-pressed={index===i} onClick={()=>select(i)}
          className={'flex flex-wrap items-center justify-between gap-2 rounded-xl border bg-white px-4 py-3 text-left '+(index===i?'border-obsidian ring-1 ring-obsidian':'')}>
          <span className="font-bold">{s.name}</span><span>{s.quality}/100</span>
        </button>)}</div>
      <div aria-live="polite" className="my-4 grid gap-4 sm:grid-cols-2">
        <Card className="space-y-3 p-5">
          <h2 className="font-display text-xl font-bold">{row.incident ? 'Incident '+row.incident.status.toLowerCase() : 'Baseline established'}</h2>
          <p>{row.rows} rows · Scan quality {row.quality}/100</p>
          <p className="font-semibold">{row.checks[0].failures} missing customer IDs</p>
          <p className="font-semibold">{row.duplicates} repeated orders</p>
          <p className="leading-relaxed text-muted">Quality combines completeness and row uniqueness. The two critical checks require a customer ID and a unique order ID.</p>
          {index<2 && <Button variant="lime" onClick={()=>select(index+1)}>{index===0?'Simulate import fault':'Inspect corrected import'}</Button>}
        </Card>
        <Card className="space-y-3 p-5">
          <h2 className="font-display text-xl font-bold">Data Autopsy</h2>
          {index===0?<p>Both checks pass. Simulate the next import to see a monitoring incident.</p>:<>
            <p>First detected on scan {row.incident?.first_scan}. The customer mapping was lost and a batch was replayed in this scenario. In a live investigation, verify that explanation against source logs.</p>
            {row.checks.map((c,i)=><div key={c.name} className="flex justify-between gap-3 border-t pt-2">
              <b>{c.name}</b><span>{scans[index-1].checks[i].failures} → {c.failures} failures</span>
            </div>)}
            {index===2 && <p>Reloaded customer IDs from the verified source, removed exact replays and checked all orders against the baseline.</p>}
          </>}
        </Card>
      </div>
      {index===2 && <Button variant="lime" disabled={exporting} onClick={report}>
        {exporting ? 'Preparing report…' : 'Download investigation PDF'}
      </Button>}
      <details className="my-4 text-muted"><summary className="cursor-pointer font-semibold">How is scan quality calculated?</summary>
        <p className="mt-2">Multiply the fraction of filled cells by the fraction of nonduplicate records, then scale to 100. A critical rule can fail even with a high score. The upload health score uses a separate weighted rubric.</p>
      </details>
      {index===1 && <Card className="space-y-3 p-5"><h2 className="text-xl font-bold">Smart Prescriptions</h2>
        <p>Recover IDs from the source by order key. Never guess a customer identity. Confirm repeated IDs represent replays before removing records.</p>
        {row.advice.map(a=><p key={a.issue}><b>{a.issue}</b> · {a.evidence} {a.side_effect}</p>)}</Card>}
    </>}
    <button className="mt-5 font-semibold underline" onClick={delivery}>Explore delivery ML</button>
  </main>;
}
