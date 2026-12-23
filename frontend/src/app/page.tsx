'use client';
import { buttonVariants } from '@/components/ui/primitives';

import React, { useRef, useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Database,
  FileDown,
  GitCompare,
  HeartPulse,
  Pause,
  Play,
  Scale,
  ShieldCheck,
  Sparkles,
  Volume2,
  VolumeX,
  Wand2,
} from 'lucide-react';
import { PlanList } from '@/components/PlanList';
import { useWorkspace } from '@/context/workspace-context';


const HERO_HIGHLIGHTS = [
  { label: '01', title: 'Automated Data Profiling & Health Score' },
  { label: '02', title: 'Class Imbalance & Pipeline Optimization' },
  { label: '03', title: 'Fairlearn Statistical & Group Fairness Audit' },
  { label: '04', title: 'ML Diagnostics & Feature Importance' },
];

const PROCESS_STEPS = [
  {
    num: '1',
    title: 'Upload',
    desc: 'Drop CSV, XLSX, or JSON into private storage.',
    href: '/upload',
    seekSec: 1.1,
    rangeEnd: 2.3,
  },
  {
    num: '2',
    title: 'Profile',
    desc: 'Inspect missingness, duplicates, outliers & score.',
    href: '/health-report',
    seekSec: 2.8,
    rangeEnd: 4.1,
  },
  {
    num: '3',
    title: 'Diagnose',
    desc: 'Audit imbalance, Fairlearn metrics & ML models.',
    href: '/diagnostics',
    seekSec: 4.6,
    rangeEnd: 5.8,
  },
  {
    num: '4',
    title: 'Optimize',
    desc: 'Apply reversible pipelines & export PDF reports.',
    href: '/optimization',
    seekSec: 6.3,
    rangeEnd: 99,
  },
];

