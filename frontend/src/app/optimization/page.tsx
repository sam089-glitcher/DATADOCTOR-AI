'use client';
import { ReviewConfirmation } from '@/components/GettingStarted';

import React, { useEffect, useState } from 'react';
import { CheckCircle2, Eye, History, Plus, RotateCcw, Sparkles, Trash2, Wand2 } from 'lucide-react';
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
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';
import { formatDate } from '@/lib/utils';

const STEP_CATALOG: Record<string, { label: string; methods: { id: string; name: string }[] }> = {
  deduplication: {
    label: 'Deduplication',
    methods: [{ id: 'remove_exact_duplicates', name: 'Remove Exact Duplicate Rows' }],
  },
  missing_data: {
    label: 'Missing Data',
    methods: [
      { id: 'median_imputation', name: 'Median Imputation (Numeric)' },
      { id: 'mean_imputation', name: 'Mean Imputation (Numeric)' },
      { id: 'mode_imputation', name: 'Mode / Most Frequent Imputation' },
      { id: 'constant_imputation', name: 'Constant Value Imputation' },
      { id: 'missingness_indicators', name: 'Add Missingness Indicators' },
    ],
  },
  outliers: {
    label: 'Outliers',
    methods: [
      { id: 'winsorization', name: 'Winsorization (1%–99% Clipping)' },
      { id: 'iqr_capping', name: 'IQR 1.5× Capping' },
      { id: 'robust_scaling', name: 'RobustScaler' },
    ],
  },
  feature_processing: {
    label: 'Feature Processing',
    methods: [
      { id: 'standard_scaler', name: 'StandardScaler' },
      { id: 'minmax_scaler', name: 'MinMaxScaler' },
      { id: 'one_hot_encoder', name: 'OneHotEncoder' },
      { id: 'ordinal_encoder', name: 'OrdinalEncoder' },
      { id: 'variance_threshold', name: 'VarianceThreshold (Drop Constant)' },
      { id: 'feature_selection', name: 'SelectKBest Feature Selection' },
      { id: 'pca', name: 'PCA Dimensionality Reduction' },
    ],
  },
  imbalance: {
    label: 'Imbalance (Train Pipeline Only)',
    methods: [
      { id: 'class_weight', name: 'Class Weights (balanced)' },
      { id: 'smote', name: 'SMOTE (Train folds only)' },
      { id: 'smotenc', name: 'SMOTENC (Mixed Cat+Num, Train folds)' },
      { id: 'adasyn', name: 'ADASYN (Train folds only)' },
      { id: 'random_oversampling', name: 'Random Oversampling (Train folds)' },
      { id: 'random_undersampling', name: 'Random Undersampling (Train folds)' },
    ],
  },
};

