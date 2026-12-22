'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { CheckCircle2, Circle } from 'lucide-react';
import { useWorkspace } from '@/context/workspace-context';

export type Progress = {connected:boolean; diagnosed:boolean; rule:boolean; report:boolean};

export function ReviewConfirmation(){
  const { user, scope, activeDataset } = useWorkspace();
  const key = 'dd-review-' + user?.id + '-' + scope?.active + '-' + activeDataset?.active_version_id;
  const [done,setDone] = useState(false);
  useEffect(()=>{setDone(localStorage.getItem(key)==='yes')},[key]);
  return <button type="button" className="font-semibold underline" aria-pressed={done}
    onClick={()=>{
      if(done) localStorage.removeItem(key);
      else localStorage.setItem(key,'yes');
      setDone(!done);
    }}>{done?'Reviewed on this device · Undo':'Mark recommendations reviewed'}</button>;
}

export function GettingStarted({progress}:{progress?:Progress}){
  const {user, scope, datasets} = useWorkspace();
  const key = 'dd-start-' + user?.id + '-' + scope?.active;
  const [hidden,hide]=useState(false);
  const [reviewed,review]=useState(false);
  useEffect(()=>{
    hide(localStorage.getItem(key)==='skip');
    review(datasets.some(d=>localStorage.getItem('dd-review-'+user?.id+'-'+scope?.active+'-'+d.active_version_id)==='yes'));
  },[key,datasets,user?.id,scope?.active]);
  if (!progress || !scope?.active) return null;
  const steps = [
    {name:'Create a workspace',link:'/team',done:true},
    {name:'Upload a file or connect a source',link:'/upload',done:progress.connected||datasets.length>0},
    {name:'Run a profile or scan',link:datasets.length?'/health-report':'/monitoring',done:progress.diagnosed},
    {name:'Review recommendations',link:'/optimization',done:reviewed},
    {name:'Add an active monitoring rule',link:'/monitoring',done:progress.rule},
    {name:'Generate a report',link:'/reports',done:progress.report},
  ];
  const completed=steps.filter(step=>step.done).length;
  if(hidden)return <button className="text-sm font-semibold underline" onClick={()=>{localStorage.removeItem(key);hide(false)}}>Show setup checklist ({completed}/6)</button>;
  return <section className="space-y-3 rounded-xl border bg-white p-5 text-sm" aria-labelledby="start-heading">
    <div className="flex flex-wrap justify-between gap-2"><h2 id="start-heading" className="font-display text-lg font-bold">Workspace setup · {completed}/6</h2>
    <button className="font-semibold underline" onClick={()=>{localStorage.setItem(key,'skip');hide(true)}}>Skip checklist</button></div>
    <p className="text-muted">{!datasets.length?'Upload a CSV or Excel file for an automatic health check. For recurring scans, ask your operator to approve a read-only source.':
      !reviewed?'Open the health report to see what lowered the score. In Optimization Studio, load recommendations and review the trade-offs before previewing changes.':
      'Set limits in Monitoring. If a check fails, open Data Autopsy to compare the affected scan with the last clean one.'}</p>
    <ol className="grid gap-x-5 gap-y-1 sm:grid-cols-2 xl:grid-cols-3">{steps.map(({name,link,done})=>
      <li key={name}><Link href={link} className="flex items-center gap-2 py-2 font-semibold hover:underline">
        {done?<CheckCircle2 aria-hidden className="h-5 w-5 shrink-0 rounded-full bg-limeAccent text-obsidian"/>:<Circle aria-hidden className="h-5 w-5 shrink-0 text-muted"/>}
        <span className="sr-only">{done?'Complete. ':'Pending. '}</span>{name}
      </Link></li>)}</ol>
    <p className="text-xs text-muted">File tools require an upload. Monitoring uses a separate connection. Review confirmations and checklist visibility are saved on this device.</p>
  </section>;
}
