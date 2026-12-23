'use client';

import { GettingStarted, type Progress } from '@/components/GettingStarted';
import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Activity,
  ArrowRight,
  BarChart3,
  BrainCircuit,
  Clock,
  Database,
  FileDown,
  GitCompare,
  HeartPulse,
  Layers,
  Scale,
  UploadCloud,
  Wand2,
} from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { AppShell } from '@/components/layout/AppShell';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  StatCard,
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api, apiFetch } from '@/lib/api';
import { formatBytes, formatDate } from '@/lib/utils';

export default function DashboardPage() {
  const { scope, datasets, activeDataset, selectDataset } = useWorkspace();
  const [jobs, setJobs] = useState<any[]>([]);
  const [models, setModels] = useState<any[]>([]);

  const [summary, setSummary] = useState<{progress:Progress; sources:number; failed_scans:number; awaiting_scan:number; enabled:number; scheduled:number; open:number; critical:number; unacknowledged:number}>();
  const [failed, setFailed] = useState(false);
  const [actionError,setActionError]=useState('');
  const [sub,setSub]=useState<any>();
  useEffect(()=>{
    let current=true;
    if(scope) apiFetch('/subscription').then(r=>{if(current)setSub(r);}).catch(()=>{if(current)setSub(null);});
    return ()=>{current=false;};
  },[scope]);
  const [modelError, setModelError] = useState(false);
  function loadOverview() {
    setFailed(false);
    setSummary(undefined);
    setJobs([]);
    Promise.all([api.listJobs(), apiFetch('/monitoring/summary')])
      .then(([activity, checks]) => { setJobs(activity); setSummary(checks); })
      .catch(() => setFailed(true));
  }
  useEffect(() => { if (scope) loadOverview(); }, [scope]);

  useEffect(() => {
    let current = true;
    setModelError(false);
    setModels([]);
    if (activeDataset?.id) {
      api.listModels(activeDataset.id).then(rows => { if (current) setModels(rows); })
        .catch(() => { if (current) setModelError(true); });
    } else {
      setModels([]);
    }
    return () => { current = false; };
  }, [activeDataset?.id]);

  const avgHealth =
    datasets.some(d => typeof d.health_score === 'number')
      ? (
          datasets.reduce((acc, d) => acc + (typeof d.health_score === 'number' ? d.health_score : 0), 0) /
          Math.max(datasets.filter((d) => typeof d.health_score === 'number').length, 1)
        ).toFixed(1)
      : '—';

  const totalRows = datasets.reduce((acc, d) => acc + (d.row_count || 0), 0);
  const healthChartData = datasets.filter(d => typeof d.health_score === 'number').slice(0, 8).map((d) => ({
    fullName: d.name,
    name: d.name.length > 14 ? `${d.name.slice(0, 13)}…` : d.name,
    health: d.health_score ?? 0,
    rows: d.row_count,
  }));

  return (
    <AppShell
      title="Data Science Overview"
      subtitle="Clear workspace snapshot of your datasets, health scores, jobs, and trained models"
    >
      <div className="space-y-6">
        <GettingStarted progress={summary?.progress}/>
        <Link href="/demo" className="inline-block text-sm font-semibold underline">Explore the synthetic demo</Link>
        {failed ? <p role="alert">Monitoring and job counts unavailable. <button className="underline" onClick={loadOverview}>Retry</button></p> :
          !summary ? <p role="status">Loading monitoring status…</p> :
          <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-obsidian px-6 py-5 text-white">
            <div className="space-y-1">
              <h2 className="font-display text-lg font-bold">{summary.open ? summary.open + (summary.open === 1 ? ' open incident' : ' open incidents') :
                summary.failed_scans ? 'Latest scan failed' : summary.awaiting_scan ? 'Waiting for first scan' :
                summary.enabled ? 'No open incidents' : 'Monitor a data source'}</h2>
              <p className="text-sm text-slate-300">{summary.open || summary.enabled ?
                summary.critical + ' critical · ' + summary.unacknowledged + ' awaiting review · ' + summary.scheduled + ' scheduled monitors' :
                'Connect a read-only source to establish a baseline and track changes.'}</p>
              <p className="text-sm text-slate-300">{summary.sources} connected · {summary.failed_scans} failed latest scans · {summary.awaiting_scan} awaiting first scan</p>
            </div>
            <Link href="/monitoring" className="inline-flex items-center gap-2 rounded-full bg-limeAccent px-4 py-2 text-sm font-bold text-obsidian">
              {summary.open ? 'Review incidents' : 'Open monitoring'}<ArrowRight size={15}/>
            </Link>
          </section>}
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <Link className="font-semibold underline" href="/subscription">{sub ? 'Organization · '+sub.plan+' · '+sub.status+' · '+formatBytes(sub.usage.stored_bytes)+' of '+sub.limits.storage_mb+' MiB' : 'View organization usage'}</Link>
          {sub?.warnings.length>0 && <span role="status">Review usage · {sub.warnings.join(', ')}</span>}
          <Link className="font-semibold underline" href="/time-machine">Compare scan history</Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard label="Managed Datasets" value={datasets.length} sub={`${totalRows.toLocaleString()} total rows indexed`} icon={Database} tone="primary" />
          <StatCard label="Average Health Score" value={avgHealth === '—' ? '—' : `${avgHealth}/100`} sub="Mean of scored datasets" icon={HeartPulse} tone="success" />
          <StatCard label="Trained Experiments" value={!activeDataset || modelError ? '—' : models.length} sub={modelError ? 'Experiments unavailable' : activeDataset ? `For ${activeDataset.name}` : 'Select a dataset'} icon={BrainCircuit} tone="warning" />
          <StatCard label="Recent Jobs" value={failed || !summary ? '—' : jobs.length} sub={failed || !summary ? 'Activity unavailable' : `${jobs.filter((j) => j.status === 'running').length} running in the latest 50`} icon={Activity} tone="primary" />
        </div>

        {datasets.length === 0 ? (
          <EmptyState
            title="Upload your first structured dataset"
            description="Import CSV, XLSX, or JSON files to run profiling, imbalance detection, Fairlearn auditing, ML diagnostics, and reversible optimization."
            action={
              <Link href="/upload">
                <Button variant="lime">
                  <UploadCloud className="h-4 w-4" />
                  Upload Dataset
                </Button>
              </Link>
            }
          />
        ) : (
          <>
            {/* Active Dataset Obsidian Banner */}
            {activeDataset && (
              <div className="rounded-3xl bg-obsidian p-6 text-white shadow-obsidian md:p-7">
                <div className="flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-limeAccent px-3 py-0.5 text-[11px] font-bold uppercase text-obsidian">
                        {activeDataset.file_format}
                      </span>
                      <span className="rounded-full border border-white/20 bg-white/10 px-3 py-0.5 text-[11px] font-semibold text-white">
                        {activeDataset.default_target_column
                          ? `Target: ${activeDataset.default_target_column}`
                          : 'Unsupervised Mode'}
                      </span>
                      {activeDataset.default_sensitive_column && (
                        <span className="rounded-full border border-amber-400/40 bg-amber-400/15 px-3 py-0.5 text-[11px] font-semibold text-amber-200">
                          Sensitive: {activeDataset.default_sensitive_column}
                        </span>
                      )}
                    </div>
                    <h2 className="mt-3 font-display text-2xl font-bold tracking-tight text-white">
                      {activeDataset.name}
                    </h2>
                    <p className="mt-1 text-xs text-slate-300">
                      {activeDataset.row_count.toLocaleString()} rows × {activeDataset.column_count} columns ·{' '}
                      {formatBytes(activeDataset.size_bytes)} · {activeDataset.versions?.length || 1} version(s)
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Link href="/explorer">
                      <Button variant="outline" size="sm">
                        <Database className="h-3.5 w-3.5" /> Explore
                      </Button>
                    </Link>
                    <Link href="/health-report">
                      <Button variant="outline" size="sm">
                        <HeartPulse className="h-3.5 w-3.5" /> Health
                      </Button>
                    </Link>
                    <Link href="/diagnostics">
                      <Button variant="outline" size="sm">
                        <BrainCircuit className="h-3.5 w-3.5" /> Train ML
                      </Button>
                    </Link>
                    <Link href="/optimization">
                      <Button variant="lime" size="sm">
                        <Wand2 className="h-3.5 w-3.5" /> Optimize
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Button>
                    </Link>
                  </div>
                </div>
              </div>
            )}

            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle>Dataset Health Scores</CardTitle>
                  <CardDescription>Up to eight scored datasets. See Health Report for the active weights.</CardDescription>
                </CardHeader>
                <CardContent className="h-72">
                  <ul className="sr-only">{healthChartData.map((d,i)=><li key={i}>{d.fullName} · {d.health} out of 100</li>)}</ul>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart aria-label="Health by dataset" data={healthChartData} margin={{ top: 10, right: 12, left: -16, bottom: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: '#5C626E', fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: '#5C626E', fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#111214',
                          borderColor: '#27292E',
                          borderRadius: '14px',
                          color: '#FFFFFF',
                          fontSize: '12px',
                        }}
                      />
                      <Bar isAnimationActive={false} dataKey="health" fill="#111214" radius={[8, 8, 0, 0]} maxBarSize={42} />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Recent Analysis & Training Jobs</CardTitle>
                  <CardDescription>Background worker status across profiling and model runs</CardDescription>
                </CardHeader>
                <CardContent>
                  {actionError && <p role="alert">{actionError}</p>}
                  {failed ? <p role="status">Activity unavailable</p> : !summary ? <p role="status">Loading activity…</p> : jobs.length === 0 ? (
                    <p className="py-12 text-center text-xs text-muted">
                      No background training jobs yet. Launch baseline training from ML Diagnostics.
                    </p>
                  ) : (
                    <div className="space-y-3">
                      {jobs.slice(0, 6).map((job) => (
                        <div
                          key={job.id}
                          className="flex items-center justify-between gap-3 rounded-2xl border border-[#E5E7E1] bg-canvas px-4 py-3"
                        >
                          <div className="min-w-0">
                            <div className="flex items-center gap-2">
                              <span className="text-xs font-bold text-ink">{job.job_type}</span>
                              <Badge
                                variant={
                                  job.status === 'completed'
                                    ? 'primary'
                                    : job.status === 'failed'
                                      ? 'danger'
                                      : 'warning'
                                }
                              >
                                {job.status} ({job.progress}%)
                              </Badge>
                            </div>
                            <p className="mt-0.5 truncate text-[11px] text-muted">{job.stage_message || formatDate(job.created_at)}</p>
                          </div>
                          {['owner','administrator'].includes(scope?.role) && ['pending','running'].includes(job.status) ?
                            <button className="text-xs font-semibold underline" onClick={async()=>{
                              if(!confirm('Cancel this job and discard unfinished results? Compute already used still counts.'))return;
                              setActionError('');
                              try{await apiFetch('/jobs/'+job.id+'/cancel',{method:'POST'});}
                              catch(e){setActionError((e as Error).message);}
                              loadOverview();
                            }}>Cancel</button> : <Clock className="h-4 w-4 shrink-0 text-muted" />}
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>

            {/* Dataset Inventory */}
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Your Datasets</CardTitle>
                  <CardDescription>Select any dataset to inspect it across all modules</CardDescription>
                </div>
                <Link href="/upload">
                  <Button variant="lime" size="sm">
                    <UploadCloud className="h-3.5 w-3.5" />
                    Upload New
                  </Button>
                </Link>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <table className="w-full min-w-[680px] text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#E5E7E1] text-muted">
                      <th className="pb-3 font-semibold">Dataset</th>
                      <th className="pb-3 font-semibold">Format</th>
                      <th className="pb-3 font-semibold">Shape</th>
                      <th className="pb-3 font-semibold">Target</th>
                      <th className="pb-3 font-semibold">Health</th>
                      <th className="pb-3 font-semibold">Versions</th>
                      <th className="pb-3 text-right font-semibold">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {datasets.map((ds) => {
                      const isSel = ds.id === activeDataset?.id;
                      return (
                        <tr key={ds.id} className="border-b border-[#ECEEE9] last:border-0">
                          <td className="py-3.5 font-bold text-ink">{ds.name}</td>
                          <td className="py-3.5 uppercase text-muted">{ds.file_format}</td>
                          <td className="py-3.5 text-ink">
                            {ds.row_count.toLocaleString()} × {ds.column_count}
                          </td>
                          <td className="py-3.5 text-muted">{ds.default_target_column || 'Unsupervised'}</td>
                          <td className="py-3.5">
                            <Badge
                              variant={
                                (ds.health_score ?? 0) >= 85
                                  ? 'primary'
                                  : (ds.health_score ?? 0) >= 65
                                    ? 'warning'
                                    : 'danger'
                              }
                            >
                              {ds.health_score ?? '—'}/100
                            </Badge>
                          </td>
                          <td className="py-3.5 text-muted">
                            <span className="inline-flex items-center gap-1">
                              <Layers className="h-3.5 w-3.5" />
                              {ds.versions?.length || 1}
                            </span>
                          </td>
                          <td className="py-3.5 text-right">
                            <Button
                              size="sm"
                              variant={isSel ? 'primary' : 'outline'}
                              onClick={() => selectDataset(ds.id)}
                            >
                              {isSel ? 'Active' : 'Select'}
                            </Button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </CardContent>
            </Card>

            {/* Quick Navigation Grid */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { href: '/imbalance', title: 'Class Imbalance', desc: 'Binary/multiclass ratio & resampling CV', icon: BarChart3 },
                { href: '/fairness', title: 'Fairness & Bias', desc: 'Representation, measurement & Fairlearn', icon: Scale },
                { href: '/comparison', title: 'Model Comparison', desc: 'Before vs after optimization tradeoffs', icon: GitCompare },
                { href: '/reports', title: 'Reports & Exports', desc: 'PDF, XLSX, CSV & JSON reports', icon: FileDown },
              ].map((tile) => {
                const Icon = tile.icon;
                return (
                  <Link key={tile.href} href={tile.href}>
                    <Card className="h-full p-5 transition hover:-translate-y-0.5 hover:border-obsidian/40">
                      <div className="flex h-9 w-9 items-center justify-center rounded-full bg-obsidian text-limeAccent">
                        <Icon className="h-4 w-4" />
                      </div>
                      <h3 className="mt-3 font-display text-sm font-bold text-ink">{tile.title}</h3>
                      <p className="mt-1 text-xs text-muted">{tile.desc}</p>
                    </Card>
                  </Link>
                );
              })}
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
