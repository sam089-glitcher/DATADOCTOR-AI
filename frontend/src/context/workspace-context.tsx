'use client';

import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getAuthToken, getStoredDatasetId, setAuthToken, setStoredDatasetId } from '@/lib/api';

interface WorkspaceContextValue {
  user: any | null;
  authLoading: boolean;
  datasets: any[];
  activeDataset: any | null;
  activeDatasetId: string | null;
  selectDataset: (id: string | null) => void;
  refreshDatasets: (preferId?: string) => Promise<void>;
  refreshUser: () => Promise<void>;
  logout: () => void;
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
  logout: () => {},
});

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<any | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [activeDatasetId, setActiveDatasetId] = useState<string | null>(null);

  const selectDataset = useCallback((id: string | null) => {
    setActiveDatasetId(id);
    setStoredDatasetId(id);
  }, []);

  const refreshDatasets = useCallback(async (preferId?: string) => {
    if (!getAuthToken()) {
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
      // handled by auth/caller
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const token = getAuthToken();
    if (!token) {
      setUser(null);
      setDatasets([]);
      setAuthLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      await refreshDatasets();
    } catch {
      setAuthToken(null);
      setUser(null);
      setDatasets([]);
    } finally {
      setAuthLoading(false);
    }
  }, [refreshDatasets]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const logout = useCallback(() => {
    setAuthToken(null);
    setStoredDatasetId(null);
    setUser(null);
    setDatasets([]);
    setActiveDatasetId(null);
  }, []);

  const activeDataset = datasets.find((d) => d.id === activeDatasetId) || null;

  return (
    <WorkspaceContext.Provider
      value={{
        user,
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
