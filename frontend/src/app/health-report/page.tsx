'use client';

import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Copy, HeartPulse, RefreshCw, Sparkles } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Readiness } from '@/components/Readiness';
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
  NoDatasetSelected,
  StatCard,
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';

export default function HealthReportPage() {
  const { activeDataset, refreshDatasets } = useWorkspace();
  const [profile, setProfile] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const loadQuality = React.useCallback(async (recompute = false) => {
    if (!activeDataset) return;
    setBusy(true);
    setError('');
    try {
      if (recompute) {
        const res = await api.runQualityAnalysis(activeDataset.id);
        setProfile(res.quality);
        await refreshDatasets(activeDataset.id);
      } else {
        const res = await api.getProfile(activeDataset.id);
        setProfile(res.profile);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load quality profile.');
    } finally {
      setBusy(false);
    }
  }, [activeDataset, refreshDatasets]);

  useEffect(() => { void loadQuality(); }, [loadQuality]);

  const missingChart = (profile?.columns || [])
    .filter((c: any) => c.missing > 0)
    .sort((a: any, b: any) => b.missing_pct - a.missing_pct)
    .slice(0, 12);

  const corr = profile?.correlation_matrix;

  return (
    <AppShell
      title="Step 3 · Dataset Health & Quality Report"
      subtitle="Transparent quality formula, missingness patterns, duplicates, IQR/Z-score/MAD outliers, and consistency audit"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Badge variant="obsidian">{activeDataset.name}</Badge>
              <Badge>{profile ? `${profile.rows.toLocaleString()} rows × ${profile.columns_count} cols` : 'Loading...'}</Badge>
            </div>
            <Button onClick={() => loadQuality(true)} disabled={busy} variant="lime" size="sm">
              <RefreshCw className={`h-3.5 w-3.5 ${busy ? 'animate-spin' : ''}`} />
              Re-run Deep Quality Analysis
            </Button>
          </div>

          {error && <Alert tone="danger">{error}</Alert>}

          {profile && (
            <>
              <Readiness key={activeDataset.active_version_id} dataset={activeDataset} columns={profile.columns.map((c:any)=>c.name)} />
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard
                  label="Health Score"
                  value={`${profile.quality_score}/100`}
                  sub="Auditable 5-factor index"
                  icon={HeartPulse}
                  tone={profile.quality_score >= 85 ? 'success' : profile.quality_score >= 65 ? 'warning' : 'danger'}
                />
                <StatCard
                  label="Missing Cells"
                  value={profile.missing_cells.toLocaleString()}
                  sub={`${profile.missing_pct}% overall · ${profile.missing_rows} rows affected`}
                  icon={AlertTriangle}
                  tone={profile.missing_cells > 0 ? 'warning' : 'success'}
                />
                <StatCard
                  label="Duplicate Rows"
                  value={profile.duplicate_rows.toLocaleString()}
                  sub={`${profile.duplicate_pct}% of rows`}
                  icon={Copy}
                  tone={profile.duplicate_rows > 0 ? 'warning' : 'success'}
                />
                <StatCard
                  label="Consistency Flags"
                  value={
                    (profile.empty_columns?.length || 0) +
                    (profile.consistency?.mixed_type_columns?.length || 0) +
                    (profile.consistency?.inconsistent_categorical_columns?.length || 0) +
                    (profile.consistency?.constant_columns?.length || 0)
                  }
                  sub={`${profile.outliers?.length || 0} columns with outliers`}
                  icon={Sparkles}
                  tone="primary"
                />
              </div>

              {/* Transparent Health Score Breakdown */}
              <Card>
                <CardHeader>
                  <CardTitle>Transparent Health Score Formula</CardTitle>
                  <CardDescription>
                    {profile.health_score_breakdown?.scope} <code className="break-words rounded bg-canvas px-2 py-0.5 font-mono text-[11px] text-ink">
                      {profile.health_score_breakdown?.formula}
                    </code>
                  </CardDescription>
                </CardHeader>
                <CardContent className="grid gap-3 md:grid-cols-5">
                  {(profile.health_score_breakdown?.components || []).map((comp: any) => (
                    <div key={comp.name} className="rounded-2xl border border-[#E5E7E1] bg-canvas p-4">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-bold text-ink">{comp.name}</span>
                        <Badge variant="primary">{Math.round(comp.weight * 100)}%</Badge>
                      </div>
                      <div className="mt-2 font-display text-2xl font-bold text-ink">{comp.score ?? 'N/A'}</div>
                      <div className="mt-2 h-2 w-full rounded-full bg-[#DFE2DA]">
                        <div className="h-2 rounded-full bg-obsidian" style={{ width: `${Math.min(100, comp.score)}%` }} />
                      </div>
                      <p className="mt-2 text-[11px] leading-snug text-muted">{comp.detail}</p>
                      {comp.calculation && <details className="mt-2 text-xs leading-relaxed">
                        <summary className="cursor-pointer font-semibold">How this was scored</summary>
                        <p>{comp.calculation}</p>
                        {comp.applicable && <p>{comp.points_lost} points lost</p>}
                        {!!comp.columns?.length && <p className="break-words">{comp.columns.join(', ')}</p>}
                        <p>{comp.action}</p>
                      </details>}
                    </div>
                  ))}
                </CardContent>
              </Card>

              {/* Missingness Chart & Patterns */}
              <div className="grid gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Missing Values by Column (%)</CardTitle>
                    <CardDescription>Row distribution: {profile.row_missing_buckets?.complete_0_pct} complete rows</CardDescription>
                  </CardHeader>
                  <CardContent className="h-72">
                    <ul className="sr-only" aria-label="Missing percentages by column">
                      {missingChart.map((c:any)=><li key={c.name}>{c.name} {c.missing_pct}% missing</li>)}
                    </ul>
                    {missingChart.length > 0 ? (
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={missingChart} margin={{ top: 10, right: 12, left: -16, bottom: 28 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                          <XAxis dataKey="name" tick={{ fill: '#5C626E', fontSize: 10 }} angle={-18} textAnchor="end" />
                          <YAxis tick={{ fill: '#5C626E', fontSize: 10 }} unit="%" />
                          <Tooltip
                            contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '11px' }}
                          />
                          <Bar isAnimationActive={false} dataKey="missing_pct" name="Missing %" fill="#F59E0B" radius={[6, 6, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="flex h-full items-center justify-center gap-2 text-xs font-semibold text-emerald-700">
                        <CheckCircle2 className="h-4 w-4" /> Zero missing values across all columns.
                      </div>
                    )}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Missingness Patterns & Duplicate Combinations</CardTitle>
                    <CardDescription>Co-occurring null columns and composite key checks</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {profile.empty_columns?.length > 0 && (
                      <Alert tone="danger" title="Completely Empty Columns">
                        {profile.empty_columns.join(', ')}
                      </Alert>
                    )}
                    <div>
                      <h4 className="mb-2 text-xs font-bold text-ink">Top Missingness Co-occurrence Patterns</h4>
                      {profile.missingness_patterns?.length ? (
                        <div className="space-y-2">
                          {profile.missingness_patterns.slice(0, 5).map((p: any, idx: number) => (
                            <div key={idx} className="flex items-center justify-between rounded-2xl border border-[#E5E7E1] bg-canvas px-3.5 py-2.5 text-xs">
                              <span className="truncate font-medium text-ink">{p.missing_columns.join(' + ')}</span>
                              <Badge variant="warning">
                                {p.row_count} rows ({p.row_pct}%)
                              </Badge>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-muted">No multi-column missingness patterns.</p>
                      )}
                    </div>
                    {profile.duplicate_combination_checks?.length > 0 && (
                      <div>
                        <h4 className="mb-2 text-xs font-bold text-ink">Duplicate Column Combinations</h4>
                        <div className="space-y-1.5">
                          {profile.duplicate_combination_checks.map((d: any, i: number) => (
                            <div key={i} className="flex items-center justify-between text-xs text-muted">
                              <span>{d.columns.join(' + ')}</span>
                              <span>{d.duplicate_combinations} overlapping ({d.duplicate_pct}%)</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>

              {/* Outliers & Consistency */}
              <div className="grid gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Outlier Detection (IQR, Z-Score & Robust MAD)</CardTitle>
                    <CardDescription>Z-score flags are annotated for Gaussian skewness suitability (|skew| ≤ 1.0)</CardDescription>
                  </CardHeader>
                  <CardContent className="overflow-x-auto">
                    {profile.outliers?.length ? (
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-[#E5E7E1] text-muted">
                            <th className="pb-2 font-semibold">Column</th>
                            <th className="pb-2 font-semibold">IQR (1.5×)</th>
                            <th className="pb-2 font-semibold">Z-Score (&gt;3)</th>
                            <th className="pb-2 font-semibold">MAD Robust</th>
                          </tr>
                        </thead>
                        <tbody>
                          {profile.outliers.map((o: any) => (
                            <tr key={o.column} className="border-b border-[#ECEEE9] last:border-0">
                              <td className="py-2.5 font-bold text-ink">{o.column}</td>
                              <td className="py-2.5 text-ink">{o.iqr_outliers}</td>
                              <td className="py-2.5 text-ink">
                                {o.zscore_outliers}{' '}
                                {!o.zscore_appropriate && <span className="text-[10px] font-semibold text-amber-700">(skewed)</span>}
                              </td>
                              <td className="py-2.5">
                                <Badge variant={o.robust_outlier_pct >= 3 ? 'warning' : 'default'}>
                                  {o.mad_outliers} ({o.robust_outlier_pct}%)
                                </Badge>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    ) : (
                      <p className="text-xs text-muted">No extreme numeric outliers detected.</p>
                    )}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Data Consistency & Skewness Audit</CardTitle>
                    <CardDescription>Mixed types, case/whitespace collisions, constant & high-cardinality features</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs">
                    {profile.consistency?.constant_columns?.length > 0 && (
                      <Alert tone="warning" title="Constant Columns">
                        {profile.consistency.constant_columns.join(', ')}
                      </Alert>
                    )}
                    {profile.consistency?.mixed_type_columns?.map((m: any) => (
                      <Alert key={m.column} tone="warning" title={`Type/Format Issue: ${m.column}`}>
                        {m.detail}
                      </Alert>
                    ))}
                    {profile.consistency?.inconsistent_categorical_columns?.map((cat: any) => (
                      <Alert key={cat.column} tone="info" title={`Inconsistent Labels: ${cat.column}`}>
                        {cat.collisions.map((c: any) => c.variants.join(' vs ')).join(' | ')}
                      </Alert>
                    ))}
                    {profile.consistency?.high_cardinality_columns?.length > 0 && (
                      <Alert tone="info" title="High-Cardinality Categoricals">
                        {profile.consistency.high_cardinality_columns
                          .map((h: any) => `${h.column} (${h.unique} unique, ${h.unique_pct}%)`)
                          .join(', ')}
                      </Alert>
                    )}
                    {profile.consistency?.skewed_columns?.length > 0 && (
                      <div className="rounded-2xl border border-[#E5E7E1] bg-canvas p-3.5">
                        <div className="font-bold text-ink">Skewed Numeric Columns (|skew| ≥ 1.0)</div>
                        <div className="mt-2 flex flex-wrap gap-2">
                          {profile.consistency.skewed_columns.map((s: any) => (
                            <Badge key={s.column} variant="warning">
                              {s.column}: {s.skewness} ({s.direction})
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>

              {/* Correlation Matrix */}
              {corr && corr.columns?.length >= 2 && (
                <Card>
                  <CardHeader>
                    <CardTitle>Pearson Numeric Correlation Matrix</CardTitle>
                    <CardDescription>
                      {corr.high_correlations?.length
                        ? `High correlations (|r| ≥ 0.7): ${corr.high_correlations.map((p: any) => `${p.col_a} ↔ ${p.col_b} (${p.pearson_r})`).join(', ')}`
                        : 'No extreme pairwise collinearity (|r| ≥ 0.7) detected among numeric features.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="overflow-x-auto">
                    <table className="text-[11px]">
                      <thead>
                        <tr>
                          <th className="p-1.5 text-left text-muted">Feature</th>
                          {corr.columns.map((c: string) => (
                            <th key={c} className="max-w-[90px] truncate p-1.5 text-center text-muted" title={c}>
                              {c}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {corr.columns.map((rowCol: string, i: number) => (
                          <tr key={rowCol}>
                            <td className="max-w-[120px] truncate pr-3 font-semibold text-ink">{rowCol}</td>
                            {corr.matrix[i].map((val: number | null, j: number) => {
                              if (val === null) return <td key={j} title="Insufficient paired values or no variation" className="text-center text-muted">N/A</td>;
                              const abs = Math.abs(val);
                              const bg =
                                i === j
                                  ? 'bg-obsidian text-limeAccent font-bold'
                                  : val > 0.5
                                    ? 'bg-[#D9F99D] text-obsidian font-bold'
                                    : val < -0.5
                                      ? 'bg-red-100 text-red-900 font-bold'
                                      : abs > 0.25
                                        ? 'bg-[#ECEEE9] text-ink'
                                        : 'bg-white text-muted';
                              return (
                                <td key={j} className={`border border-[#ECEEE9] px-2.5 py-1.5 text-center font-mono ${bg}`}>
                                  {val.toFixed(2)}
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </CardContent>
                </Card>
              )}
            </>
          )}
        </div>
      )}
    </AppShell>
  );
}
