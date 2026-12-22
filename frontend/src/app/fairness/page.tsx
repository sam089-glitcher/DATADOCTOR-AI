'use client';

import React, { useEffect, useState } from 'react';
import { Play, Scale, ShieldAlert, Users } from 'lucide-react';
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
  Input,
  Label,
  NoDatasetSelected,
  Select,
  StatCard,
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';

export default function FairnessPage() {
  const { activeDataset, refreshDatasets } = useWorkspace();
  const [sensitiveCol, setSensitiveCol] = useState('');
  const [targetCol, setTargetCol] = useState('');
  const [positiveLabel, setPositiveLabel] = useState('');
  const [result, setResult] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (activeDataset) {
      setSensitiveCol(activeDataset.default_sensitive_column || '');
      setTargetCol(activeDataset.default_target_column || '');
      api
        .getLatestFairness(activeDataset.id)
        .then((res) => setResult(res.fairness))
        .catch(() => setResult(null));
    }
  }, [activeDataset]);

  const runFairness = async () => {
    if (!activeDataset || !sensitiveCol) return;
    setBusy(true);
    setError('');
    try {
      const res = await api.runFairnessAnalysis(activeDataset.id, {
        sensitive_column: sensitiveCol,
        target_column: targetCol || undefined,
        positive_label: positiveLabel || undefined,
      });
      setResult(res.fairness);
      await refreshDatasets(activeDataset.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Fairness analysis failed.');
    } finally {
      setBusy(false);
    }
  };

  const columns = (activeDataset?.schema_json || []).map((c: any) => c.name);
  const rep = result?.representation_bias;
  const sampling = result?.sampling_bias;
  const labelBias = result?.label_bias;
  const measurement = result?.measurement_bias;
  const mf = result?.model_fairness;

  return (
    <AppShell
      title="Step 5 · Fairness & Statistical Bias Analysis"
      subtitle="Representation, sampling, label, and measurement bias separated from Fairlearn model disparity metrics"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          <Alert tone="info" title="Analytical Scope & Separation">
            Statistical dataset biases (representation, sampling, label, and measurement) are evaluated separately from ML
            bias/variance (underfitting/overfitting). Protected attributes are never inferred from names or proxy columns.
          </Alert>

          <Card className="p-5">
            <div className="grid gap-4 md:grid-cols-4 md:items-end">
              <div>
                <Label htmlFor="fair-sens">Sensitive Attribute Column</Label>
                <Select id="fair-sens" value={sensitiveCol} onChange={(e) => setSensitiveCol(e.target.value)}>
                  <option value="">Select group column...</option>
                  {columns.map((c: string) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="fair-target">Target Column (optional)</Label>
                <Select id="fair-target" value={targetCol} onChange={(e) => setTargetCol(e.target.value)}>
                  <option value="">None (dataset bias only)</option>
                  {columns.map((c: string) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="fair-pos">Positive Label Override (optional)</Label>
                <Input
                  id="fair-pos"
                  value={positiveLabel}
                  onChange={(e) => setPositiveLabel(e.target.value)}
                  placeholder="Auto (most frequent)"
                />
              </div>
              <Button variant="lime" onClick={runFairness} disabled={!sensitiveCol || busy}>
                <Play className="h-4 w-4" />
                {busy ? 'Auditing...' : 'Run Fairness Audit'}
              </Button>
            </div>
            {error && (
              <Alert tone="danger" className="mt-4">
                {error}
              </Alert>
            )}
          </Card>

          {result?.status === 'completed' && (
            <>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard label="Groups Observed" value={rep.num_groups} sub={`${rep.valid_group_rows} labeled rows`} icon={Users} tone="primary" />
                <StatCard
                  label="Representation Ratio"
                  value={`${rep.representation_ratio}:1`}
                  sub={`${rep.underrepresented_groups.length} underrepresented`}
                  icon={Scale}
                  tone={rep.underrepresented_groups.length ? 'warning' : 'success'}
                />
                <StatCard
                  label="Demographic Parity Diff"
                  value={mf?.status === 'completed' ? mf.demographic_parity_difference : '—'}
                  sub={mf?.status === 'completed' ? `DP Ratio: ${mf.demographic_parity_ratio}` : 'Binary target required'}
                  icon={ShieldAlert}
                  tone={mf?.demographic_parity_difference > 0.1 ? 'warning' : 'success'}
                />
                <StatCard
                  label="Equalized Odds Diff"
                  value={mf?.status === 'completed' ? mf.equalized_odds_difference : '—'}
                  sub={mf?.status === 'completed' ? `TPR Δ ${mf.true_positive_rate_difference} · FPR Δ ${mf.false_positive_rate_difference}` : 'Binary target required'}
                  icon={Scale}
                  tone={mf?.equalized_odds_difference > 0.1 ? 'warning' : 'success'}
                />
              </div>

              <div className="grid gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>A. Representation & B. Sampling Bias</CardTitle>
                    <CardDescription>{sampling?.caveat}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="h-56">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={rep.groups} margin={{ top: 5, right: 10, left: -16, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                          <XAxis dataKey="group" tick={{ fill: '#5C626E', fontSize: 11 }} />
                          <YAxis tick={{ fill: '#5C626E', fontSize: 11 }} unit="%" />
                          <Tooltip
                            contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '11px' }}
                          />
                          <Bar isAnimationActive={false} dataKey="percentage" name="Group Share %" fill="#111214" radius={[6, 6, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="space-y-2">
                      {sampling.signals.map((s: string, i: number) => (
                        <div key={i} className="rounded-2xl border border-[#E5E7E1] bg-canvas p-3 text-xs text-ink">
                          {s}
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>C. Label & D. Measurement Bias Signals</CardTitle>
                    <CardDescription>{measurement?.interpretation}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {labelBias?.status === 'completed' ? (
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-bold text-ink">Group Label Distribution</span>
                          {labelBias.contingency_p_value !== null && labelBias.contingency_p_value !== undefined && (
                            <Badge variant={labelBias.flagged_outcome_disparity ? 'warning' : 'default'}>
                              Chi² p={labelBias.contingency_p_value}
                            </Badge>
                          )}
                        </div>
                        <p className="text-[11px] leading-relaxed text-amber-800">{labelBias.caution}</p>
                        {labelBias.group_label_distributions && (
                          <div className="space-y-1.5">
                            {Object.entries(labelBias.group_label_distributions).map(([grp, info]: any) => (
                              <div key={grp} className="flex items-center justify-between rounded-2xl border border-[#E5E7E1] bg-canvas px-3.5 py-2.5 text-xs">
                                <span className="font-bold text-ink">{grp} (n={info.total})</span>
                                <span className="text-muted">
                                  {Object.entries(info.distribution)
                                    .map(([lbl, pct]) => `${lbl}: ${pct}%`)
                                    .join(' · ')}
                                </span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ) : (
                      <p className="text-xs text-muted">{labelBias?.message}</p>
                    )}

                    <div>
                      <div className="mb-2 text-xs font-bold text-ink">Measurement Missingness Gaps Across Groups (≥5%)</div>
                      {measurement?.missingness_disparities?.length ? (
                        <div className="space-y-1.5">
                          {measurement.missingness_disparities.slice(0, 5).map((m: any) => (
                            <div key={m.feature} className="rounded-2xl border border-[#E5E7E1] bg-canvas px-3.5 py-2.5 text-xs">
                              <div className="flex items-center justify-between">
                                <span className="font-bold text-ink">{m.feature}</span>
                                <Badge variant="warning">Gap {m.max_gap_pct}%</Badge>
                              </div>
                              <div className="mt-1 text-[11px] text-muted">
                                {Object.entries(m.missing_pct_by_group)
                                  .map(([g, p]) => `${g}: ${p}%`)
                                  .join(' · ')}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-muted">No large feature missingness disparities across groups.</p>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>E. Fairlearn Model-Level Fairness Diagnostics</CardTitle>
                  <CardDescription>
                    {mf?.status === 'completed'
                      ? `${mf.evaluation_model} · Positive label: '${mf.positive_label_used}' · Held-out test rows: ${mf.test_sample_count}`
                      : mf?.message}
                  </CardDescription>
                </CardHeader>
                {mf?.status === 'completed' && (
                  <CardContent className="space-y-5">
                    {mf.small_sample_warnings?.length > 0 && (
                      <Alert tone="warning" title="Small Subgroup Sample Size Warning">
                        {mf.small_sample_warnings.join(' ')}
                      </Alert>
                    )}

                    <div className="grid gap-6 lg:grid-cols-2">
                      <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={mf.by_group} margin={{ top: 10, right: 10, left: -16, bottom: 5 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
                            <XAxis dataKey="group" tick={{ fill: '#5C626E', fontSize: 11 }} />
                            <YAxis domain={[0, 1]} tick={{ fill: '#5C626E', fontSize: 11 }} />
                            <Tooltip
                              contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '11px' }}
                            />
                            <Legend wrapperStyle={{ fontSize: '11px' }} />
                            <Bar isAnimationActive={false} dataKey="selection_rate" name="Selection Rate" fill="#111214" radius={[6, 6, 0, 0]} />
                            <Bar isAnimationActive={false} dataKey="true_positive_rate" name="TPR" fill="#84CC16" radius={[6, 6, 0, 0]} />
                            <Bar isAnimationActive={false} dataKey="false_positive_rate" name="FPR" fill="#F59E0B" radius={[6, 6, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>

                      <div className="overflow-x-auto">
                        <table className="w-full text-left text-xs">
                          <thead>
                            <tr className="border-b border-[#E5E7E1] text-muted">
                              <th className="pb-2 font-semibold">Group</th>
                              <th className="pb-2 font-semibold">n (test)</th>
                              <th className="pb-2 font-semibold">Sel. Rate</th>
                              <th className="pb-2 font-semibold">TPR</th>
                              <th className="pb-2 font-semibold">FPR</th>
                              <th className="pb-2 font-semibold">Accuracy</th>
                            </tr>
                          </thead>
                          <tbody>
                            {mf.by_group.map((g: any) => (
                              <tr key={g.group} className="border-b border-[#ECEEE9] last:border-0">
                                <td className="py-2.5 font-bold text-ink">
                                  {g.group} {g.small_sample_warning && <Badge variant="warning">Small n</Badge>}
                                </td>
                                <td className="py-2.5 text-ink">{g.test_count}</td>
                                <td className="py-2.5 font-semibold text-ink">{g.selection_rate ?? '—'}</td>
                                <td className="py-2.5 font-semibold text-emerald-700">{g.true_positive_rate ?? '—'}</td>
                                <td className="py-2.5 font-semibold text-amber-700">{g.false_positive_rate ?? '—'}</td>
                                <td className="py-2.5 text-ink">{g.accuracy ?? '—'}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    <div className="rounded-2xl bg-obsidian p-5 text-white">
                      <div className="mb-2 font-display text-xs font-bold text-limeAccent">Metric Limitations & Actionable Guidance</div>
                      <ul className="space-y-1.5 text-xs text-slate-300">
                        {mf.limitations.map((l: string, i: number) => (
                          <li key={i}>• {l}</li>
                        ))}
                        {(result.recommendations || []).map((r: string, i: number) => (
                          <li key={`rec-${i}`} className="font-semibold text-limeAccent">
                            → {r}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </CardContent>
                )}
              </Card>
            </>
          )}
        </div>
      )}
    </AppShell>
  );
}
