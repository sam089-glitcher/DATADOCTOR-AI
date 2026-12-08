'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowRight, CheckCircle2, FileSpreadsheet, ShieldCheck, UploadCloud } from 'lucide-react';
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
  Select,
} from '@/components/ui/primitives';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';
import { formatBytes } from '@/lib/utils';

const uploadSchema = z.object({
  name: z.string().max(255).optional(),
  target_column: z.string().optional(),
  sensitive_column: z.string().optional(),
  task_type: z.enum(['auto', 'classification', 'regression']),
});

type UploadFormValues = z.infer<typeof uploadSchema>;

export default function UploadPage() {
  const router = useRouter();
  const { refreshDatasets, selectDataset } = useWorkspace();
  const [file, setFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadedDataset, setUploadedDataset] = useState<any | null>(null);

  const form = useForm<UploadFormValues>({
    resolver: zodResolver(uploadSchema),
    defaultValues: { name: '', target_column: '', sensitive_column: '', task_type: 'auto' },
  });

  const handleFilePick = (f?: File) => {
    if (!f) return;
    setError('');
    setUploadedDataset(null);
    const ext = f.name.split('.').pop()?.toLowerCase() || '';
    if (!['csv', 'xlsx', 'json'].includes(ext)) {
      setError('Unsupported format. Please upload a .csv, .xlsx, or .json file.');
      return;
    }
    if (f.size > 25 * 1024 * 1024) {
      setError('File exceeds the 25 MB limit.');
      return;
    }
    setFile(f);
    if (!form.getValues('name')) {
      form.setValue('name', f.name.replace(/\.[^.]+$/, ''));
    }
  };

  const onSubmit = async (values: UploadFormValues) => {
    if (!file) {
      setError('Please select or drop a dataset file first.');
      return;
    }
    setUploading(true);
    setError('');
    try {
      const fd = new FormData();
      fd.append('file', file);
      if (values.name) fd.append('name', values.name);
      if (values.target_column) fd.append('target_column', values.target_column);
      if (values.sensitive_column) fd.append('sensitive_column', values.sensitive_column);
      fd.append('task_type', values.task_type);

      const ds = await api.uploadDataset(fd);
      setUploadedDataset(ds);
      await refreshDatasets(ds.id);
      selectDataset(ds.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Dataset upload failed.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppShell
      title="Step 1 · Dataset Upload & Ingestion"
      subtitle="Upload CSV, XLSX, or JSON files into private storage and auto-profile your schema"
    >
      <div className="grid gap-6 lg:grid-cols-[1.3fr_0.7fr]">
        <Card>
          <CardHeader>
            <CardTitle>Upload Structured Dataset</CardTitle>
            <CardDescription>
              Files are checked for extension, MIME type, encoding, and macro safety. Original raw data is never overwritten.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-5">
              <div
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  handleFilePick(e.dataTransfer.files?.[0]);
                }}
                className={`flex min-h-[190px] flex-col items-center justify-center rounded-3xl border-2 border-dashed p-6 text-center transition ${
                  dragActive
                    ? 'border-obsidian bg-limeAccent/15'
                    : 'border-[#CFD3CA] bg-canvas hover:border-obsidian/50'
                }`}
              >
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-obsidian text-limeAccent">
                  {file ? <FileSpreadsheet className="h-5 w-5" /> : <UploadCloud className="h-5 w-5" />}
                </div>
                {file ? (
                  <>
                    <p className="mt-3 text-sm font-bold text-ink">{file.name}</p>
                    <p className="mt-1 text-xs text-muted">{formatBytes(file.size)} · Ready to ingest</p>
                  </>
                ) : (
                  <>
                    <p className="mt-3 text-sm font-bold text-ink">Drag & drop your dataset file here</p>
                    <p className="mt-1 text-xs text-muted">CSV (auto encoding), XLSX (no macros), or JSON records · Max 25 MB</p>
                  </>
                )}
                <label className="mt-4 cursor-pointer rounded-full border border-[#D4D7CE] bg-white px-5 py-2 text-xs font-bold text-ink shadow-sm hover:bg-subtle">
                  Browse Local File
                  <input
                    type="file"
                    accept=".csv,.xlsx,.json"
                    className="hidden"
                    onChange={(e) => handleFilePick(e.target.files?.[0])}
                  />
                </label>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <Label htmlFor="ds-name">Dataset Display Name</Label>
                  <Input id="ds-name" placeholder="Customer Churn Q4" {...form.register('name')} />
                </div>
                <div>
                  <Label htmlFor="ds-task">ML Task Mode</Label>
                  <Select id="ds-task" {...form.register('task_type')}>
                    <option value="auto">Auto detect (or Unsupervised)</option>
                    <option value="classification">Supervised Classification</option>
                    <option value="regression">Supervised Regression</option>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="ds-target">Default Target Column (optional)</Label>
                  <Input id="ds-target" placeholder="Leave blank if unsupervised" {...form.register('target_column')} />
                </div>
                <div>
                  <Label htmlFor="ds-sensitive">Sensitive Group Column (optional)</Label>
                  <Input id="ds-sensitive" placeholder="e.g. gender_group" {...form.register('sensitive_column')} />
                </div>
              </div>

              {error && <Alert tone="danger">{error}</Alert>}

              <Button type="submit" variant="lime" disabled={!file || uploading} size="lg" className="w-full">
                {uploading ? 'Validating, Hashing & Profiling...' : 'Ingest & Profile Dataset'}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </form>

            {uploadedDataset && (
              <div className="mt-6 space-y-4 rounded-3xl border border-[#C7E782] bg-[#F5FBE8] p-5">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-2 text-obsidian">
                    <CheckCircle2 className="h-5 w-5 text-[#4D7C0F]" />
                    <span className="text-sm font-bold">Dataset ingested cleanly</span>
                  </div>
                  <Badge variant="primary">Health {uploadedDataset.health_score}/100</Badge>
                </div>
                <p className="text-xs text-ink">
                  ID: <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px]">{uploadedDataset.id}</code> · {uploadedDataset.row_count} rows ×{' '}
                  {uploadedDataset.column_count} columns · Encoding: {uploadedDataset.encoding}
                </p>
                {uploadedDataset.duplicate_of_dataset_id && (
                  <Alert tone="warning" title="Duplicate File Hash Detected">
                    An identical file (SHA-256 match) already exists in your workspace (Dataset ID:{' '}
                    <code>{uploadedDataset.duplicate_of_dataset_id}</code>).
                  </Alert>
                )}
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" onClick={() => router.push('/explorer')}>
                    Open Dataset Explorer
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => router.push('/health-report')}>
                    View Health Report
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <div className="space-y-5">
          <div className="rounded-3xl bg-obsidian p-6 text-white shadow-obsidian">
            <div className="flex items-center gap-2 text-limeAccent">
              <ShieldCheck className="h-5 w-5" />
              <h3 className="font-display text-sm font-bold text-white">Ingestion Security Guarantees</h3>
            </div>
            <ul className="mt-4 space-y-3 text-xs leading-relaxed text-slate-300">
              <li>• Macros (`.xlsm`, `vbaProject.bin`), executables, and null-byte payloads are blocked.</li>
              <li>• Large CSV files stream via chunked Pandas parsing to protect memory.</li>
              <li>• SHA-256 hashes flag accidental duplicate uploads per user account.</li>
              <li>• Raw uploaded files stay immutable in private per-user storage.</li>
              <li>• Unsupervised datasets work cleanly without specifying any target column.</li>
            </ul>
          </div>

          <Card className="p-6">
            <h3 className="font-display text-sm font-bold text-ink">Supported Dataset Shapes</h3>
            <div className="mt-3 space-y-2 text-xs text-muted">
              <p>• Binary & multiclass classification targets</p>
              <p>• Continuous numeric regression targets</p>
              <p>• Unsupervised / clustering datasets (no target)</p>
              <p>• Mixed numeric, categorical, boolean & datetime schemas up to 500 columns</p>
            </div>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
