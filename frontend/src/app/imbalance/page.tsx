'use client';

import React, { useEffect, useState } from 'react';
import { BarChart3, Play, ShieldAlert } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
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
  Label,
  NoDatasetSelected,
  Select,
  StatCard,
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';

const PIE_COLORS = ['#111214', '#84CC16', '#F59E0B', '#EF4444', '#0EA5E9', '#64748B'];
const ALL_METHODS = [
  { id: 'class_weight', label: 'Class Weights (balanced)' },
  { id: 'random_oversampling', label: 'Random Oversampling' },
  { id: 'random_undersampling', label: 'Random Undersampling' },
  { id: 'smote', label: 'SMOTE' },
  { id: 'smotenc', label: 'SMOTENC (Mixed Cat+Num)' },
  { id: 'adasyn', label: 'ADASYN' },
];

export default function ImbalancePage() {
  const { activeDataset, refreshDatasets } = useWorkspace();
  const [target, setTarget] = useState('');
  const [compareResampling, setCompareResampling] = useState(true);
  const [selectedMethods, setSelectedMethods] = useState<string[]>(['class_weight', 'random_oversampling', 'smote', 'smotenc']);
  const [selectedChartMethod, setSelectedChartMethod] = useState('smote');
  const [result, setResult] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (activeDataset) {
      setTarget(activeDataset.default_target_column || '');
      api
        .getLatestImbalance(activeDataset.id)
        .then((res) => setResult(res.imbalance))
        .catch(() => setResult(null));
    }
  }, [activeDataset]);

  const toggleMethod = (id: string) => {
    setSelectedMethods((prev) => (prev.includes(id) ? prev.filter((m) => m !== id) : [...prev, id]));
  };

  const runAnalysis = async () => {
    if (!activeDataset || !target) return;
    setBusy(true);
    setError('');
    try {
      const res = await api.runImbalanceAnalysis(activeDataset.id, {
        target_column: target,
        compare_resampling: compareResampling,
        resampling_methods: selectedMethods,
      });
      setResult(res.imbalance);
      await refreshDatasets(activeDataset.id);
      const firstComp = res.imbalance?.resampling_comparison?.find(
        (c: any) => c.status === 'completed' && c.method !== 'baseline' && c.method !== 'class_weight'
      );
      if (firstComp) setSelectedChartMethod(firstComp.method);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Imbalance analysis failed.');
    } finally {
      setBusy(false);
    }
  };

  const columns = (activeDataset?.schema_json || []).map((c: any) => c.name);
  const activeComp = (result?.resampling_comparison || []).find(
    (c: any) => c.method === selectedChartMethod && c.status === 'completed'
  );
  const beforeAfterData = activeComp
    ? Object.keys(activeComp.fold1_train_before || {}).map((lbl) => ({
        class: lbl,
        'Train Before': activeComp.fold1_train_before[lbl] ?? 0,
        'Train After (Resampled)': activeComp.fold1_train_after[lbl] ?? 0,
        'Validation (Untouched)': activeComp.fold1_validation_untouched[lbl] ?? 0,
      }))
    : [];

  return (
    <AppShell
      title="Step 4 · Class Imbalance Analysis"
      subtitle="See target class balance and compare resampling inside training folds without leakage"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          <Card className="p-5">
            <div className="grid gap-4 md:grid-cols-[1fr_auto] md:items-end">
              <div className="space-y-3">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <Label htmlFor="imb-target">Target Column</Label>
                    <Select id="imb-target" value={target} onChange={(e) => setTarget(e.target.value)}>
                      <option value="">Select classification target...</option>
                      {columns.map((c: string) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div className="flex items-end pb-2.5">
                    <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-ink">
                      <input
                        type="checkbox"
                        checked={compareResampling}
                        onChange={(e) => setCompareResampling(e.target.checked)}
                        className="h-4 w-4 rounded border-[#CFD3CA] text-obsidian accent-obsidian"
                      />
                      Benchmark resampling inside stratified CV training folds
                    </label>
                  </div>
                </div>
                {compareResampling && (
                  <div className="flex flex-wrap gap-2">
                    {ALL_METHODS.map((m) => {
                      const active = selectedMethods.includes(m.id);
                      return (
                        <button
                          key={m.id}
                          type="button"
                          onClick={() => toggleMethod(m.id)}
                          className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${
                            active
                              ? 'border-obsidian bg-obsidian text-limeAccent'
                              : 'border-[#D8DBD2] bg-canvas text-muted hover:border-obsidian/40 hover:text-ink'
                          }`}
                        >
                          {m.label}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
              <Button variant="lime" onClick={runAnalysis} disabled={!target || busy}>
                <Play className="h-4 w-4" />
                {busy ? 'Analyzing & Benchmarking...' : 'Run Imbalance Analysis'}
              </Button>
            </div>
            {error && (
              <Alert tone="danger" className="mt-4">
                {error}
              </Alert>
            )}
          </Card>

          {result?.status === 'not_applicable' && (
            <Alert tone="warning" title="Imbalance Analysis Not Applicable">
              {result.message || result.recommendations?.[0]}
            </Alert>
          )}

          {result?.classes && result.status === 'completed' && (
            <>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard
                  label="Task Classification"
                  value={result.classification_type.toUpperCase()}
                  sub={`${result.num_classes} classes · ${result.total_labeled_rows} labeled rows`}
                  icon={BarChart3}
                  tone="primary"
                />
                <StatCard
                  label="Imbalance Ratio"
                  value={`${result.ratio}:1`}
                  sub={`Severity: ${result.severity}`}
                  icon={ShieldAlert}
                  tone={result.is_imbalanced ? 'warning' : 'success'}
                />
                <StatCard
                  label="Majority Class"
                  value={result.majority_class.label}
                  sub={`${result.majority_class.count} rows (${result.majority_class.percentage}%)`}
                  icon={BarChart3}
                  tone="primary"
                />
                <StatCard
                  label="Minority Class"
                  value={result.minority_class.label}
                  sub={`${result.minority_class.count} rows (${result.minority_class.percentage}%)`}
                  icon={ShieldAlert}
                  tone={result.rare_classes?.length ? 'danger' : 'warning'}
                />
              </div>

              <div className="grid gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Class Distribution</CardTitle>
                    <CardDescription>
                      {result.rare_classes?.length
                        ? `Rare classes (<5% or <10 samples): ${result.rare_classes.join(', ')}`
                        : 'Observed class counts and percentages'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-col items-center gap-4 sm:flex-row">
                    <div className="h-56 w-full sm:w-1/2">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie isAnimationActive={false} data={result.classes} dataKey="count" nameKey="label" innerRadius={48} outerRadius={80} paddingAngle={3}>
                            {result.classes.map((_: any, i: number) => (
                              <Cell aria-label={String(result.classes[i].label) + " · " + result.classes[i].count} key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                            ))}
                          </Pie>
                          <Tooltip
                            contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '12px' }}
                          />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="w-full flex-1 space-y-2">
                      {result.classes.map((c: any, idx: number) => (
                        <div key={c.label} className="flex items-center justify-between rounded-2xl border border-[#E5E7E1] bg-canvas px-3.5 py-2.5 text-xs">
                          <div className="flex items-center gap-2">
                            <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }} />
                            <span className="font-bold text-ink">{c.label}</span>
                            {c.is_rare && <Badge variant="danger">Rare</Badge>}
                          </div>
                          <span className="font-semibold text-ink">
                            {c.count} ({c.percentage}%)
                          </span>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Method Recommendations</CardTitle>
                    <CardDescription>{result.methodology_note}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {result.recommendations.map((rec: string, i: number) => (
                      <div key={i} className="rounded-2xl border border-[#E5E7E1] bg-canvas p-3 text-xs leading-relaxed text-ink">
                        {rec}
                      </div>
                    ))}
                    <div className="pt-1">
                      <div className="mb-2 text-xs font-bold text-ink">Supported Methods Suitability</div>
                      <div className="grid gap-2 sm:grid-cols-2">
                        {(result.supported_methods || []).map((m: any) => (
                          <div key={m.id} className="rounded-2xl border border-[#E5E7E1] bg-white p-3 text-[11px]">
                            <div className="flex flex-wrap items-center justify-between gap-1">
                              <span className="font-bold text-ink">{m.name}</span>
                              {m.recommended && <Badge variant="primary">Recommended</Badge>}
                            </div>
                            <p className="mt-1 text-muted">{m.note}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              {result.resampling_comparison?.length > 0 && (
                <div className="grid gap-6 lg:grid-cols-2">
                  <Card>
                    <CardHeader className="flex flex-row flex-wrap items-center justify-between">
                      <div>
                        <CardTitle>Before vs After Class Counts (Fold 1 Training Split)</CardTitle>
                        <CardDescription>Validation fold remains untouched to prevent leakage</CardDescription>
                      </div>
                      <Select
                        aria-label="Resampling chart method" value={selectedChartMethod}
                        onChange={(e) => setSelectedChartMethod(e.target.value)}
                        className="h-9 w-44 text-xs"
                      >
                        {result.resampling_comparison
                          .filter((c: any) => c.status === 'completed')
                          .map((c: any) => (
                            <option key={c.method} value={c.method}>
                              {c.method}
                            </option>
                          ))}
                      </Select>
                    </CardHeader>
                    <CardContent className="h-72">
                      {beforeAfterData.length > 0 ? (
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={beforeAfterData} margin={{ top: 10, right: 10, left: -16, bottom: 10 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                            <XAxis dataKey="class" tick={{ fill: '#5C626E', fontSize: 11 }} />
                            <YAxis tick={{ fill: '#5C626E', fontSize: 11 }} />
                            <Tooltip
                              contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '11px' }}
                            />
                            <Legend wrapperStyle={{ fontSize: '11px' }} />
                            <Bar isAnimationActive={false} dataKey="Train Before" fill="#94A3B8" radius={[6, 6, 0, 0]} />
                            <Bar isAnimationActive={false} dataKey="Train After (Resampled)" fill="#111214" radius={[6, 6, 0, 0]} />
                            <Bar isAnimationActive={false} dataKey="Validation (Untouched)" fill="#84CC16" radius={[6, 6, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      ) : (
                        <p className="py-12 text-center text-xs text-muted">Select a completed method to visualize fold distribution.</p>
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle>Stratified CV Validation Performance</CardTitle>
                      <CardDescription>Evaluated on unmodified validation folds only</CardDescription>
                    </CardHeader>
                    <CardContent className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="border-b border-[#E5E7E1] text-muted">
                            <th className="pb-2 font-semibold">Method</th>
                            <th className="pb-2 font-semibold">Macro-F1</th>
                            <th className="pb-2 font-semibold">Balanced Acc</th>
                            <th className="pb-2 font-semibold">Precision</th>
                            <th className="pb-2 font-semibold">Recall</th>
                          </tr>
                        </thead>
                        <tbody>
                          {result.resampling_comparison.map((row: any) => (
                            <tr key={row.method} className="border-b border-[#ECEEE9] last:border-0">
                              <td className="py-2.5 font-bold text-ink">{row.method}</td>
                              {row.status === 'completed' ? (
                                <>
                                  <td className="py-2.5 font-bold text-ink">
                                    {row.macro_f1} <span className="text-[10px] font-normal text-muted">±{row.macro_f1_std}</span>
                                  </td>
                                  <td className="py-2.5 text-ink">{row.balanced_accuracy}</td>
                                  <td className="py-2.5 text-ink">{row.macro_precision}</td>
                                  <td className="py-2.5 text-ink">{row.macro_recall}</td>
                                </>
                              ) : (
                                <td colSpan={4} className="py-2.5 text-amber-700">
                                  Unavailable: {row.reason}
                                </td>
                              )}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </CardContent>
                  </Card>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </AppShell>
  );
}
