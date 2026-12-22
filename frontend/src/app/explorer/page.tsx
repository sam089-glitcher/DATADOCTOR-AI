'use client';

import React, { useEffect, useState } from 'react';
import { ArrowUpDown, ChevronLeft, ChevronRight, Database, Download, Search } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { AppShell } from '@/components/layout/AppShell';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  NoDatasetSelected,
  Select,
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';

export default function ExplorerPage() {
  const { activeDataset } = useWorkspace();
  const [versionId, setVersionId] = useState<string>('');
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [preview, setPreview] = useState<any | null>(null);
  const [profile, setProfile] = useState<any | null>(null);
  const [selectedCol, setSelectedCol] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (activeDataset) {
      setVersionId(activeDataset.active_version_id || '');
      setPage(1);
      setSortBy('');
      setSearch('');
    }
  }, [activeDataset]);

  useEffect(() => {
    if (!versionId || !activeDataset?.versions?.some((v:any)=>v.id===versionId)) return;
    let cancelled = false;
    setProfile(null);
    setError('');
    api.getProfile(activeDataset.id, versionId)
      .then(res => { if (!cancelled) setProfile(res.profile); })
      .catch(() => { if (!cancelled) setError('Could not load this version’s profile.'); });
    return () => { cancelled = true; };
  }, [activeDataset, versionId]);

  useEffect(() => {
    if (!versionId || !activeDataset?.versions?.some((v:any)=>v.id===versionId)) return;
    let cancelled = false;
    setLoading(true);
    setPreview(null);
    const timer = window.setTimeout(() => {
      api.previewDataset(activeDataset.id, {
        page, page_size:pageSize, version_id:versionId, search:search || undefined,
        sort_by:sortBy || undefined, sort_dir:sortDir,
      }).then(res => {
        if(cancelled) return;
        setPreview(res);
        setSelectedCol(current => res.columns?.some((col:{name:string})=>col.name===current)
          ? current : res.columns?.[0]?.name || '');
      }).catch(e=>{
        if (!cancelled) setError(e instanceof Error ? e.message : 'Failed to load dataset preview.');
      }).finally(()=>{ if(!cancelled) setLoading(false); });
    }, search ? 250 : 0);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [activeDataset, versionId, page, pageSize, search, sortBy, sortDir]);

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(col);
      setSortDir('asc');
    }
    setPage(1);
  };

  const colDetail = profile?.columns?.find((c: any) => c.name === selectedCol) || profile?.columns?.[0];

  return (
    <AppShell
      title="Step 2 · Dataset Explorer"
      subtitle="Search, sort, paginate rows, and inspect each column's type and distribution"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          {error && <Alert tone="danger">{error}</Alert>}

          {/* Controls */}
          <Card className="p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-3">
                <div className="relative w-64">
                  <Search className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-muted" />
                  <Input
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      setPage(1);
                    }}
                    aria-label="Filter rows" placeholder="Filter rows..."
                    className="pl-10"
                  />
                </div>
                <Select aria-label="Dataset version"
                  value={versionId}
                  onChange={(e) => {
                    setVersionId(e.target.value);
                    setPage(1);
                  }}
                  className="w-56"
                >
                  {(activeDataset.versions || []).map((v: any) => (
                    <option key={v.id} value={v.id}>
                      {v.label} ({v.row_count}×{v.column_count})
                    </option>
                  ))}
                </Select>
              </div>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => api.downloadDataset(activeDataset.id, 'csv', versionId || undefined)}
                >
                  <Download className="h-3.5 w-3.5" /> CSV
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => api.downloadDataset(activeDataset.id, 'xlsx', versionId || undefined)}
                >
                  <Download className="h-3.5 w-3.5" /> XLSX
                </Button>
              </div>
            </div>
          </Card>

          {/* Column Inspector + Distribution */}
          {profile && (
            <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
              <Card>
                <CardHeader>
                  <CardTitle>Schema & Inferred Types ({profile.columns_count} columns)</CardTitle>
                  <CardDescription>Click any column to inspect summary statistics & histogram</CardDescription>
                </CardHeader>
                <CardContent className="max-h-80 space-y-1.5 overflow-y-auto p-3">
                  {profile.columns.map((c: any) => {
                    const active = c.name === colDetail?.name;
                    return (
                      <button
                        key={c.name}
                        onClick={() => setSelectedCol(c.name)}
                        className={`flex w-full items-center justify-between rounded-2xl px-3.5 py-2.5 text-left text-xs transition ${
                          active
                            ? 'bg-obsidian text-white shadow-sm'
                            : 'text-ink hover:bg-subtle'
                        }`}
                      >
                        <div className="min-w-0">
                          <div className="truncate font-bold">{c.name}</div>
                          <div className={`text-[10px] ${active ? 'text-slate-300' : 'text-muted'}`}>
                            {c.inferred_type} · {c.dtype}
                          </div>
                        </div>
                        <div className="flex shrink-0 items-center gap-2">
                          {c.missing > 0 && <Badge variant="warning">{c.missing_pct}% null</Badge>}
                          <Badge variant={active ? 'primary' : 'default'}>{c.unique} uniq</Badge>
                        </div>
                      </button>
                    );
                  })}
                </CardContent>
              </Card>

              {colDetail && (
                <Card>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div>
                        <CardTitle>{colDetail.name}</CardTitle>
                        <CardDescription>
                          {colDetail.inferred_type} · {colDetail.unique} unique · {colDetail.missing} missing ({colDetail.missing_pct}%)
                        </CardDescription>
                      </div>
                      <Badge variant="obsidian">{colDetail.dtype}</Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {colDetail.stats && (
                      <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
                        {[
                          ['Mean', colDetail.stats.mean],
                          ['Median', colDetail.stats.median],
                          ['Std', colDetail.stats.std],
                          ['Min', colDetail.stats.min],
                          ['Max', colDetail.stats.max],
                          ['Skew', colDetail.stats.skewness],
                        ].map(([lbl, val]) => (
                          <div key={String(lbl)} className="rounded-2xl border border-[#E5E7E1] bg-canvas p-2.5">
                            <div className="text-[10px] font-medium text-muted">{lbl}</div>
                            <div className="mt-0.5 text-xs font-bold text-ink">{val ?? '—'}</div>
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="h-48">
                      {colDetail.distribution?.length ? (
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={colDetail.distribution} margin={{ top: 5, right: 10, left: -20, bottom: 20 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                            <XAxis dataKey="range" tick={{ fill: '#5C626E', fontSize: 10 }} interval={0} angle={-15} textAnchor="end" />
                            <YAxis tick={{ fill: '#5C626E', fontSize: 10 }} />
                            <Tooltip
                              contentStyle={{
                                backgroundColor: '#111214',
                                borderColor: '#27292E',
                                borderRadius: '12px',
                                color: '#FFFFFF',
                                fontSize: '11px',
                              }}
                            />
                            <Bar isAnimationActive={false} dataKey="count" fill="#111214" radius={[6, 6, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      ) : (
                        <div className="flex h-full items-center justify-center text-xs text-muted">
                          No distribution bins available for this column.
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          )}

          {/* Paginated Table */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-obsidian text-limeAccent">
                  <Database className="h-4 w-4" />
                </div>
                <div>
                  <CardTitle>Data Rows Preview ({preview?.version_label || 'Active'})</CardTitle>
                  <CardDescription>
                    {preview ? `${preview.total_rows.toLocaleString()} matching rows · Page ${preview.page} of ${preview.total_pages}` : 'Loading rows...'}
                  </CardDescription>
                </div>
              </div>
              {preview && (
                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={page <= 1 || loading}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    <ChevronLeft className="h-4 w-4" /> Prev
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={page >= preview.total_pages || loading}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    Next <ChevronRight className="h-4 w-4" />
                  </Button>
                </div>
              )}
            </CardHeader>
            <CardContent className="overflow-x-auto p-0">
              {preview && (
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#E5E7E1] bg-canvas text-ink">
                      {preview.columns.map((c: any) => (
                        <th key={c.name} className="whitespace-nowrap px-4 py-3 font-bold">
                          <button
                            onClick={() => toggleSort(c.name)}
                            className="inline-flex items-center gap-1 hover:text-[#4D7C0F]"
                          >
                            <span>{c.name}</span>
                            <ArrowUpDown className="h-3 w-3 text-muted" />
                          </button>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.rows.map((row: any, rIdx: number) => (
                      <tr key={rIdx} className="border-b border-[#ECEEE9] hover:bg-canvas/70">
                        {preview.columns.map((c: any) => {
                          const val = row[c.name];
                          return (
                            <td key={c.name} className="max-w-[220px] truncate whitespace-nowrap px-4 py-2.5 text-ink">
                              {val === null || val === undefined ? (
                                <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">null</span>
                              ) : (
                                String(val)
                              )}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
