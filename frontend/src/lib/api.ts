const API_BASE = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').trim().replace(/\/+$/, '');
const ACTIVE_DATASET_KEY = 'datadoctor_active_dataset_id';
const WORKSPACE_KEY = 'dd_workspace';
const SIGNED_IN = 'dd_signed_in';

export function setSignedIn(value: boolean) {
  window.localStorage.removeItem('datadoctor_access_token');
  if (value) window.localStorage.setItem(SIGNED_IN, '1');
  else window.localStorage.removeItem(SIGNED_IN);
  window.sessionStorage.removeItem(WORKSPACE_KEY);
  setStoredDatasetId(null);
}

export function hasSession() {
  return typeof window !== 'undefined' && !!window.localStorage.getItem(SIGNED_IN);
}

export function switchWorkspace(id: string) {
  window.sessionStorage.setItem(WORKSPACE_KEY, id);
  setStoredDatasetId(null);
  window.location.assign('/dashboard');
}

function requestHeaders(init?: HeadersInit) {
  const headers = new Headers(init);
  headers.set('X-DD-Browser', '1');
  const workspace = window.sessionStorage.getItem(WORKSPACE_KEY);
  if (workspace) headers.set('X-Workspace-Id', workspace);
  return headers;
}

export function getStoredDatasetId(): string | null {
  if (typeof window === 'undefined') return null;
  return window.sessionStorage.getItem(ACTIVE_DATASET_KEY);
}

export function setStoredDatasetId(id: string | null): void {
  if (typeof window === 'undefined') return;
  if (id) {
    window.sessionStorage.setItem(ACTIVE_DATASET_KEY, id);
  } else {
    window.sessionStorage.removeItem(ACTIVE_DATASET_KEY);
  }
}

export async function apiFetch<T = any>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = requestHeaders(init.headers);
  if (!(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  let resp: Response;
  try {
    resp = await fetch(`${API_BASE}/api/v1${path}`, {
      ...init,
      credentials: "include",
      cache: "no-store",
      headers,
    });
  } catch {
    throw new Error(
      `Cannot reach backend API at ${API_BASE}. Check that the backend server is awake and NEXT_PUBLIC_API_URL is configured.`
    );
  }

  if (resp.status === 401 && typeof window !== 'undefined') {
    setSignedIn(false);
    window.dispatchEvent(new Event("dd-expired"));
  }

  if (!resp.ok) {
    const errBody = await resp.json().catch(() => ({}));
    const msg = typeof errBody.detail === 'string' ? errBody.detail : JSON.stringify(errBody.detail || `Request failed (${resp.status})`);
    throw new Error(msg);
  }

  const ct = resp.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    return resp.json();
  }
  return resp as unknown as T;
}

