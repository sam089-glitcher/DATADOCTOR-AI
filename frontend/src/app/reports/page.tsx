'use client';

import React, { useEffect, useState } from 'react';
import { Download, FileDown, FileSpreadsheet, FileText, Plus } from 'lucide-react';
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
import { formatBytes, formatDate } from '@/lib/utils';

const REPORT_TYPES = [
  { id: 'profiling', label: 'Dataset Profiling Report' },
  { id: 'quality', label: 'Data Quality Report' },
  { id: 'imbalance', label: 'Class Imbalance Report' },
  { id: 'fairness', label: 'Fairness & Bias Report' },
  { id: 'diagnostics', label: 'ML Diagnostics Report' },
  { id: 'optimization', label: 'Optimization Report' },
  { id: 'comparison', label: 'Model Comparison Report' },
];

export default function ReportsPage() {
  const { activeDataset } = useWorkspace();
  const [reportType, setReportType] = useState('quality');
  const [reportFormat, setReportFormat] = useState('pdf');
  const [versionId, setVersionId] = useState('');
  const [customTitle, setCustomTitle] = useState('');
  const [reports, setReports] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const generation = React.useRef(0);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [historyFailed, setHistoryFailed] = useState(false);
  const loadReports = async (datasetId: string, signal: AbortSignal) => {
    setLoadingHistory(true);
    setHistoryFailed(false);
    try {
      const list = await api.listReports(datasetId);
      if (!signal.aborted) setReports(list);
    } catch {
      if (!signal.aborted) setHistoryFailed(true);
    } finally {
      if (!signal.aborted) setLoadingHistory(false);
    }
  };

  useEffect(() => {
    const controller = new AbortController();
    generation.current++;
    setBusy(false);
    setReports([]);
    setSuccess("");
    setError("");
    if (activeDataset) {
      setVersionId(activeDataset.active_version_id || '');
      loadReports(activeDataset.id, controller.signal);
    }
    return () => controller.abort();
  }, [activeDataset]);

  const handleGenerate = async () => {
    if (!activeDataset) return;
    const request = generation.current;
    setBusy(true);
    setError('');
    setSuccess('');
    try {
      const rep = await api.generateReport(activeDataset.id, {
        report_type: reportType,
        report_format: reportFormat,
        version_id: versionId || undefined,
        title: customTitle.trim() || undefined,
      });
      if (request !== generation.current) return;
      setSuccess(`Generated "${rep.title}" (${rep.report_format.toUpperCase()}, ${formatBytes(rep.size_bytes)}).`);
      setReports(old => [rep, ...old.filter(r=>r.id !== rep.id)]);
    } catch (e) {
      if (request !== generation.current) return;
      setError(e instanceof Error ? e.message : 'Report generation failed.');
    } finally {
      if (request === generation.current) setBusy(false);
    }
  };

  return (
    <AppShell
      title="Reports & Dataset Exports"
      subtitle="Generate downloadable PDF, XLSX, CSV, and JSON reports plus cleaned dataset versions"
    >
      {!activeDataset ? (
        <NoDatasetSelected />
      ) : (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
            <Card>
              <CardHeader>
                <CardTitle>Generate Analytical Report</CardTitle>
                <CardDescription>
                  Includes dataset metadata, analysis timestamp, methods used, configurations, results, recommendations, and limitations.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <Label htmlFor="rep-type">Report Type</Label>
                    <Select id="rep-type" value={reportType} onChange={(e) => setReportType(e.target.value)}>
                      {REPORT_TYPES.map((rt) => (
                        <option key={rt.id} value={rt.id}>
                          {rt.label}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="rep-format">Export Format</Label>
                    <Select id="rep-format" value={reportFormat} onChange={(e) => setReportFormat(e.target.value)}>
                      <option value="pdf">PDF Document (.pdf)</option>
                      <option value="xlsx">Excel Workbook (.xlsx)</option>
                      <option value="csv">CSV Summary (.csv)</option>
                      <option value="json">Structured JSON (.json)</option>
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="rep-ver">Dataset Version</Label>
                    <Select id="rep-ver" value={versionId} onChange={(e) => setVersionId(e.target.value)}>
                      {(activeDataset.versions || []).map((v: any) => (
                        <option key={v.id} value={v.id}>
                          {v.label}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="rep-title">Custom Title (optional)</Label>
                    <Input
                      id="rep-title"
                      value={customTitle}
                      onChange={(e) => setCustomTitle(e.target.value)}
                      placeholder="Q4 Risk Audit Report"
                    />
                  </div>
                </div>

                {error && <Alert tone="danger">{error}</Alert>}
                {success && <Alert tone="success">{success}</Alert>}

                <Button variant="lime" onClick={handleGenerate} disabled={busy || loadingHistory}>
                  <Plus className="h-4 w-4" />
                  {busy ? 'Generating Report...' : 'Generate Report'}
                </Button>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Download Dataset Versions</CardTitle>
                <CardDescription>Export raw original or optimized dataset versions securely</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {(activeDataset.versions || []).map((v: any) => (
                  <div key={v.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[#E5E7E1] bg-canvas p-3.5 text-xs">
                    <div>
                      <div className="flex items-center gap-2">
                        <FileSpreadsheet className="h-4 w-4 text-ink" />
                        <span className="font-bold text-ink">{v.label}</span>
                        {v.is_original && <Badge>Original</Badge>}
                      </div>
                      <p className="mt-0.5 text-[11px] text-muted">
                        {v.row_count} rows × {v.column_count} cols
                      </p>
                    </div>
                    <div className="flex gap-1.5">
                      {(['csv', 'xlsx', 'json'] as const).map((fmt) => (
                        <Button
                          key={fmt}
                          size="sm"
                          variant="outline"
                          onClick={() => api.downloadDataset(activeDataset.id, fmt, v.id)}
                        >
                          <Download className="h-3 w-3" /> {fmt.toUpperCase()}
                        </Button>
                      ))}
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-ink" />
                <CardTitle>Generated Reports ({reports.length})</CardTitle>
              </div>
              <CardDescription>Saved in this workspace for the selected dataset</CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              {loadingHistory ? <p role="status">Loading report history…</p> :
                historyFailed && !reports.length ? <p role="alert">Could not load report history. <button className="underline" onClick={()=>window.location.reload()}>Retry</button></p> :
                reports.length === 0 ? (
                <p className="py-8 text-center text-xs text-muted">
                  No reports generated for this dataset yet. Use the generator above to build your first audit report.
                </p>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#E5E7E1] text-muted">
                      <th className="pb-2 font-semibold">Title</th>
                      <th className="pb-2 font-semibold">Type</th>
                      <th className="pb-2 font-semibold">Format</th>
                      <th className="pb-2 font-semibold">Size</th>
                      <th className="pb-2 font-semibold">Created</th>
                      <th className="pb-2 text-right font-semibold">Download</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reports.map((r) => (
                      <tr key={r.id} className="border-b border-[#ECEEE9] last:border-0">
                        <td className="py-3 font-bold text-ink">{r.title}</td>
                        <td className="py-3 capitalize text-muted">{r.report_type}</td>
                        <td className="py-3">
                          <Badge variant="obsidian">{r.report_format.toUpperCase()}</Badge>
                        </td>
                        <td className="py-3 text-muted">{formatBytes(r.size_bytes)}</td>
                        <td className="py-3 text-muted">{formatDate(r.created_at)}</td>
                        <td className="py-3 text-right">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => api.downloadReport(r.id, `${r.report_type}_report.${r.report_format}`)}
                          >
                            <FileDown className="h-3.5 w-3.5" /> Download
                          </Button>
                        </td>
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
