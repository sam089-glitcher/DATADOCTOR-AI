'use client';

import { useEffect, useState } from 'react';
import { apiFetch } from '@/lib/api';

export type Limits = {
  storage_mb: number;
  monitors: number;
  training_jobs: number;
  rules: boolean;
  teams: boolean;
  price: number | null;
};

export function PlanList() {
  const [plans, setPlans] = useState<Record<string, Limits>>();
  const [failed, setFailed] = useState(false);
  function load() {
    setFailed(false);
    apiFetch<Record<string, Limits>>('/plans').then(setPlans).catch(() => setFailed(true));
  }
  useEffect(load, []);
  if (failed) return <p role="alert">Prices unavailable. <button className="underline" onClick={load}>Retry</button></p>;
  if (!plans) return <p role="status">Loading plans…</p>;
  return <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
    {Object.entries(plans).map(([name, p]) => <section className="rounded-2xl border border-[#DADDD4] bg-white p-5" key={name}>
      <h3 className="text-sm font-bold capitalize">{name}</h3>
      <p className="mb-3 mt-2 font-display text-2xl font-bold">
        {name === 'trial' ? '14 days' : p.price === null ? 'Custom' : '₹' + p.price.toLocaleString('en-IN')}
        {!!p.price && <span className="text-xs font-normal"> / month</span>}
      </p>
      <ul className="space-y-1 text-sm text-[#4B515C]">
        <li>{p.storage_mb.toLocaleString()} MiB of storage</li>
        <li>Dataset diagnostics</li>
        {!!p.training_jobs && <li>{p.training_jobs} training jobs per term</li>}
        {!!p.monitors && <li>{p.monitors} source {p.monitors === 1 ? 'monitor' : 'monitors'}</li>}
        {p.rules && <li>Custom rules</li>}
        {p.teams && <li>Team workspaces</li>}
      </ul>
    </section>)}
  </div>;
}
