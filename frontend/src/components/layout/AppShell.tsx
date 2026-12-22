'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import {
  Activity,
  History,
  Bell,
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
  Users,
  CreditCard,
  UploadCloud,
  Wand2,
  X,
} from 'lucide-react';
import { switchWorkspace } from '@/lib/api';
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
    ],
  },
  {
    heading: 'Operations',
    items: [
      { href: '/monitoring', label: 'Monitoring & incidents', icon: Activity },
      { href: '/time-machine', label: 'Data Time Machine', icon: History },
      { href: '/notifications', label: 'Notifications', icon: Bell },
      { href: '/team', label: 'Workspaces & team', icon: Users },
      { href: '/subscription', label: 'Usage & subscription', icon: CreditCard },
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
  const { user, scope, loadError, refreshUser, authLoading, datasets, activeDatasetId, activeDataset, selectDataset, logout } = useWorkspace();
  const [dark,setDark]=useState(false);
  useEffect(()=>{setDark(localStorage.getItem('dd-theme')==='dark');},[]);
  const [mobileOpen, setMobileOpen] = useState(false);

  const trigger = React.useRef<HTMLButtonElement>(null);
  const sidebar = React.useRef<HTMLElement>(null);

  useEffect(() => {
    if (!mobileOpen) return;
    const opener = trigger.current;
    const panel = sidebar.current;
    const desktop = window.matchMedia('(min-width: 1024px)');
    const resize = () => { if (desktop.matches) setMobileOpen(false); };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileOpen(false);
      if (event.key !== 'Tab' || !panel) return;
      const tabs = Array.from(panel.querySelectorAll<HTMLElement>(
        'a[href], button:enabled, select:enabled, input:enabled'
      )).filter(item => item.getClientRects().length);
      const first = tabs[0], last = tabs[tabs.length - 1];
      if (first && (event.shiftKey ? first : last) === document.activeElement) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      }
    };
    panel?.querySelector<HTMLButtonElement>('[aria-label="Close sidebar"]')?.focus();
    window.addEventListener('keydown', onKey);
    desktop.addEventListener('change', resize);
    return () => {
      window.removeEventListener('keydown', onKey);
      desktop.removeEventListener('change', resize);
      if (!desktop.matches) opener?.focus();
    };
  }, [mobileOpen]);

  useEffect(() => {
    if (!authLoading && !user && !loadError) {
      router.replace('/auth');
    }
  }, [authLoading, user, router, loadError]);

  if (loadError) {
    return <main className="mx-auto max-w-lg space-y-5 p-8">
      <p role="alert">{loadError}</p>
      <button onClick={() => refreshUser()} className="font-bold underline">Retry</button>{' '}
      <button onClick={() => switchWorkspace('')} className="underline">Personal workspace</button>{' '}
      <button onClick={logout} className="underline">Sign out</button>
    </main>;
  }
  if (authLoading || !user) {
    return (
      <div role="status" className="flex min-h-screen items-center justify-center bg-canvas text-muted">
        <div className="flex items-center gap-3 rounded-full border border-[#DFE2DA] bg-white px-6 py-3 text-sm font-semibold text-ink shadow-card">
          <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-limeAccent" />
          <span>Loading DataDoctor AI workspace...</span>
        </div>
      </div>
    );
  }

  return (
    <div data-theme={dark?'dark':'light'} className="min-h-screen bg-canvas text-ink">
      <a className="sr-only focus:not-sr-only focus:fixed focus:z-50 focus:bg-white focus:p-3" href="#workspace-content">Skip to workspace</a>
      {/* Sidebar */}
      <aside id="workspace-navigation" ref={sidebar} aria-label="Workspace navigation"
        role={mobileOpen ? "dialog" : undefined} aria-modal={mobileOpen || undefined}
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-[#E3E5DF] bg-white transition-transform duration-200 lg:translate-x-0',
          mobileOpen ? 'translate-x-0' : 'invisible -translate-x-full lg:visible'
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

        {scope && <div className="px-4 pt-4">
          <label htmlFor="active-workspace" className="text-xs font-semibold text-muted">Workspace</label>
          <Select id="active-workspace" className="mt-1 w-full text-xs" value={scope.active}
            onChange={e => switchWorkspace(e.target.value)}>
            {scope.items.map((w: any) => <option value={w.id} key={w.id}>{w.organization} / {w.name}</option>)}
          </Select>
        </div>}
        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-5">
          {scope?.role==='owner' && <Link href="/executive" className="block rounded-xl bg-subtle p-3 text-xs font-semibold">Executive report</Link>}
          {scope?.operator && <Link href="/platform" className="block rounded-xl bg-obsidian p-3 text-xs text-white">Platform administration</Link>}
          {NAV_GROUPS.map((group) => (
            <div key={group.heading}>
              <div className="mb-1.5 px-3 text-[11px] font-bold uppercase tracking-wider text-muted">
                {group.heading}
              </div>
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
                  return (
                    <Link
                      key={item.href}
                      aria-current={active ? "page" : undefined}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className={cn(
                        'flex items-center gap-2.5 rounded-full px-3.5 py-2 text-xs font-semibold transition-all',
                        active
                          ? 'bg-obsidian text-white shadow-sm'
                          : 'text-muted hover:bg-subtle hover:text-ink'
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
              onClick={logout}
              title="Sign out" aria-label="Sign out"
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
              ref={trigger} aria-controls="workspace-navigation" aria-label="Open menu" aria-expanded={mobileOpen}
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <h1 className="font-display text-lg font-bold tracking-tight text-ink md:text-xl">{title}</h1>
              {subtitle && <p className="text-xs text-muted">{subtitle}</p>}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button aria-pressed={dark} className="rounded-full border bg-white px-3 py-2 text-xs font-semibold"
              onClick={()=>{localStorage.setItem('dd-theme',dark?'light':'dark');setDark(!dark);}}>Dark theme</button>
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

        <main id="workspace-content" tabIndex={-1} className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 md:px-8 md:py-8">{children}</main>
      </div>
    </div>
  );
}
