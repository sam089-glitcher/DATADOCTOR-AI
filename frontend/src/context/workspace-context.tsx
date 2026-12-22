'use client';

import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, hasSession, getStoredDatasetId, setSignedIn, setStoredDatasetId } from '@/lib/api';

interface WorkspaceContextValue {
  user: any | null;
  authLoading: boolean;
  datasets: any[];
  activeDataset: any | null;
  activeDatasetId: string | null;
  selectDataset: (id: string | null) => void;
  refreshDatasets: (preferId?: string) => Promise<void>;
  refreshUser: () => Promise<void>;
  logout: () => Promise<void>;
  scope: any;
  loadError: string;
}

const WorkspaceContext = createContext<WorkspaceContextValue>({
  user: null,
  authLoading: true,
  datasets: [],
  activeDataset: null,
  activeDatasetId: null,
  selectDataset: () => {},
  refreshDatasets: async () => {},
  refreshUser: async () => {},
  logout: async () => {},
  scope: null,
  loadError: "",
});

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [scope, setScope] = useState<any>(null);
  const [loadError, setLoadError] = useState("");
  const [user, setUser] = useState<any | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [activeDatasetId, setActiveDatasetId] = useState<string | null>(null);

  const selectDataset = useCallback((id: string | null) => {
    setActiveDatasetId(id);
    setStoredDatasetId(id);
  }, []);

  const refreshDatasets = useCallback(async (preferId?: string) => {
    if (!hasSession()) {
      setDatasets([]);
      return;
    }
    try {
      const list = await api.listDatasets();
      setDatasets(list);
      const targetId = preferId || getStoredDatasetId();
      if (targetId && list.some((d) => d.id === targetId)) {
        setActiveDatasetId(targetId);
        setStoredDatasetId(targetId);
      } else if (list.length > 0) {
        setActiveDatasetId(list[0].id);
        setStoredDatasetId(list[0].id);
      } else {
        setActiveDatasetId(null);
        setStoredDatasetId(null);
      }
    } catch {
      setLoadError("Datasets unavailable. Retry the workspace request.");
    }
  }, []);

  const refreshUser = useCallback(async () => {
    setLoadError('');
    if (!hasSession()) {
      setUser(null);
      setDatasets([]);
      setAuthLoading(false);
      return;
    }
    try {
      const [me, membership] = await Promise.all([api.me(), api.workspaces()]);
      setScope(membership);
      setUser(me);
      await refreshDatasets();
    } catch (err) {
      setUser(null);
      setDatasets([]);
      setScope(null);
      if (hasSession()) setLoadError(err instanceof Error ? err.message : 'Workspace unavailable.');
    } finally {
      setAuthLoading(false);
    }
  }, [refreshDatasets]);

  const clear = useCallback(() => {
    setSignedIn(false);
    setScope(null);
    setUser(null);
    setDatasets([]);
    setActiveDatasetId(null);
    setLoadError('');
  }, []);

  useEffect(() => {
    const changed = (e: StorageEvent) => {
      if (e.key === 'dd_signed_in') window.location.reload();
    };
    window.addEventListener('dd-expired', clear);
    window.addEventListener('storage', changed);
    refreshUser();
    return () => {
      window.removeEventListener('dd-expired', clear);
      window.removeEventListener('storage', changed);
    };
  }, [refreshUser, clear]);

  const logout = useCallback(async () => {
    try {
      await api.logout();
      clear();
    } catch {
      setLoadError('Could not close the session. Check the connection and retry.');
    }
  }, [clear]);

  const activeDataset = datasets.find((d) => d.id === activeDatasetId) || null;

  return (
    <WorkspaceContext.Provider
      value={{
        user, scope, loadError,
        authLoading,
        datasets,
        activeDataset,
        activeDatasetId,
        selectDataset,
        refreshDatasets,
        refreshUser,
        logout,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  return useContext(WorkspaceContext);
}
