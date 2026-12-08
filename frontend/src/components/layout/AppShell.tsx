'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import {
  Activity,
  BarChart3,
  Bot,
  BrainCircuit,
  Database,
  FileDown,
  GitCompare,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  Scale,
  Settings,
  UploadCloud,
  Wand2,
  X,
} from 'lucide-react';
import { useWorkspace } from '@/context/workspace-context';
import { Badge, Select } from '@/components/ui/primitives';
import { cn } from '@/lib/utils';

const NAV_GROUPS = [
  {
    heading: 'Overview & Data',
    items: [
      { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
      { href: '/upload', label: '1. Upload Dataset', icon: UploadCloud },
      { href: '/explorer', label: '2. Data Explorer', icon: Database },
      { href: '/health-report', label: '3. Health Report', icon: HeartPulse },
    ],
  },
  {
    heading: 'Diagnostics & Bias',
    items: [
      { href: '/imbalance', label: '4. Class Imbalance', icon: BarChart3 },
      { href: '/fairness', label: '5. Fairness & Bias', icon: Scale },
      { href: '/diagnostics', label: '6. ML Diagnostics', icon: BrainCircuit },
    ],
  },
  {
    heading: 'Fix, Compare & Export',
    items: [
      { href: '/optimization', label: '7. Optimization Studio', icon: Wand2 },
      { href: '/comparison', label: '8. Model Comparison', icon: GitCompare },
      { href: '/assistant', label: 'AI Assistant', icon: Bot },
      { href: '/reports', label: 'Reports & Exports', icon: FileDown },
      { href: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

export function AppShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, authLoading, datasets, activeDatasetId, activeDataset, selectDataset, logout } = useWorkspace();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!authLoading && !user) {
      router.replace('/auth');
    }
  }, [authLoading, user, router]);

  if (authLoading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas text-muted">
        <div className="flex items-center gap-3 rounded-full border border-[#DFE2DA] bg-white px-6 py-3 text-sm font-semibold text-ink shadow-card">
          <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-limeAccent" />
          <span>Loading DataDoctor AI workspace...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas text-ink">
      {/* Sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-[#E3E5DF] bg-white transition-transform duration-200 lg:translate-x-0',
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex h-16 items-center gap-3 border-b border-[#ECEEE9] px-5">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-obsidian text-limeAccent shadow-sm">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <div className="font-display text-sm font-bold tracking-tight text-ink">
                DataDoctor <span className="rounded-md bg-limeAccent px-1.5 py-0.5 text-[11px] text-obsidian">AI</span>
              </div>
              <div className="text-[10px] font-semibold uppercase tracking-widest text-muted">
                Data Scientist Suite
              </div>
            </div>
          </Link>
          <button
            onClick={() => setMobileOpen(false)}
            className="ml-auto rounded-full p-1.5 text-muted hover:bg-subtle lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-5">
          {NAV_GROUPS.map((group) => (
            <div key={group.heading}>
              <div className="mb-1.5 px-3 text-[10px] font-bold uppercase tracking-widest text-[#8B919C]">
                {group.heading}
              </div>
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className={cn(
                        'flex items-center gap-2.5 rounded-full px-3.5 py-2 text-xs font-semibold transition-all',
                        active
                          ? 'bg-obsidian text-white shadow-sm'
                          : 'text-[#4B515C] hover:bg-subtle hover:text-ink'
                      )}
                    >
                      <Icon className={cn('h-4 w-4 shrink-0', active ? 'text-limeAccent' : 'text-[#7B818C]')} />
                      <span className="truncate">{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-[#ECEEE9] p-3">
          <div className="flex items-center gap-3 rounded-2xl border border-[#E5E7E1] bg-canvas px-3 py-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-obsidian text-xs font-bold text-limeAccent">
              {user.full_name?.slice(0, 2).toUpperCase() || 'DD'}
            </div>
            <div className="min-w-0 flex-1">
              <div className="truncate text-xs font-bold text-ink">{user.full_name}</div>
              <div className="truncate text-[10px] text-muted">{user.email}</div>
            </div>
            <button
              onClick={() => {
                logout();
                router.push('/auth');
              }}
              title="Sign out"
              className="rounded-full p-1.5 text-muted hover:bg-white hover:text-red-600"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {mobileOpen && (
        <div
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-30 bg-obsidian/40 backdrop-blur-sm lg:hidden"
        />
      )}

      {/* Main Content */}
      <div className="flex min-h-screen flex-col lg:pl-64">
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-[#E3E5DF] bg-canvas/90 px-4 py-3.5 backdrop-blur md:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-full border border-[#D8DBD2] bg-white p-2 text-ink lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <h1 className="font-display text-lg font-bold tracking-tight text-ink md:text-xl">{title}</h1>
              {subtitle && <p className="text-xs text-muted">{subtitle}</p>}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {datasets.length > 0 && (
              <div className="flex items-center gap-2">
                <span className="hidden text-xs font-medium text-muted sm:inline">Dataset:</span>
                <Select
                  value={activeDatasetId || ''}
                  onChange={(e) => selectDataset(e.target.value || null)}
                  className="h-9 w-52 rounded-full bg-white text-xs font-semibold"
                  aria-label="Select active dataset"
                >
                  {datasets.map((ds) => (
                    <option key={ds.id} value={ds.id}>
                      {ds.name} ({ds.row_count}×{ds.column_count})
                    </option>
                  ))}
                </Select>
              </div>
            )}
            {activeDataset?.health_score !== null && activeDataset?.health_score !== undefined && (
              <Badge variant={activeDataset.health_score >= 85 ? 'primary' : activeDataset.health_score >= 65 ? 'warning' : 'danger'}>
                Health {activeDataset.health_score}/100
              </Badge>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 md:px-8 md:py-8">{children}</main>
      </div>
    </div>
  );
}