export default function LandingPage() {
  const { user } = useWorkspace();
  const [slide, setSlide] = useState(0);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [activeStepIdx, setActiveStepIdx] = useState(0);
  const [videoPlaying, setVideoPlaying] = useState(true);
  const [videoMuted, setVideoMuted] = useState(true);
  const [videoProgress, setVideoProgress] = useState(0);

  const handleVideoTimeUpdate = () => {
    const v = videoRef.current;
    if (!v || !v.duration) return;
    const t = v.currentTime;
    setVideoProgress(Math.min(100, Math.round((t / v.duration) * 100)));
    const idx = PROCESS_STEPS.findIndex((s) => t < s.rangeEnd);
    setActiveStepIdx(idx === -1 ? PROCESS_STEPS.length - 1 : idx);
  };

  const jumpToStep = (idx: number) => {
    setActiveStepIdx(idx);
    const v = videoRef.current;
    if (v) {
      v.currentTime = PROCESS_STEPS[idx].seekSec;
      const playPromise = v.play?.();
      if (playPromise && typeof playPromise.catch === 'function') {
        playPromise.catch(() => {});
      }
      setVideoPlaying(true);
    }
  };

  const togglePlay = () => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) {
      const p = v.play?.();
      if (p && typeof p.catch === 'function') p.catch(() => {});
      setVideoPlaying(true);
    } else {
      v.pause?.();
      setVideoPlaying(false);
    }
  };

  const toggleMute = () => {
    const v = videoRef.current;
    if (!v) return;
    v.muted = !v.muted;
    setVideoMuted(v.muted);
  };

  return (
    <div className="min-h-screen bg-canvas text-ink">
      {/* Navigation */}
      <header className="sticky top-0 z-30 border-b border-[#E3E5DF]/90 bg-canvas/85 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 md:px-8">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="hidden h-9 w-9 items-center justify-center rounded-full bg-obsidian text-limeAccent sm:flex">
              <Activity className="h-4 w-4" />
            </div>
            <span className="whitespace-nowrap font-display text-sm font-bold tracking-tight text-ink sm:text-base">
              DataDoctor <span className="rounded-md bg-limeAccent px-1.5 py-0.5 text-xs text-obsidian">AI</span>
            </span>
          </Link>

          <nav className="hidden items-center gap-7 text-xs font-semibold text-muted md:flex">
            <a href="#engines" className="hover:text-ink">
              Engines
            </a>
            <a href="#modules" className="hover:text-ink">
              Modules
            </a>
            <a href="#process" className="hover:text-ink">
              4-Step Process
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            {user ? (
              <Link href="/dashboard" className={buttonVariants({variant:"primary",size:"sm"})}>
                  Open Workspace
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
            ) : (
              <>
                <Link href="/auth?mode=login" className="whitespace-nowrap px-1 py-2 text-xs font-semibold sm:px-4">
                    Sign In
                  </Link>
                <Link href="/auth?mode=register" className={buttonVariants({variant:"primary",size:"sm",className:"whitespace-nowrap px-2 sm:px-4"})}>
                    Get Started
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-[#E3E5DF]">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 py-12 md:grid-cols-[1.08fr_0.92fr] md:px-8 md:py-16">
          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-[#D9DDD2] bg-white px-3.5 py-1.5 text-xs font-semibold text-ink shadow-sm">
              <span className="h-2 w-2 rounded-full bg-limeAccent" />
              Your AI-Powered Data Scientist
            </div>
            <h1 className="font-display text-5xl font-bold leading-[0.98] tracking-[-0.04em] text-ink sm:text-6xl lg:text-[68px]">
              Know When Your Data Goes <span className="text-[#507C00]">Wrong.</span>
            </h1>
            <p className="mt-5 max-w-lg text-sm leading-relaxed text-muted md:text-base">
              Monitor data sources for changes, trace quality issues to individual columns and test how your models perform on unseen data.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <Link href={user ? '/upload' : '/auth?mode=register'} className={buttonVariants({variant:"primary",size:"lg"})}>
                  {user ? 'Upload Dataset' : 'Start Free Trial'}
                  <ArrowRight className="h-4 w-4" />
                </Link>
              <a
                href="#process"
                className="inline-flex h-12 items-center gap-2.5 rounded-full border border-[#D8DBD2] bg-white px-5 text-sm font-semibold text-ink transition hover:bg-subtle"
              >
                <span className="flex h-6 w-6 items-center justify-center rounded-full border border-obsidian text-obsidian">
                  <Play className="h-3 w-3 fill-current" />
                </span>
                See 4-Step Flow
              </a>
              <Link href="/demo" className="rounded-full px-2 py-3 text-sm font-bold underline underline-offset-4">Try the demo</Link>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-5 text-xs font-medium text-muted">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-[#65A30D]" />
                Training-fold resampling
              </span>
              <span className="flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-[#65A30D]" />
                Original Files Never Overwritten
              </span>
              <span className="flex items-center gap-1.5">
                <Sparkles className="h-4 w-4 text-[#65A30D]" />
                No paid AI key required
              </span>
            </div>
          </div>

          {/* Right Hero Artwork */}
          <div className="relative">
            <div className="relative overflow-hidden rounded-[2rem] border border-[#E3E5DF] bg-[#ECEDE9] shadow-card">
              <Image width={960} height={880} priority sizes="(min-width: 1024px) 50vw, 100vw"
                src="/images/hero-data-sculpture.jpg"
                alt="DataDoctor AI minimalist 3D data intelligence sculpture"
                className="h-[380px] w-full object-cover object-center md:h-[440px]"
              />
              <div className="absolute bottom-4 left-4 right-4 flex items-center justify-between rounded-2xl border border-white/60 bg-white/85 px-4 py-3 backdrop-blur-md">
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-widest text-muted">
                    Active Capability {HERO_HIGHLIGHTS[slide].label} / 04
                  </div>
                  <div className="mt-0.5 text-xs font-bold text-ink">{HERO_HIGHLIGHTS[slide].title}</div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setSlide((s) => (s + 3) % 4)}
                    aria-label="Previous highlight"
                    className="flex h-8 w-8 items-center justify-center rounded-full border border-[#D4D7CE] bg-white text-ink hover:bg-obsidian hover:text-white"
                  >
                    <ArrowLeft className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setSlide((s) => (s + 1) % 4)}
                    aria-label="Next highlight"
                    className="flex h-8 w-8 items-center justify-center rounded-full border border-[#D4D7CE] bg-white text-ink hover:bg-obsidian hover:text-white"
                  >
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Tech Stack Trust Strip */}
      <section className="border-b border-[#E3E5DF] bg-white/60 py-6">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-6 px-4 md:px-8">
          <div className="text-xs font-semibold leading-snug text-muted">
            Powered by Verified
            <br />
            <span className="text-ink">Open-Source ML Engines</span>
          </div>
          <div className="flex flex-wrap items-center gap-6 text-sm font-bold tracking-tight text-[#2B2F36] sm:gap-10">
            <span>Scikit-learn</span>
            <span>XGBoost</span>
            <span>Fairlearn</span>
            <span>imbalanced-learn</span>
            <span>SHAP</span>
            <span>FastAPI</span>
          </div>
        </div>
      </section>

      {/* Core Engines Grid (4-Column Bento Cards) */}
      <section id="engines" className="mx-auto max-w-7xl px-4 py-16 md:px-8">
        <div className="grid gap-8 lg:grid-cols-[0.36fr_0.64fr] lg:items-start">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 text-xs font-bold text-ink">
              <span className="h-2.5 w-2.5 rounded-full bg-limeAccent" />
              Our Engines
            </div>
            <h2 className="font-display text-3xl font-bold leading-tight text-ink sm:text-4xl">
              End-to-End
              <br />
              Data Diagnostics.
            </h2>
            <p className="mt-3 text-xs leading-relaxed text-muted sm:text-sm">
              Trace quality scores to the columns behind them and compare training and validation metrics.
            </p>
            <div className="mt-6">
              <Link href={user ? '/dashboard' : '/auth?mode=register'} className={buttonVariants({variant:"lime",size:"md"})}>
                  Explore All Modules
                  <ArrowRight className="h-4 w-4" />
                </Link>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              {
                icon: Database,
                title: 'Safe Ingestion & Explorer',
                desc: 'Validates CSV, XLSX & JSON, detects duplicates via SHA-256, and paginates rows.',
                tag: 'Step 1–2',
                image: '/images/engine-ingestion.jpg',
                alt: 'Data ingestion vault and glowing verification prism',
              },
              {
                icon: HeartPulse,
                title: 'Transparent Health Profiling',
                desc: 'Scores completeness, duplicates, IQR/MAD outliers & schema consistency.',
                tag: '0–100 Index',
                image: '/images/engine-profiling.jpg',
                alt: 'Machine learning health gauge and anomaly calibration rings',
              },
              {
                icon: Scale,
                title: 'Imbalance & Fairness',
                desc: 'Inside-CV SMOTE/SMOTENC benchmarks plus Fairlearn DPD & EOD group checks.',
                tag: 'Fairlearn',
                image: '/images/engine-fairness.jpg',
                alt: 'Precision 3D balance sculpture representing dataset fairness',
              },
              {
                icon: BrainCircuit,
                title: 'ML Bias & Variance Lab',
                desc: 'Compare classification and regression models with learning curves and feature importance.',
                tag: '5+ Models',
                image: '/images/ai-orb-visual.jpg',
                alt: 'AI diagnostic core orb',
              },
            ].map((card) => {
              const Icon = card.icon;
              return (
                <div
                  key={card.title}
                  className="flex flex-col justify-between overflow-hidden rounded-3xl border border-[#E3E5DF] bg-white p-5 shadow-card transition hover:-translate-y-1"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-obsidian text-white">
                        <Icon className="h-4 w-4" />
                      </div>
                      <span className="rounded-full bg-subtle px-2.5 py-0.5 text-[10px] font-bold text-ink">
                        {card.tag}
                      </span>
                    </div>
                    <h3 className="mt-4 font-display text-sm font-bold text-ink">{card.title}</h3>
                    <p className="mt-1.5 text-[11px] leading-relaxed text-muted">{card.desc}</p>
                  </div>

                  <div className="mt-5 overflow-hidden rounded-2xl border border-[#ECEEE9] bg-canvas">
                    <Image width={480} height={320} sizes="(min-width: 768px) 25vw, 100vw"
                      src={card.image}
                      alt={card.alt}
                      className="h-32 w-full object-cover"
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Interactive Modules Showcase */}
      <section id="modules" className="mx-auto max-w-7xl px-4 pb-16 md:px-8">
        <div className="grid gap-8 lg:grid-cols-[0.34fr_0.66fr] lg:items-center">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 text-xs font-bold text-ink">
              <span className="h-2.5 w-2.5 rounded-full bg-limeAccent" />
              Optimization & Exports
            </div>
            <h2 className="font-display text-3xl font-bold leading-tight text-ink">
              Raw Data to
              <br />
              Real Impact.
            </h2>
            <p className="mt-3 text-xs leading-relaxed text-muted">
              Every fix is reversible, versioned, and transparently compared before you download a single row.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            {[
              {
                icon: Wand2,
                title: 'Optimization Studio',
                sub: 'Preview & Rollback Versions',
                dark: true,
              },
              {
                icon: GitCompare,
                title: 'Before & After Lab',
                sub: 'Inspect Trade-offs & CV Deltas',
                dark: false,
              },
              {
                icon: FileDown,
                title: 'Reports & Exports',
                sub: 'PDF · XLSX · CSV · JSON',
                dark: false,
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <Link
                  key={item.title}
                  href={user ? '/dashboard' : '/auth?mode=register'}
                  className={`group flex h-48 flex-col justify-between rounded-3xl border p-5 transition hover:-translate-y-1 ${
                    item.dark
                      ? 'border-obsidian bg-obsidian text-white shadow-obsidian'
                      : 'border-[#E3E5DF] bg-white text-ink shadow-card'
                  }`}
                >
                  <div
                    className={`flex h-10 w-10 items-center justify-center rounded-full ${
                      item.dark ? 'bg-limeAccent text-obsidian' : 'bg-obsidian text-white'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="flex items-end justify-between gap-2">
                    <div>
                      <div className="font-display text-sm font-bold">{item.title}</div>
                      <div className={`mt-0.5 text-[11px] ${item.dark ? 'text-slate-300' : 'text-muted'}`}>
                        {item.sub}
                      </div>
                    </div>
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border transition ${
                        item.dark
                          ? 'border-white/25 text-white group-hover:bg-limeAccent group-hover:text-obsidian'
                          : 'border-[#D5D8D0] text-ink group-hover:bg-obsidian group-hover:text-white'
                      }`}
                    >
                      <ArrowRight className="h-3.5 w-3.5" />
                    </span>
                  </div>
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      {/* Obsidian Dark Feature Banner */}
      <section className="mx-auto max-w-7xl px-4 pb-16 md:px-8">
        <div className="grid items-center gap-8 overflow-hidden rounded-[2rem] bg-obsidian p-8 text-white shadow-obsidian md:grid-cols-[1.05fr_1.1fr_0.85fr] md:p-12">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 text-xs font-semibold text-slate-300">
              <span className="h-2.5 w-2.5 rounded-full bg-limeAccent" />
              About DataDoctor AI
            </div>
            <h2 className="font-display text-4xl font-bold leading-[1.02]">
              Inspect.
              <br />
              Optimize.
              <br />
              <span className="text-limeAccent">Trust.</span>
            </h2>
            <p className="mt-4 text-xs leading-relaxed text-slate-300">
              Compare validation results, inspect group differences and review every transformation before saving a new version.
            </p>
            <div className="mt-6">
              <Link href={user ? '/dashboard' : '/auth?mode=register'} className={buttonVariants({variant:"lime",size:"sm"})}>
                  Launch Workspace
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
            </div>
          </div>

          <div className="flex justify-center">
            <Image width={288} height={288}
              src="/images/obsidian-torus.jpg"
              alt="Interlocking black and lime 3D torus sculpture"
              className="h-60 w-60 rounded-3xl object-cover md:h-72 md:w-72"
            />
          </div>

          <div className="space-y-6 border-t border-white/10 pt-6 md:border-l md:border-t-0 md:pl-8 md:pt-0">
            {[
              { stat: '6+', label: 'Analytical & ML Engines' },
              { stat: 'v0', label: 'Original File Preserved' },
              { stat: '4', label: 'Report Export Formats' },
            ].map((s) => (
              <div key={s.label}>
                <div className="font-display text-4xl font-bold text-white">{s.stat}</div>
                <div className="mt-0.5 text-xs text-slate-400">{s.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Simple 4-Step Process + Synchronized AI Flow Showcase */}
      <section id="process" className="mx-auto max-w-7xl px-4 pb-16 md:px-8">
        <div className="mb-8 flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 text-xs font-bold text-ink">
              <span className="h-2.5 w-2.5 rounded-full bg-limeAccent" />
              Our Process
            </div>
            <h2 className="font-display text-3xl font-bold leading-tight text-ink sm:text-4xl">
              A Simple 4-Step Process.
            </h2>
            <p className="mt-2 max-w-xl text-xs leading-relaxed text-muted sm:text-sm">
              Watch how DataDoctor AI transforms raw files into verified models—or click any step below to jump straight to that stage.
            </p>
          </div>
          <Link href={user ? '/upload' : '/auth?mode=register'} className={buttonVariants({variant:"primary",size:"sm"})}>
              Try Step 1 Now
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
        </div>

        <div className="grid gap-6 lg:grid-cols-[1.22fr_0.78fr] lg:items-stretch">
          {/* AI Generated Video Flow Player */}
          <div className="relative overflow-hidden rounded-[2rem] border border-[#DFE2DA] bg-[#EAECE6] shadow-card">
            <video
              ref={videoRef}
              src="/videos/process-flow.mp4"
              autoPlay
              loop
              muted={videoMuted}
              playsInline
              onTimeUpdate={handleVideoTimeUpdate}
              className="h-full min-h-[280px] w-full object-cover md:min-h-[380px]"
            />

            {/* Floating Glass Controls */}
            <div className="absolute right-4 top-4 flex items-center gap-2">
              <button
                type="button"
                onClick={togglePlay}
                aria-label={videoPlaying ? 'Pause workflow video' : 'Play workflow video'}
                className="flex h-9 w-9 items-center justify-center rounded-full border border-white/60 bg-white/85 text-ink shadow-sm backdrop-blur-md transition hover:bg-obsidian hover:text-limeAccent"
              >
                {videoPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5 fill-current" />}
              </button>
              <button
                type="button"
                onClick={toggleMute}
                aria-label={videoMuted ? 'Unmute workflow video' : 'Mute workflow video'}
                className="flex h-9 w-9 items-center justify-center rounded-full border border-white/60 bg-white/85 text-ink shadow-sm backdrop-blur-md transition hover:bg-obsidian hover:text-limeAccent"
              >
                {videoMuted ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
              </button>
            </div>

            {/* Bottom Live Step Pill + Progress Bar */}
            <div className="absolute bottom-4 left-4 right-4 rounded-2xl border border-white/60 bg-white/88 px-4 py-3 shadow-sm backdrop-blur-md">
              <div className="flex items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-2 font-bold text-ink">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-obsidian font-display text-[11px] text-limeAccent">
                    {PROCESS_STEPS[activeStepIdx].num}
                  </span>
                  <span>
                    Step {PROCESS_STEPS[activeStepIdx].num}: {PROCESS_STEPS[activeStepIdx].title}
                  </span>
                </div>
                <span className="hidden text-[11px] font-medium text-muted sm:inline">
                  {PROCESS_STEPS[activeStepIdx].desc}
                </span>
              </div>
              <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-[#DCE0D6]">
                <div
                  className="h-full rounded-full bg-obsidian transition-all duration-200"
                  style={{ width: `${Math.max(8, videoProgress)}%` }}
                />
              </div>
            </div>
          </div>

          {/* Synchronized Interactive 4-Step Cards */}
          <div className="flex flex-col justify-between gap-3">
            {PROCESS_STEPS.map((step, idx) => {
              const isActive = idx === activeStepIdx;
              return (
                <div
                  key={step.num}
                  className={`group flex cursor-pointer items-center justify-between gap-4 rounded-3xl border p-4 transition-all ${
                    isActive
                      ? 'border-obsidian bg-obsidian text-white shadow-obsidian'
                      : 'border-[#E3E5DF] bg-white text-ink shadow-card hover:border-obsidian/40'
                  }`}
                >
                  <button type="button" aria-pressed={isActive} onClick={() => jumpToStep(idx)} className="flex flex-1 items-start gap-3.5 text-left">
                    <span
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full font-display text-xs font-bold transition ${
                        isActive ? 'bg-limeAccent text-obsidian' : 'bg-obsidian text-limeAccent'
                      }`}
                    >
                      {step.num}
                    </span>
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="font-display text-sm font-bold">{step.title}</h3>
                        {isActive && (
                          <span className="rounded-full bg-limeAccent/20 px-2 py-0.5 text-[10px] font-bold text-limeAccent">
                            Playing
                          </span>
                        )}
                      </div>
                      <p className={`mt-0.5 text-[11px] leading-relaxed ${isActive ? 'text-slate-300' : 'text-muted'}`}>
                        {step.desc}
                      </p>
                    </div>
                  </button>
                  <Link
                    href={user ? step.href : '/auth?mode=register'}

                    aria-label={`Open ${step.title} module`}
                    className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border transition ${
                      isActive
                        ? 'border-white/25 text-white hover:bg-limeAccent hover:text-obsidian'
                        : 'border-[#D5D8D0] text-ink group-hover:bg-obsidian group-hover:text-white'
                    }`}
                  >
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl space-y-6 px-4 py-14 md:px-8" id="plans">
        <h2 className="font-display text-3xl font-bold tracking-tight">Plans for your data team</h2>
        <PlanList />
        <p className="text-sm text-muted">Monthly and annual prices in INR. Administrators manage monthly and annual access. No online checkout.</p>
        <div className="grid gap-8 border-t pt-8 md:grid-cols-2">
          <div>
            <h2 className="mb-3 font-display text-2xl font-bold">What changed in your database?</h2>
            <p className="text-sm leading-relaxed text-muted">Schedule checks on approved PostgreSQL, MySQL, MongoDB or file sources. Compare each scan with a baseline to spot schema changes, missing values and distribution shifts. Data Autopsy shows the evidence behind each incident and suggests what to check next.</p>
          </div>
          <div className="space-y-4 text-sm">
            <details><summary className="cursor-pointer font-bold">Does a scan change my table?</summary>
              <p className="mt-2">Scans use read-only access. They count rows and check a limited sample. Sampled checks can miss changes outside that sample.</p></details>
            <details><summary className="cursor-pointer font-bold">Can my database stay on a private network?</summary>
              <p className="mt-2">Yes. Run the API and monitoring worker within your network and approve a dedicated reader for your workspace.</p></details>
            <details><summary className="cursor-pointer font-bold">Can I undo a dataset optimization?</summary>
              <p className="mt-2">Preview the changes, save a new version, then use Rollback in Optimization Studio to return to an earlier version.</p></details>
          </div>
        </div>
      </section>

      {/* Bottom CTA Banner */}
      <section className="mx-auto max-w-7xl px-4 pb-16 md:px-8">
        <div className="flex flex-col items-start justify-between gap-6 rounded-[2rem] bg-obsidian p-8 text-white shadow-obsidian sm:flex-row sm:items-center md:p-10">
          <div>
            <h2 className="font-display text-2xl font-bold sm:text-3xl">
              Check Your First{' '}
              <span className="text-limeAccent">Dataset.</span>
            </h2>
            <p className="mt-1.5 text-xs text-slate-300">
              Start your DataDoctor trial. No payment details required.
            </p>
          </div>
          <Link href={user ? '/upload' : '/auth?mode=register'} className={buttonVariants({variant:"lime",size:"lg"})}>
              Get Started Now
              <ArrowRight className="h-4 w-4" />
            </Link>
        </div>
      </section>

      {/* Dark Footer */}
      <footer className="bg-obsidian py-10 text-slate-300">
        <div className="mx-auto flex max-w-7xl flex-col justify-between gap-6 px-4 sm:flex-row sm:items-center md:px-8">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-limeAccent text-obsidian">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <div className="font-display text-sm font-bold text-white">DataDoctor AI</div>
              <div className="text-[11px] text-slate-400">Profile · Diagnose · Optimize</div>
            </div>
          </div>
          <div className="flex flex-wrap gap-6 text-xs text-slate-400">
            <Link href="/dashboard" className="hover:text-white">
              Dashboard
            </Link>
            <Link href="/upload" className="hover:text-white">
              Upload
            </Link>
            <Link href="/diagnostics" className="hover:text-white">
              ML Diagnostics
            </Link>
            <Link href="/fairness" className="hover:text-white">
              Fairness
            </Link>
            <Link href="/reports" className="hover:text-white">
              Reports
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