export default function OptimizationPage() {
  const { activeDataset, refreshDatasets } = useWorkspace();
  const [strategyName, setStrategyName] = useState('Custom Pipeline');
  const [targetCol, setTargetCol] = useState('');
  const [advice, setAdvice] = useState<any[]>();
  const [steps, setSteps] = useState<any[]>([]);
  const [newCategory, setNewCategory] = useState('missing_data');
  const [newMethod, setNewMethod] = useState('median_imputation');
  const [preview, setPreview] = useState<any | null>(null);
  const [history, setHistory] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    setPreview(null);
  }, [steps, strategyName, targetCol, activeDataset?.active_version_id]);

  const loadHistory = async (id: string) => {
    try {
      const h = await api.getOptimizationHistory(id);
      setHistory(h);
    } catch {
      setHistory(null);
    }
  };

  useEffect(() => {
    if (activeDataset) {
      setTargetCol(activeDataset.default_target_column || '');
      setPreview(null);
      setAdvice(undefined);
      setSteps([]);
      loadHistory(activeDataset.id);
    }
  }, [activeDataset]);

  const loadRecommended = async () => {
    if (!activeDataset) return;
    setError('');
    setBusy(true);
    try {
      const res = await api.getOptimizationRecommendations(activeDataset.id, targetCol);
      setAdvice(res.prescriptions);
      setSteps(
        (res.recommended_steps || []).map((s: any) => ({
          category: s.category,
          method: s.method,
          target_columns: s.target_columns || [],
          parameters: s.parameters || {},
          reason: s.reason,
        }))
      );
      setStrategyName('Recommended Pipeline');
      setMessage(`Loaded ${res.recommended_steps?.length || 0} recommended transformation steps.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load recommendations.');
    } finally {
      setBusy(false);
    }
  };

  const addStep = () => {
    setSteps((prev) => [
      ...prev,
      { category: newCategory, method: newMethod, target_columns: [], parameters: {} },
    ]);
  };

  const runPreview = async () => {
    if (!activeDataset) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const res = await api.previewOptimization(activeDataset.id, {
        strategy_name: strategyName,
        target_column: targetCol || null,
        steps,
        accept_recommended: steps.length === 0,
      });
      setPreview(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Preview failed.');
    } finally {
      setBusy(false);
    }
  };

  const applySteps = async () => {
    if (!activeDataset) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const res = await api.applyOptimization(activeDataset.id, {
        preview_token: preview?.preview_token,
        strategy_name: strategyName,
        target_column: targetCol || null,
        steps,
        accept_recommended: steps.length === 0,
      });
      setMessage(`Created version "${res.active_version.label}". Original dataset remains preserved.`);
      setPreview(null);
      await refreshDatasets(activeDataset.id);
      await loadHistory(activeDataset.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Applying optimization failed.');
    } finally {
      setBusy(false);
    }
  };

  const rollbackTo = async (versionId: string) => {
    if (!activeDataset || !confirm('Switch the active version? All saved versions will remain available.')) return;
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const res = await api.rollbackOptimization(activeDataset.id, versionId);
      setMessage(`Rolled back active version to "${res.active_version_label}".`);
      await refreshDatasets(activeDataset.id);
      await loadHistory(activeDataset.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Rollback failed.');
    } finally {
      setBusy(false);
    }
  };

  const columns = (activeDataset?.schema_json || []).map((c: any) => c.name);

  return (
    <AppShell
      title="Step 7 · Automatic Optimization Studio"
      subtitle="Build, preview, apply, and roll back scikit-learn & imbalanced-learn pipelines"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          <Alert tone="info" title="Preview before saving">
            Saving creates a separate version. Check rare values before clipping them. For independent evaluation, train on the original and fit preprocessing inside each fold.
          </Alert>

          {advice && <Card className="space-y-3 p-5 text-sm">
            <h2 className="text-lg font-bold">Smart Prescriptions · {advice.length} findings</h2>
            <p>Counts describe the source version. Review-only findings may require a source correction. Preview measures the selected steps together.</p>
            <div className="max-h-80 overflow-y-auto">{advice.map((a,i)=><details key={i} className="break-words border-t py-3">
              <summary className="cursor-pointer font-semibold">{a.severity.toUpperCase()} · {a.issue} · {a.affected_records} records · {a.columns.slice(0,3).join(', ')}</summary>
              <div className="mt-2 space-y-1 text-sm"><p>{a.explanation} {a.evidence}</p>
                <p><b>Columns</b> · {a.columns.join(', ')}</p>
                <p><b>Recommendation</b> · {a.recommendation}</p>
                <p><b>Alternative</b> · {a.alternative}</p>
                <p><b>Trade-off</b> · {a.side_effect}</p>
                <p><b>Evidence limits</b> · {a.limitation}</p>
                {a.expected && <p><b>Expected change</b> · {a.expected}</p>}
              </div>
            </details>)}</div>
            <ReviewConfirmation/>
          </Card>}
          <div className="grid gap-6 lg:grid-cols-[1.15fr_0.85fr]">
            <Card>
              <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle>Pipeline Transformation Builder</CardTitle>
                  <CardDescription>Load Smart Prescriptions to review the evidence, then preview the proposed steps.</CardDescription>
                </div>
                <Button size="sm" variant="lime" onClick={loadRecommended} disabled={busy}>
                  <Sparkles className="h-3.5 w-3.5" />
                  Load Recommended
                </Button>
              </CardHeader>
              <CardContent className="space-y-5">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <Label htmlFor="opt-name">Pipeline Strategy Label</Label>
                    <Input id="opt-name" value={strategyName} onChange={(e) => setStrategyName(e.target.value)} />
                  </div>
                  <div>
                    <Label htmlFor="opt-target">Target Column (excluded from feature transforms)</Label>
                    <Select id="opt-target" value={targetCol} disabled={busy} onChange={(e) => {setTargetCol(e.target.value); setAdvice(undefined); setSteps([]);}}>
                      <option value="">{activeDataset.default_target_column ? 'Use dataset default' : 'Unsupervised (no target)'}</option>
                      {columns.map((c: string) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </Select>
                  </div>
                </div>

                <div className="grid gap-3 rounded-2xl border border-[#E5E7E1] bg-canvas p-3.5 sm:grid-cols-[1fr_1.3fr_auto] sm:items-end">
                  <div>
                    <Label>Category</Label>
                    <Select
                      aria-label="Transformation category" value={newCategory}
                      onChange={(e) => {
                        const cat = e.target.value;
                        setNewCategory(cat);
                        setNewMethod(STEP_CATALOG[cat].methods[0].id);
                      }}
                    >
                      {Object.entries(STEP_CATALOG).map(([k, v]) => (
                        <option key={k} value={k}>
                          {v.label}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <Label>Transformation Method</Label>
                    <Select aria-label="Transformation method" value={newMethod} onChange={(e) => setNewMethod(e.target.value)}>
                      {STEP_CATALOG[newCategory].methods.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.name}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <Button type="button" variant="outline" onClick={addStep}>
                    <Plus className="h-4 w-4" /> Add Step
                  </Button>
                </div>

                <div className="space-y-2">
                  {steps.length === 0 ? (
                    <p className="rounded-2xl border border-dashed border-[#CFD3CA] p-4 text-center text-xs text-muted">
                      No custom steps added yet. Click &ldquo;Load Recommended&rdquo; or add steps above.
                    </p>
                  ) : (
                    steps.map((s, idx) => (
                      <div key={idx} className="flex items-start justify-between gap-3 rounded-2xl border border-[#E5E7E1] bg-canvas px-4 py-3 text-xs">
                        <div>
                          <div className="flex items-center gap-2">
                            <Badge variant="obsidian">#{idx + 1}</Badge>
                            <span className="font-bold text-ink">{s.method}</span>
                            <span className="text-muted">({s.category})</span>
                          </div>
                          {s.target_columns?.length > 0 && (
                            <p className="mt-1 text-[11px] text-muted">Columns: {s.target_columns.join(', ')}</p>
                          )}
                          {s.reason && <p className="mt-0.5 text-[11px] font-medium text-[#4D7C0F]">{s.reason}</p>}
                        </div>
                        <button
                          type="button"
                          onClick={() => setSteps((prev) => prev.filter((_, i) => i !== idx))}
                          className="rounded-full p-1.5 text-muted hover:bg-white hover:text-red-600"
                          aria-label="Remove step"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    ))
                  )}
                </div>

                {error && <Alert tone="danger">{error}</Alert>}
                {message && <Alert tone="success">{message}</Alert>}

                <div className="flex flex-wrap gap-3">
                  <Button variant="outline" onClick={runPreview} disabled={busy}>
                    <Eye className="h-4 w-4" />
                    Preview Impact
                  </Button>
                  <Button variant="primary" onClick={applySteps} disabled={busy || !preview?.preview_token || preview.dataset_id !== activeDataset.id}>
                    <Wand2 className="h-4 w-4 text-limeAccent" />
                    Apply Optimization & Save Version
                  </Button>
                </div>
              </CardContent>
            </Card>

            <div className="space-y-6">
              {preview && (
                <Card className="border-obsidian">
                  <CardHeader>
                    <CardTitle>Dry-Run Optimization Preview</CardTitle>
                    <CardDescription>{preview.pipeline_summary?.leakage_guard}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-3 text-xs">
                      {[
                        ['Rows', preview.before_summary.rows, preview.after_summary.rows],
                        ['Columns', preview.before_summary.columns_count, preview.after_summary.columns_count],
                        ['Missing Cells', preview.before_summary.missing_cells, preview.after_summary.missing_cells],
                        ['Duplicates', preview.before_summary.duplicate_rows, preview.after_summary.duplicate_rows],
                        ['Health Score', preview.before_summary.health_score, preview.after_summary.health_score],
                        ['IQR Outliers', preview.before_summary.total_iqr_outliers, preview.after_summary.total_iqr_outliers],
                      ].map(([lbl, b, a]) => (
                        <div key={String(lbl)} className="rounded-2xl border border-[#E5E7E1] bg-canvas p-3">
                          <div className="text-[11px] font-medium text-muted">{lbl}</div>
                          <div className="mt-1 font-bold text-ink">
                            {b} → <span className="text-[#4D7C0F]">{a}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                    {preview.warnings?.map((w: string, i: number) => (
                      <Alert key={i} tone="warning">
                        {w}
                      </Alert>
                    ))}
                  </CardContent>
                </Card>
              )}

              <Card>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <History className="h-4 w-4 text-ink" />
                    <CardTitle>Version & Optimization History</CardTitle>
                  </div>
                  <CardDescription>Reset or roll back safely to any dataset version</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  {(history?.versions || []).map((v: any) => {
                    const isActive = v.id === history.active_version_id;
                    return (
                      <div key={v.id} className="flex items-center justify-between gap-3 rounded-2xl border border-[#E5E7E1] bg-canvas px-4 py-3 text-xs">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-bold text-ink">{v.label}</span>
                            {isActive && (
                              <Badge variant="primary">
                                <CheckCircle2 className="h-3 w-3" /> Active
                              </Badge>
                            )}
                            {v.is_original && <Badge>Original</Badge>}
                          </div>
                          <div className="mt-0.5 text-[11px] text-muted">
                            {v.row_count} rows × {v.column_count} cols · {formatDate(v.created_at)}
                          </div>
                        </div>
                        {!isActive && (
                          <Button size="sm" variant="outline" onClick={() => rollbackTo(v.id)} disabled={busy}>
                            <RotateCcw className="h-3.5 w-3.5" />
                            Rollback
                          </Button>
                        )}
                      </div>
                    );
                  })}

                  {(history?.runs || []).length > 0 && (
                    <div className="pt-2">
                      <h4 className="mb-2 text-xs font-bold text-ink">Recorded Transformation Runs</h4>
                      <div className="space-y-2">
                        {history.runs.map((r: any) => (
                          <div key={r.id} className="rounded-2xl border border-[#E5E7E1] bg-white p-3 text-[11px]">
                            <div className="flex items-center justify-between">
                              <span className="font-bold text-ink">{r.strategy_name}</span>
                              <Badge variant={r.is_rolled_back ? 'warning' : 'obsidian'}>
                                {r.is_rolled_back ? 'Rolled back' : 'Applied'}
                              </Badge>
                            </div>
                            <div className="mt-1 text-muted">
                              Steps: {r.transformations.map((t: any) => t.method).join(' → ')}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