export async function apiDownload(path: string, fallbackFilename: string): Promise<void> {
  const headers = requestHeaders();
  const resp = await fetch(`${API_BASE}/api/v1${path}`, { headers, credentials: 'include', cache: 'no-store' });
  if (!resp.ok) {
    const errBody = await resp.json().catch(() => ({}));
    throw new Error(errBody.detail || `Download failed (${resp.status})`);
  }
  const blob = await resp.blob();
  const disposition = resp.headers.get('content-disposition') || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match ? match[1] : fallbackFilename;

  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  logout: () => apiFetch('/auth/logout', { method: 'POST' }),
  workspaces: () => apiFetch('/workspaces'),
  createOrganization: (name: string) => apiFetch('/organizations', { method: 'POST', body: JSON.stringify({ name }) }),
  createWorkspace: (name: string) => apiFetch('/workspaces', { method: 'POST', body: JSON.stringify({ name }) }),
  invite: (email: string, role: string) => apiFetch('/workspaces/invite', { method: 'POST', body: JSON.stringify({ email, role }) }),
  join: (code: string) => apiFetch('/workspaces/join', { method: 'POST', body: JSON.stringify({ code }) }),
  removeMember: (id: string) => apiFetch('/workspaces/members/' + id, { method: 'DELETE' }),
  // System
  health: () => apiFetch<{ status: string; service: string }>('/health'),

  // Auth
  register: (payload: { email: string; full_name: string; password: string }) =>
    apiFetch('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) =>
    apiFetch('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => apiFetch('/auth/me'),
  updateRetention: (retention_days: number) =>
    apiFetch('/settings/retention', { method: 'PATCH', body: JSON.stringify({ retention_days }) }),

  // Datasets
  uploadDataset: (formData: FormData) =>
    apiFetch('/datasets/upload', { method: 'POST', body: formData }),
  listDatasets: () => apiFetch<any[]>('/datasets'),
  getDataset: (id: string) => apiFetch(`/datasets/${id}`),
  updateDatasetConfig: (id: string, payload: Record<string, any>) =>
    apiFetch(`/datasets/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  previewDataset: (
    id: string,
    params: { page?: number; page_size?: number; version_id?: string; search?: string; sort_by?: string; sort_dir?: string } = {}
  ) => {
    const q = new URLSearchParams();
    if (params.page) q.set('page', String(params.page));
    if (params.page_size) q.set('page_size', String(params.page_size));
    if (params.version_id) q.set('version_id', params.version_id);
    if (params.search) q.set('search', params.search);
    if (params.sort_by) q.set('sort_by', params.sort_by);
    if (params.sort_dir) q.set('sort_dir', params.sort_dir);
    return apiFetch(`/datasets/${id}/preview?${q.toString()}`);
  },
  downloadDataset: (id: string, format: 'csv' | 'xlsx' | 'json', version_id?: string) => {
    const q = new URLSearchParams({ export_format: format });
    if (version_id) q.set('version_id', version_id);
    return apiDownload(`/datasets/${id}/download?${q.toString()}`, `dataset.${format}`);
  },
  deleteDataset: (id: string) => apiFetch<{cleanup_pending:number}>(`/datasets/${id}`, { method: 'DELETE' }),

  // Profiling & Quality
  getProfile: (id: string, version_id?: string) => {
    const q = version_id ? `?version_id=${encodeURIComponent(version_id)}` : '';
    return apiFetch(`/datasets/${id}/profile${q}`);
  },
  runProfile: (id: string, version_id?: string, run_async = false) =>
    apiFetch(`/datasets/${id}/profile`, { method: 'POST', body: JSON.stringify({ version_id, run_async }) }),
  runQualityAnalysis: (id: string, version_id?: string) =>
    apiFetch(`/datasets/${id}/quality-analysis`, { method: 'POST', body: JSON.stringify({ version_id }) }),

  // Imbalance
  runImbalanceAnalysis: (id: string, payload: { target_column: string; version_id?: string; compare_resampling?: boolean; resampling_methods?: string[] }) =>
    apiFetch(`/datasets/${id}/imbalance-analysis`, { method: 'POST', body: JSON.stringify(payload) }),
  getLatestImbalance: (id: string) => apiFetch(`/datasets/${id}/imbalance-analysis`),

  // Fairness
  runFairnessAnalysis: (id: string, payload: { sensitive_column: string; target_column?: string; version_id?: string; positive_label?: string }) =>
    apiFetch(`/datasets/${id}/fairness-analysis`, { method: 'POST', body: JSON.stringify(payload) }),
  getLatestFairness: (id: string) => apiFetch(`/datasets/${id}/fairness-analysis`),

  // Diagnostics & Models
  trainBaseline: (id: string, payload: Record<string, any>) =>
    apiFetch(`/datasets/${id}/train-baseline`, { method: 'POST', body: JSON.stringify(payload) }),
  getDiagnostics: (id: string) => apiFetch(`/datasets/${id}/diagnostics`),
  trainModels: (id: string, payload: Record<string, any>) =>
    apiFetch(`/datasets/${id}/models/train`, { method: 'POST', body: JSON.stringify(payload) }),
  listModels: (id: string) => apiFetch<any[]>(`/datasets/${id}/models`),
  getModelMetrics: (modelId: string) => apiFetch(`/models/${modelId}/metrics`),

  // Optimization & Comparison
  getOptimizationRecommendations: (id: string, target: string) => apiFetch(`/datasets/${id}/optimization/recommendations` + (target ? "?target_column=" + encodeURIComponent(target) : "")),
  previewOptimization: (id: string, payload: Record<string, any>) =>
    apiFetch(`/datasets/${id}/optimization/preview`, { method: 'POST', body: JSON.stringify(payload) }),
  applyOptimization: (id: string, payload: Record<string, any>) =>
    apiFetch(`/datasets/${id}/optimization/apply`, { method: 'POST', body: JSON.stringify(payload) }),
  getOptimizationHistory: (id: string) => apiFetch(`/datasets/${id}/optimization/history`),
  rollbackOptimization: (id: string, target_version_id: string) =>
    apiFetch(`/datasets/${id}/optimization/rollback`, { method: 'POST', body: JSON.stringify({ target_version_id }) }),
  getComparison: (id: string) => apiFetch(`/datasets/${id}/comparison`),

  // AI Assistant
  explainWithAssistant: (id: string, payload: { focus_area: string; question?: string; version_id?: string }) =>
    apiFetch(`/datasets/${id}/assistant/explain`, { method: 'POST', body: JSON.stringify(payload) }),

  // Reports
  generateReport: (id: string, payload: { report_type: string; report_format: string; version_id?: string; title?: string }) =>
    apiFetch(`/datasets/${id}/reports`, { method: 'POST', body: JSON.stringify(payload) }),
  listReports: (id: string) => apiFetch<any[]>(`/datasets/${id}/reports`),
  downloadReport: (reportId: string, filename = 'report') =>
    apiDownload(`/reports/${reportId}/download`, filename),

  // Jobs
  listJobs: () => apiFetch<any[]>('/jobs'),
  getJob: (jobId: string) => apiFetch(`/jobs/${jobId}`),
  getJobStatus: (jobId: string) => apiFetch(`/jobs/${jobId}/status`),
};
