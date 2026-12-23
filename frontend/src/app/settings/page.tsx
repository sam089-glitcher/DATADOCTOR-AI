'use client';

import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { CheckCircle2, Database, Server, Shield, Trash2 } from 'lucide-react';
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
} from '@/components/ui/primitives';
import { AccountControls } from '@/components/AccountControls';
import { useWorkspace } from '@/context/workspace-context';
import { api } from '@/lib/api';
import { formatBytes, formatDate } from '@/lib/utils';

const retentionSchema = z.object({
  retention_days: z.coerce.number().int().min(1, 'Minimum 1 day').max(3650, 'Maximum 3650 days'),
});

type RetentionFormValues = z.infer<typeof retentionSchema>;

export default function SettingsPage() {
  const { user, scope, datasets, activeDatasetId, selectDataset, refreshDatasets, refreshUser } = useWorkspace();
  const [apiHealth, setApiHealth] = useState<string>('Checking...');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const form = useForm<RetentionFormValues>({
    resolver: zodResolver(retentionSchema),
    defaultValues: { retention_days: user?.retention_days || 30 },
  });

  useEffect(() => {
    if (user?.retention_days) {
      form.setValue('retention_days', user.retention_days);
    }
  }, [user?.retention_days, form]);

  useEffect(() => {
    api
      .health()
      .then((h) => setApiHealth(`${h.service} (${h.status.toUpperCase()})`))
      .catch(() => setApiHealth('Unavailable'));
  }, []);

  const saveRetention = async (vals: RetentionFormValues) => {
    setError('');
    setMessage('');
    try {
      await api.updateRetention(vals.retention_days);
      await refreshUser();
      setMessage(`Dataset retention policy updated to ${vals.retention_days} days.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to update retention policy.');
    }
  };

  const handleDeleteDataset = async (id: string, name: string) => {
    setError('');
    setMessage('');
    try {
      if (!window.confirm("Permanently delete " + name + " and all its versions and reports?")) return;
      const result = await api.deleteDataset(id);
      if (activeDatasetId === id) {
        selectDataset(null);
      }
      await refreshDatasets();
      setMessage(result.cleanup_pending ? 'Dataset removed. Private file cleanup is still pending.' : 'Dataset, versions and reports deleted from active storage.');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete dataset.');
    }
  };

  return (
    <AppShell
      title="Settings & Dataset Management"
      subtitle="Account security, data retention policy, storage governance, and dataset lifecycle"
    >
      <div className="space-y-6">
        {error && <Alert tone="danger">{error}</Alert>}
        {message && <Alert tone="success">{message}</Alert>}

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Shield className="h-4 w-4 text-ink" />
                <CardTitle>Account & Retention Policy</CardTitle>
              </div>
              <CardDescription>Choose the expiry date for future uploads. Deletion requires a separate review.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid break-all sm:grid-cols-2 gap-3 rounded-2xl border border-[#E5E7E1] bg-canvas p-4 text-xs">
                <div>
                  <span className="text-muted">Full Name</span>
                  <div className="mt-0.5 font-bold text-ink">{user?.full_name}</div>
                </div>
                <div>
                  <span className="text-muted">Email</span>
                  <div className="mt-0.5 font-bold text-ink">{user?.email}</div>
                </div>
              </div>

              {user && <AccountControls/>}
              <p className="text-sm text-muted">This sets a review date on future uploads. Files stay available until an administrator deletes them.</p>
              <form onSubmit={form.handleSubmit(saveRetention)} className="flex flex-wrap items-end gap-3">
                <div className="min-w-[180px] flex-1">
                  <Label htmlFor="ret-days">Review new uploads after (days)</Label>
                  <Input id="ret-days" type="number" {...form.register('retention_days')} />
                  {form.formState.errors.retention_days && (
                    <p className="mt-1 text-xs text-red-600">{form.formState.errors.retention_days.message}</p>
                  )}
                </div>
                <Button variant="lime" type="submit">Save Policy</Button>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <Server className="h-4 w-4 text-ink" />
                <CardTitle>System & Security Posture</CardTitle>
              </div>
              <CardDescription>Runtime diagnostics and tenant isolation controls</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div className="flex items-center justify-between rounded-2xl border border-[#E5E7E1] bg-canvas px-4 py-3">
                <span className="text-muted">Backend API Status</span>
                <Badge variant={apiHealth === 'Unavailable' ? 'danger' : apiHealth === 'Checking...' ? 'warning' : 'primary'}>
                  {apiHealth.endsWith('(OK)') && <CheckCircle2 className="h-3 w-3" />} {apiHealth}
                </Badge>
              </div>
              <div className="flex items-center justify-between rounded-2xl border border-[#E5E7E1] bg-canvas px-4 py-3">
                <span className="text-muted">Data Isolation</span>
                <span className="font-bold text-ink">Workspace membership and roles</span>
              </div>
              <div className="flex items-center justify-between rounded-2xl border border-[#E5E7E1] bg-canvas px-4 py-3">
                <span className="text-muted">Original Data Protection</span>
                <span className="font-bold text-ink">Immutable v0 + Versioned Outputs</span>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Database className="h-4 w-4 text-ink" />
              <CardTitle>Dataset Inventory & Deletion ({datasets.length})</CardTitle>
            </div>
            <CardDescription>Deleting a dataset permanently removes all stored raw files, versions, models, and reports</CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {datasets.length === 0 ? (
              <p className="py-8 text-center text-xs text-muted">No datasets uploaded yet.</p>
            ) : (
              <table className="w-full min-w-[700px] text-left text-xs">
                <thead>
                  <tr className="border-b border-[#E5E7E1] text-muted">
                    <th className="pb-2 font-semibold">Dataset</th>
                    <th className="pb-2 font-semibold">Original File</th>
                    <th className="pb-2 font-semibold">Size</th>
                    <th className="pb-2 font-semibold">Versions</th>
                    <th className="pb-2 font-semibold">Uploaded</th>
                    <th className="pb-2 font-semibold">Expires</th>
                    <th className="pb-2 text-right font-semibold">Manage</th>
                  </tr>
                </thead>
                <tbody>
                  {datasets.map((ds) => (
                    <tr key={ds.id} className="border-b border-[#ECEEE9] last:border-0">
                      <td className="py-3 font-bold text-ink">{ds.name}</td>
                      <td className="py-3 text-muted">{ds.original_filename}</td>
                      <td className="py-3 text-ink">{formatBytes(ds.size_bytes)}</td>
                      <td className="py-3 text-ink">{ds.versions?.length || 1}</td>
                      <td className="py-3 text-muted">{formatDate(ds.created_at)}</td>
                      <td className="py-3 text-muted">{formatDate(ds.expires_at)}</td>
                      <td className="py-3 text-right">
                        <div className="inline-flex gap-2">
                          <Button
                            size="sm"
                            variant={ds.id === activeDatasetId ? 'primary' : 'outline'}
                            onClick={() => selectDataset(ds.id)}
                          >
                            {ds.id === activeDatasetId ? 'Active' : 'Activate'}
                          </Button>
                          {['owner','administrator'].includes(scope?.role) && <Button
                            size="sm"
                            variant="danger"
                            onClick={() => handleDeleteDataset(ds.id, ds.name)}
                          >
                            <Trash2 className="h-3.5 w-3.5" /> Delete
                          </Button>}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}
