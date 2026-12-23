'use client';

import React, { useEffect, useState } from 'react';
import { Activity, BrainCircuit, CheckCircle2, Play, RefreshCw } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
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
import { api, apiFetch } from '@/lib/api';

const CLF_MODELS = [
  { id: 'logistic_regression', label: 'Logistic Regression' },
  { id: 'decision_tree', label: 'Decision Tree' },
  { id: 'random_forest', label: 'Random Forest' },
  { id: 'gradient_boosting', label: 'Gradient Boosting' },
  { id: 'xgboost', label: 'XGBoost' },
];

const REG_MODELS = [
  { id: 'linear_regression', label: 'Linear Regression' },
  { id: 'ridge', label: 'Ridge' },
  { id: 'lasso', label: 'Lasso' },
  { id: 'decision_tree_regressor', label: 'Decision Tree Reg.' },
  { id: 'random_forest_regressor', label: 'Random Forest Reg.' },
  { id: 'gradient_boosting_regressor', label: 'Gradient Boosting Reg.' },
];

export default function DiagnosticsPage() {
  const { activeDataset, refreshDatasets } = useWorkspace();
  const [target, setTarget] = useState('');
  const [taskType, setTaskType] = useState<'auto' | 'classification' | 'regression'>('auto');
  const [imbalanceMethod, setImbalanceMethod] = useState('none');
  const [tuneHyperparams, setTuneHyperparams] = useState(false);
  const [role, setRole] = useState<'baseline' | 'optimized'>('baseline');
  const [strategy, setStrategy] = useState('random');
  const [splitColumn, setSplitColumn] = useState('');
  const [cvFolds, setCvFolds] = useState(5);
  const [selectedModels, setSelectedModels] = useState<string[]>([]);

  const [experiments, setExperiments] = useState<any[]>([]);
  const [activeExpId, setActiveExpId] = useState<string>('');
  const [jobState, setJobState] = useState<any | null>(null);
  const [error, setError] = useState('');

  const loadDiagnostics = async (datasetId: string) => {
    try {
      const res = await api.getDiagnostics(datasetId);
      const exps = res.experiments || [];
      setExperiments(exps);
      if (exps.length > 0) {
        setActiveExpId((prev) => (exps.some((e: any) => e.id === prev) ? prev : exps[0].id));
      } else {
        setActiveExpId('');
      }
    } catch {
      setError("Could not load saved diagnostics. Refresh the page to retry.");
      setExperiments([]);
    }
  };

  useEffect(() => {
    if (activeDataset) {
      setSplitColumn('');
      setStrategy('random');
      setTarget(activeDataset.default_target_column || '');
      setTaskType((activeDataset.default_task_type as any) || 'auto');
      loadDiagnostics(activeDataset.id);
    }
  }, [activeDataset]);

  useEffect(() => {
    if (!jobState || !['pending', 'running'].includes(jobState.status)) return;
    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const st = await api.getJobStatus(jobState.job_id || jobState.id);
        if (cancelled) return;
        setJobState((prev: any) => ({ ...prev, ...st }));
        if (st.status === 'completed' && activeDataset) {
          clearTimeout(timer);
          await loadDiagnostics(activeDataset.id);
          await refreshDatasets(activeDataset.id);
        } else if (st.status === 'cancelled') {
          clearTimeout(timer);
          setError('Training cancelled. No new experiment was saved.');
        } else if (st.status === 'failed') {
          clearTimeout(timer);
          setError(st.error_message || 'Background model training failed.');
        }
      } catch {
        setError("Could not refresh training status. Reload to check saved experiments.");
        clearTimeout(timer);
      }
    }, 800);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [jobState, activeDataset, refreshDatasets]);

  const startTraining = async () => {
    if (!activeDataset || !target) return;
    setError('');
    try {
      const payload = {
        target_column: target,
        task_type: taskType,
        version_id: activeDataset.active_version_id,
        models: selectedModels,
        imbalance_method: imbalanceMethod,
        hyperparameter_tuning: tuneHyperparams,
        experiment_role: role,
        cv_folds: cvFolds,
        split_strategy: strategy,
        split_column: strategy === 'random' ? null : splitColumn,
        run_async: true,
      };
      const res =
        role === 'baseline' && selectedModels.length === 0 && !tuneHyperparams && imbalanceMethod === 'none'
          ? await api.trainBaseline(activeDataset.id, payload)
          : await api.trainModels(activeDataset.id, payload);
      setJobState({ ...res, job_id: res.job_id });
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to start ML training job.');
    }
  };

  const columns = (activeDataset?.schema_json || []).map((c: any) => c.name);
  const modelCatalog = taskType === 'regression' ? REG_MODELS : CLF_MODELS;
  const activeExp = experiments.find((e) => e.id === activeExpId) || experiments[0];

  const diagTone =
    activeExp?.diagnosis === 'balanced_fit'
      ? 'success'
      : activeExp?.diagnosis === 'high_bias' || activeExp?.diagnosis === 'high_variance'
        ? 'warning'
        : 'danger';

  return (
    <AppShell
      title="Step 6 · ML Bias & Variance Diagnostics"
      subtitle="Train real scikit-learn & XGBoost models to measure underfitting, overfitting, CV stability, and SHAP importance"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          {activeDataset.versions?.some((v: any) => v.id === activeDataset.active_version_id && !v.is_original) && (
            <Alert tone="warning">This version may include transformations fitted before cross-validation. Treat these scores as exploratory. Use the original version for independent evaluation.</Alert>
          )}
          <Card className="p-5">
            <div className="grid gap-4 md:grid-cols-5">
              <div>
                <Label htmlFor="diag-target">Target Column</Label>
                <Select id="diag-target" value={target} onChange={(e) => { setTarget(e.target.value); if (e.target.value === splitColumn) setSplitColumn(""); }}>
                  <option value="">Select target...</option>
                  {columns.map((c: string) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="diag-task">Task Type</Label>
                <Select
                  id="diag-task"
                  value={taskType}
                  onChange={(e) => {
                    setTaskType(e.target.value as any);
                    setSelectedModels([]);
                  }}
                >
                  <option value="auto">Auto Detect</option>
                  <option value="classification">Classification</option>
                  <option value="regression">Regression</option>
                </Select>
              </div>
              <div>
                <Label htmlFor="diag-imb">Train-Fold Imbalance</Label>
                <Select id="diag-imb" value={imbalanceMethod} onChange={(e) => setImbalanceMethod(e.target.value)} disabled={taskType === 'regression'}>
                  <option value="none">None (Standard)</option>
                  <option value="class_weight">Class Weights</option>
                  <option value="smote">SMOTE (Train folds)</option>
                  <option value="smotenc">SMOTENC (Train folds)</option>
                  <option value="random_oversampling">Random Oversampling</option>
                  <option value="random_undersampling">Random Undersampling</option>
                  <option value="adasyn">ADASYN</option>
                </Select>
              </div>
              <div>
                <Label htmlFor="diag-role">Experiment Role</Label>
                <Select id="diag-role" value={role} onChange={(e) => setRole(e.target.value as any)}>
                  <option value="baseline">Baseline</option>
                  <option value="optimized">Optimized Candidate</option>
                </Select>
              </div>
              <div>
                <Label htmlFor="diag-folds">CV Folds</Label>
                <Select id="diag-folds" value={cvFolds} onChange={(e) => setCvFolds(Number(e.target.value))}>
                  <option value={3}>3-Fold CV</option>
                  <option value={5}>5-Fold CV</option>
                </Select>
              </div>
            </div>

            <div className="mt-4 grid items-end gap-4 sm:grid-cols-3">
              <div>
                <Label htmlFor="diag-strategy">Evaluation split</Label>
                <Select id="diag-strategy" value={strategy} onChange={e => { setStrategy(e.target.value); setSplitColumn(''); }}>
                  <option value="random">Random rows</option>
                  <option value="time">Chronological</option>
                  <option value="group">Separate groups</option>
                </Select>
              </div>
              {strategy !== 'random' && <>
                <div>
                  <Label htmlFor="diag-key">{strategy === 'time' ? 'Timestamp column' : 'Group column'}</Label>
                  <Select id="diag-key" value={splitColumn} onChange={e => setSplitColumn(e.target.value)}>
                    <option value="">Choose a column…</option>
                    {columns.filter((c:string) => c !== target).map((c:string) => <option key={c}>{c}</option>)}
                  </Select>
                </div>
                <p className="text-xs leading-relaxed text-muted">{strategy === 'time' ?
                  'Use complete ISO dates. Each fold evaluates later timestamps and keeps ties together.' :
                  'Use a complete entity ID. Each group stays on one side of the split.'} The key is excluded from predictors.</p>
              </>}
            </div>
            <div className="mt-4 flex flex-wrap items-center justify-between gap-4 border-t border-[#ECEEE9] pt-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-medium text-muted">Models (blank = train full suite):</span>
                {modelCatalog.map((m) => {
                  const active = selectedModels.includes(m.id);
                  return (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() =>
                        setSelectedModels((prev) => (prev.includes(m.id) ? prev.filter((x) => x !== m.id) : [...prev, m.id]))
                      }
                      className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${
                        active ? 'border-obsidian bg-obsidian text-limeAccent' : 'border-[#D8DBD2] bg-canvas text-muted hover:text-ink'
                      }`}
                    >
                      {m.label}
                    </button>
                  );
                })}
              </div>

              <div className="flex items-center gap-4">
                <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-ink">
                  <input
                    type="checkbox"
                    checked={tuneHyperparams}
                    onChange={(e) => setTuneHyperparams(e.target.checked)}
                    className="h-4 w-4 rounded border-[#CFD3CA] accent-obsidian"
                  />
                  Hyperparameter Search
                </label>
                <Button variant="lime" onClick={startTraining} disabled={!target || (strategy !== 'random' && !splitColumn) || ['pending', 'running'].includes(jobState?.status)}>
                  {['pending', 'running'].includes(jobState?.status) ? (
                    <>
                      <RefreshCw className="h-4 w-4 animate-spin" />
                      Training ({jobState.progress || 0}%)
                    </>
                  ) : (
                    <>
                      <Play className="h-4 w-4" />
                      Train & Diagnose Models
                    </>
                  )}
                </Button>
              </div>
            </div>

            {jobState && ['pending', 'running'].includes(jobState.status) && (
              <div className="mt-4 rounded-2xl border border-[#C7E782] bg-[#F5FBE8] p-3.5">
                <div className="flex items-center justify-between text-xs font-bold text-ink">
                  <span>{jobState.stage_message || 'Executing ML training job...'}</span>
                  <span>{jobState.progress}%</span>
                </div>
                <div className="mt-2 h-2 w-full rounded-full bg-[#DFE2DA]">
                  <div className="h-2 rounded-full bg-obsidian transition-all" style={{ width: `${jobState.progress}%` }} />
                </div>
              </div>
            )}

            {error && (
              <Alert tone="danger" className="mt-4">
                {error}
              </Alert>
            )}
          </Card>

          {experiments.length > 0 && (
            <>
              <Card>
                <CardHeader>
                  <CardTitle>Trained Models Leaderboard ({experiments.length} runs)</CardTitle>
                  <CardDescription>Click any row to inspect learning curves, confusion matrix, and feature importance</CardDescription>
                </CardHeader>
                <CardContent className="overflow-x-auto">
                  <table className="w-full min-w-[760px] text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#E5E7E1] text-muted">
                        <th className="pb-2 font-semibold">Model</th>
                        <th className="pb-2 font-semibold">Role</th>
                        <th className="pb-2 font-semibold">Metric</th>
                        <th className="pb-2 font-semibold">Train</th>
                        <th className="pb-2 font-semibold">Validation</th>
                        <th className="pb-2 font-semibold">Test (Held-out)</th>
                        <th className="pb-2 font-semibold">CV Mean ± Std</th>
                        <th className="pb-2 font-semibold">Gap</th>
                        <th className="pb-2 font-semibold">Diagnosis</th>
                      </tr>
                    </thead>
                    <tbody>
                      {experiments.map((exp) => {
                        const selected = exp.id === activeExp?.id;
                        return (
                          <tr
                            key={exp.id}
                            onClick={() => setActiveExpId(exp.id)}
                            className={`cursor-pointer border-b border-[#ECEEE9] transition last:border-0 ${
                              selected ? 'bg-[#F5FBE8]' : 'hover:bg-canvas/80'
                            }`}
                          >
                            <td className="py-3 font-bold text-ink">{exp.model_name}</td>
                            <td className="py-3">
                              <Badge variant={exp.experiment_role === 'baseline' ? 'default' : 'obsidian'}>
                                {exp.experiment_role}
                              </Badge>
                            </td>
                            <td className="py-3 text-muted">{exp.primary_metric_name}</td>
                            <td className="py-3 text-ink">{exp.train_score?.toFixed(4)}</td>
                            <td className="py-3 font-bold text-ink">{exp.validation_score?.toFixed(4)}</td>
                            <td className="py-3 font-bold text-emerald-700">{exp.test_score?.toFixed(4)}</td>
                            <td className="py-3 text-ink">
                              {exp.cv_mean?.toFixed(3)} ± {exp.cv_std?.toFixed(3)}
                            </td>
                            <td className="py-3 text-ink">{exp.generalization_gap?.toFixed(4)}</td>
                            <td className="py-3">
                              <Badge
                                variant={
                                  exp.diagnosis === 'balanced_fit'
                                    ? 'primary'
                                    : exp.diagnosis === 'mixed_bias_variance'
                                      ? 'danger'
                                      : 'warning'
                                }
                              >
                                {exp.diagnosis?.replaceAll('_', ' ')}
                              </Badge>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </CardContent>
              </Card>

              {activeExp && (
                <>
                  <PredictionHistory key={activeExp.id} model={activeExp}/>
                  <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                    <StatCard label="Train Primary Score" value={activeExp.train_score?.toFixed(4)} sub={activeExp.primary_metric_name} icon={BrainCircuit} tone="primary" />
                    <StatCard label="Validation Score" value={activeExp.validation_score?.toFixed(4)} sub={`CV: ${activeExp.cv_mean?.toFixed(3)} ± ${activeExp.cv_std?.toFixed(3)}`} icon={Activity} tone="primary" />
                    <StatCard label="Held-Out Test Score" value={activeExp.test_score?.toFixed(4)} sub="Untouched test split" icon={CheckCircle2} tone="success" />
                    <StatCard label="Generalization Gap" value={activeExp.generalization_gap?.toFixed(4)} sub={activeExp.diagnosis?.replaceAll('_', ' ')} icon={BrainCircuit} tone={diagTone} />
                  </div>

                  <div className="grid gap-6 lg:grid-cols-2">
                    <Card>
                      <CardHeader>
                        <CardTitle>Learning Curves ({activeExp.model_name})</CardTitle>
                        <CardDescription>Base pipeline scores across training sizes. Tuned models use a separate search inside each evaluation fold.</CardDescription>
                      </CardHeader>
                      <CardContent className="h-72">
                        {activeExp.learning_curve?.length ? (
                          <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={activeExp.learning_curve} margin={{ top: 10, right: 16, left: -12, bottom: 5 }}>
                              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                              <XAxis dataKey="train_size" tick={{ fill: '#5C626E', fontSize: 11 }} />
                              <YAxis tick={{ fill: '#5C626E', fontSize: 11 }} />
                              <Tooltip
                                contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '11px' }}
                              />
                              <Legend wrapperStyle={{ fontSize: '11px' }} />
                              <Line isAnimationActive={false} type="monotone" dataKey="train_mean" name="Training Score" stroke="#111214" strokeWidth={2.5} dot={{ r: 4 }} />
                              <Line isAnimationActive={false} type="monotone" dataKey="val_mean" name="CV Validation Score" stroke="#84CC16" strokeWidth={2.5} dot={{ r: 4 }} />
                            </LineChart>
                          </ResponsiveContainer>
                        ) : (
                          <p className="py-12 text-center text-xs text-muted">Learning curve unavailable for this experiment.</p>
                        )}
                      </CardContent>
                    </Card>

                    <Card>
                      <CardHeader>
                        <CardTitle>Bias & Variance Evidence + Recommendations</CardTitle>
                        <CardDescription>Pipeline: {activeExp.pipeline_steps?.join(' → ')}</CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        <Alert tone={diagTone} title={`Diagnosis: ${activeExp.diagnosis?.replaceAll('_', ' ').toUpperCase()}`}>
                          {activeExp.diagnosis_explanation}
                        </Alert>

                        <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                          {Object.entries(activeExp.test_metrics || {}).map(([k, v]: any) => (
                            <div key={k} className="rounded-2xl border border-[#E5E7E1] bg-canvas p-2.5">
                              <div className="text-[10px] font-semibold uppercase text-muted">{k}</div>
                              <div className="mt-1 font-bold text-ink">{v ?? '—'}</div>
                            </div>
                          ))}
                        </div>

                        <div className="space-y-1.5">
                          {(activeExp.recommendations || []).map((rec: string, idx: number) => (
                            <div key={idx} className="rounded-2xl border border-[#E5E7E1] bg-canvas px-3.5 py-2.5 text-xs text-ink">
                              • {rec}
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  </div>

                  <div className="grid gap-6 lg:grid-cols-2">
                    <Card>
                      <CardHeader>
                        <CardTitle>Feature Importance / SHAP Mean |Impact|</CardTitle>
                        <CardDescription>Top driving features in {activeExp.model_name}</CardDescription>
                      </CardHeader>
                      <CardContent className="h-72">
                        {activeExp.feature_importance?.length ? (
                          <ResponsiveContainer width="100%" height="100%">
                            <BarChart
                              data={activeExp.feature_importance.slice(0, 10)}
                              layout="vertical"
                              margin={{ top: 5, right: 20, left: 40, bottom: 5 }}
                            >
                              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" horizontal={false} />
                              <XAxis type="number" tick={{ fill: '#5C626E', fontSize: 10 }} unit="%" />
                              <YAxis type="category" dataKey="feature" width={110} tick={{ fill: '#111214', fontSize: 10 }} />
                              <Tooltip
                                contentStyle={{ backgroundColor: '#111214', borderColor: '#27292E', borderRadius: '12px', color: '#FFFFFF', fontSize: '11px' }}
                              />
                              <Bar isAnimationActive={false} dataKey="normalized_pct" name="Share %" fill="#111214" radius={[0, 6, 6, 0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        ) : (
                          <p className="py-12 text-center text-xs text-muted">Feature importance unavailable for this model.</p>
                        )}
                      </CardContent>
                    </Card>

                    <Card>
                      <CardHeader>
                        <CardTitle>
                          {activeExp.confusion_matrix ? 'Held-Out Test Confusion Matrix' : 'Split Configuration & Reproducibility'}
                        </CardTitle>
                        <CardDescription>
                          Split {activeExp.split_info?.strategy || 'random'} {activeExp.split_info?.split_column || ''} ·
                          Train {activeExp.split_info?.train_rows} · Val: {activeExp.split_info?.validation_rows} · Test: {activeExp.split_info?.test_rows} · Seed: {activeExp.random_seed}
                        </CardDescription>
                      </CardHeader>
                      <CardContent>
                        {activeExp.confusion_matrix ? (
                          <div className="overflow-x-auto">
                            <table className="w-full text-center text-xs">
                              <thead>
                                <tr>
                                  <th className="p-2 text-left text-muted">Actual \ Pred</th>
                                  {activeExp.confusion_matrix.labels.map((lbl: string) => (
                                    <th key={lbl} className="p-2 font-bold text-ink">
                                      {lbl}
                                    </th>
                                  ))}
                                </tr>
                              </thead>
                              <tbody>
                                {activeExp.confusion_matrix.matrix.map((row: number[], rIdx: number) => (
                                  <tr key={rIdx}>
                                    <td className="p-2 text-left font-bold text-ink">
                                      {activeExp.confusion_matrix.labels[rIdx]}
                                    </td>
                                    {row.map((val: number, cIdx: number) => (
                                      <td
                                        key={cIdx}
                                        className={`border border-[#ECEEE9] p-3 font-mono font-bold ${
                                          rIdx === cIdx ? 'bg-[#D9F99D] text-obsidian' : 'bg-canvas text-muted'
                                        }`}
                                      >
                                        {val}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        ) : (
                          <div className="space-y-2 text-xs text-muted">
                            <p>• Stratified split: {activeExp.split_info?.stratified ? 'Yes' : 'No'}</p>
                            <p>• Cross-validation folds: {activeExp.cv_folds}</p>
                            <p>• Imbalance strategy: {activeExp.imbalance_method || 'none'}</p>
                            <p>• Hyperparameters: <code>{JSON.stringify(activeExp.hyperparameters)}</code></p>
                          </div>
                        )}
                      </CardContent>
                    </Card>
                  </div>
                </>
              )}
            </>
          )}
        </div>
      )}
    </AppShell>
  );
}

function PredictionHistory({model}:{model:any}) {
  const [data,show]=useState<any>();
  const [error,fail]=useState('');
  async function load() {
    try {show(await apiFetch('/models/'+model.id+'/predictions'));fail('');}
    catch(e){fail((e as Error).message);}
  }
  return <Card className="space-y-3 p-5 text-sm">
    <h3 className="font-bold">Prediction monitoring · {model.model_name}</h3>
    <p className="break-all text-xs">Experiment {model.id} · Dataset version {model.version_id}</p>
    <p>Compare numeric distributions with the first batch. Distances are in input units. Performance requires supplied labels.</p>
    <Button size="sm" variant="outline" onClick={load}>Load prediction history</Button>
    {error && <p role="alert">{error}</p>}
    {data && !data.items.length && <p>No prediction batches recorded.</p>}
    {data?.items.map((r:any)=><details className="break-words border-t py-2" key={r.batch}>
      <summary className="cursor-pointer">{r.batch} · {r.n} observations · {new Date(r.at).toLocaleString()}</summary>
      <p>Approximate Wasserstein distance from {data.baseline} · Predictions {r.prediction_distance.toPrecision(3)}</p>
      {Object.entries(r.feature_distances).map(([k,v])=><p key={k}>{k} · {Number(v).toPrecision(3)}</p>)}
      {!r.performance ? <p>Ground truth unavailable.</p> :
        <><p>{Object.entries(r.performance).filter(([k])=>k!=='calibration').map(([k,v])=>k+' '+Number(v).toFixed(4)).join(' · ')}</p>
        {r.performance.calibration?.map((b:any,i:number)=><p key={i}>Mean probability {b.mean_probability.toFixed(3)} · Observed rate {b.positive_rate.toFixed(3)} · {b.count} labels</p>)}</>}
    </details>)}
  </Card>;
}
