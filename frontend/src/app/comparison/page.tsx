'use client';

import React, { useEffect, useState } from 'react';
import { AlertTriangle, GitCompare, RefreshCw, TrendingUp } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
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
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';

export default function ComparisonPage() {
  const { activeDataset } = useWorkspace();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const loadComparison = React.useCallback(async () => {
    if (!activeDataset) return;
    setLoading(true);
    setError('');
    try {
      const res = await api.getComparison(activeDataset.id);
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load comparison.');
    } finally {
      setLoading(false);
    }
  }, [activeDataset]);

  useEffect(() => { void loadComparison(); }, [loadComparison]);

  const modelRows = data?.model_comparison?.metrics || [];
  const modelChartData = modelRows
    .filter((m: any) => typeof m.before === 'number' && typeof m.after === 'number' && !m.metric.includes('RMSE') && !m.metric.includes('MAE'))
    .slice(0, 7)
    .map((m: any) => ({
      name: m.metric.replace('Validation ', 'Val ').replace('Test ', 'Test '),
      Baseline: m.before,
      Optimized: m.after,
    }));

  return (
    <AppShell
      title="Step 8 · Before & After Comparison Laboratory"
      subtitle="Compare original vs optimized datasets, baseline vs optimized models, CV variability, and fairness trade-offs"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Badge variant="obsidian">{activeDataset.name}</Badge>
              {data && (
                <Badge>
                  {data.dataset_comparison.original_version.label} vs {data.dataset_comparison.optimized_version.label}
                </Badge>
              )}
            </div>
            <Button size="sm" variant="outline" onClick={loadComparison} disabled={loading}>
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh Comparison
            </Button>
          </div>

          {error && <Alert tone="danger">{error}</Alert>}

          {data && (
            <>
              <div className="grid gap-4 lg:grid-cols-2">
                <Card className="p-5">
                  <div className="flex items-center gap-2 text-ink">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-obsidian text-limeAccent">
                      <GitCompare className="h-4 w-4" />
                    </div>
                    <h3 className="font-display text-sm font-bold">Observed Trade-offs</h3>
                  </div>
                  <div className="mt-3 space-y-2">
                    {(data.tradeoffs || []).map((t: string, i: number) => (
                      <div key={i} className="rounded-2xl border border-[#E5E7E1] bg-canvas p-3 text-xs text-ink">
                        {t}
                      </div>
                    ))}
                  </div>
                </Card>

                <Card className="p-5">
                  <div className="flex items-center gap-2 text-ink">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-amber-500 text-obsidian">
                      <AlertTriangle className="h-4 w-4" />
                    </div>
                    <h3 className="font-display text-sm font-bold">Diagnostic Warnings</h3>
                  </div>
                  <div className="mt-3 space-y-2">
                    {data.warnings?.length ? (
                      data.warnings.map((w: string, i: number) => (
                        <Alert key={i} tone="warning">
                          {w}
                        </Alert>
                      ))
                    ) : (
                      <Alert tone="success">No regression or degradation warnings detected in current comparison.</Alert>
                    )}
                  </div>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>Dataset Quality Comparison</CardTitle>
                  <CardDescription>
                    {data.dataset_comparison.original_version.label} → {data.dataset_comparison.optimized_version.label}
                  </CardDescription>
                </CardHeader>
                <CardContent className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#E5E7E1] text-muted">
                        <th className="pb-2 font-semibold">Indicator</th>
                        <th className="pb-2 font-semibold">Original</th>
                        <th className="pb-2 font-semibold">Optimized / Active</th>
                        <th className="pb-2 font-semibold">Delta</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.dataset_comparison.metrics.map((row: any) => {
                        const good =
                          row.delta === 0 || row.higher_is_better === null
                            ? 'neutral'
                            : row.higher_is_better
                              ? row.delta > 0
                                ? 'good'
                                : 'bad'
                              : row.delta < 0
                                ? 'good'
                                : 'bad';
                        return (
                          <tr key={row.metric} className="border-b border-[#ECEEE9] last:border-0">
                            <td className="py-3 font-bold text-ink">{row.metric}</td>
                            <td className="py-3 text-muted">{row.before}</td>
                            <td className="py-3 font-bold text-ink">{row.after}</td>
                            <td className="py-3">
                              <Badge variant={good === 'good' ? 'primary' : good === 'bad' ? 'danger' : 'default'}>
                                {row.delta > 0 ? `+${row.delta}` : row.delta}
                              </Badge>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </CardContent>
              </Card>

              <div className="grid gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Baseline vs Optimized Model Metrics</CardTitle>
                    <CardDescription>
                      {data.model_comparison.baseline_model
                        ? `Baseline: ${data.model_comparison.baseline_model.model_name}`
                        : 'No baseline trained'}{' '}
                      ·{' '}
                      {data.model_comparison.optimized_model
                        ? `Optimized: ${data.model_comparison.optimized_model.model_name}`
                        : 'No optimized model trained'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="overflow-x-auto">
                    {modelRows.length > 0 ? (
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-[#E5E7E1] text-muted">
                            <th className="pb-2 font-semibold">Metric</th>
                            <th className="pb-2 font-semibold">Baseline</th>
                            <th className="pb-2 font-semibold">Optimized</th>
                            <th className="pb-2 font-semibold">Delta</th>
                          </tr>
                        </thead>
                        <tbody>
                          {modelRows.map((row: any) => {
                            const good =
                              row.delta === null || row.delta === 0
                                ? 'neutral'
                                : row.higher_is_better
                                  ? row.delta > 0
                                    ? 'good'
                                    : 'bad'
                                  : row.delta < 0
                                    ? 'good'
                                    : 'bad';
                            return (
                              <tr key={row.metric} className="border-b border-[#ECEEE9] last:border-0">
                                <td className="py-2.5 font-bold text-ink">{row.metric}</td>
                                <td className="py-2.5 text-muted">{row.before ?? '—'}</td>
                                <td className="py-2.5 font-bold text-ink">{row.after ?? '—'}</td>
                                <td className="py-2.5">
                                  {row.delta !== null ? (
                                    <Badge variant={good === 'good' ? 'primary' : good === 'bad' ? 'danger' : 'default'}>
                                      {row.delta > 0 ? `+${row.delta}` : row.delta}
                                    </Badge>
                                  ) : (
                                    '—'
                                  )}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    ) : (
                      <div className="py-10 text-center text-xs text-muted">
                        <TrendingUp className="mx-auto mb-2 h-6 w-6 text-muted" />
                        Train both a Baseline model and an Optimized Candidate model in ML Diagnostics to unlock side-by-side comparison.
                      </div>
                    )}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Validation & Test Performance Chart</CardTitle>
                    <CardDescription>Visual comparison across shared metrics</CardDescription>
                  </CardHeader>
                  <CardContent className="h-72">
                    {modelChartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={modelChartData} margin={{ top: 10, right: 12, left: -16, bottom: 25 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                          <XAxis dataKey="name" tick={{ fill: '#5C626E', fontSize: 10 }} angle={-16} textAnchor="end" />
                          <YAxis tick={{ fill: '#5C626E', fontSize: 10 }} />
                          <Tooltip
                            contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '11px' }}
                          />
                          <Legend wrapperStyle={{ fontSize: '11px' }} />
                          <Bar isAnimationActive={false} dataKey="Baseline" fill="#94A3B8" radius={[6, 6, 0, 0]} />
                          <Bar isAnimationActive={false} dataKey="Optimized" fill="#111214" radius={[6, 6, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="flex h-full items-center justify-center text-xs text-muted">
                        Model comparison chart appears after training baseline & optimized models.
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>

              {data.fairness_comparison && (
                <Card>
                  <CardHeader>
                    <CardTitle>Fairness Metrics Before vs After ({data.fairness_comparison.sensitive_column})</CardTitle>
                    <CardDescription>Lower Demographic Parity Difference & Equalized Odds Difference indicate smaller group gaps</CardDescription>
                  </CardHeader>
                  <CardContent className="grid gap-4 sm:grid-cols-2">
                    <div className="rounded-2xl border border-[#E5E7E1] bg-canvas p-4 text-xs">
                      <div className="font-medium text-muted">Demographic Parity Difference</div>
                      <div className="mt-1 font-display text-xl font-bold text-ink">
                        {data.fairness_comparison.before.demographic_parity_difference} →{' '}
                        <span className="text-[#4D7C0F]">{data.fairness_comparison.after.demographic_parity_difference}</span>
                      </div>
                    </div>
                    <div className="rounded-2xl border border-[#E5E7E1] bg-canvas p-4 text-xs">
                      <div className="font-medium text-muted">Equalized Odds Difference</div>
                      <div className="mt-1 font-display text-xl font-bold text-ink">
                        {data.fairness_comparison.before.equalized_odds_difference} →{' '}
                        <span className="text-[#4D7C0F]">{data.fairness_comparison.after.equalized_odds_difference}</span>
                      </div>
                    </div>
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
