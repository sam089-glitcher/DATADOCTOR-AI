'use client';

import React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { AlertCircle, CheckCircle2, Info, AlertTriangle, Database, UploadCloud } from 'lucide-react';
import Link from 'next/link';
import { cn } from '@/lib/utils';

export const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 rounded-full font-semibold transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-limeAccent/60 disabled:cursor-not-allowed disabled:opacity-50',
  {
    variants: {
      variant: {
        primary: 'bg-obsidian text-white hover:bg-[#23262B] shadow-sm',
        lime: 'bg-limeAccent text-obsidian hover:bg-limeHover font-bold shadow-limeGlow',
        secondary: 'bg-subtle text-ink hover:bg-[#E1E4DD] border border-[#D8DBD2]',
        outline: 'border border-[#D5D8D0] bg-white text-ink hover:bg-[#F8F9F6] hover:border-[#B8BCB3]',
        ghost: 'bg-transparent text-muted hover:bg-subtle hover:text-ink',
        danger: 'bg-red-50 text-red-700 border border-red-200 hover:bg-red-100',
        success: 'bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-100',
      },
      size: {
        sm: 'h-9 px-4 text-xs',
        md: 'h-10 px-5 text-sm',
        lg: 'h-12 px-6 text-sm',
      },
    },
    defaultVariants: {
      variant: 'primary',
      size: 'md',
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export function Button({ className, variant, size, ...props }: ButtonProps) {
  return <button className={cn(buttonVariants({ variant, size }), className)} {...props} />;
}

export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn('min-w-0 rounded-xl border border-[#DBDFD7] bg-white shadow-sm', className)}
      {...props}
    />
  );
}

export function CardHeader({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('flex flex-col gap-1 border-b border-[#ECEEE9] px-6 py-4', className)} {...props} />;
}

export function CardTitle({ className, ...props }: React.HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={cn('font-display text-base font-bold tracking-tight text-ink', className)} {...props} />;
}

export function CardDescription({ className, ...props }: React.HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn('text-xs leading-relaxed text-muted', className)} {...props} />;
}

export function CardContent({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('p-6', className)} {...props} />;
}

const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-semibold tracking-tight',
  {
    variants: {
      variant: {
        default: 'bg-subtle text-[#3B4049] border border-[#DFE2DA]',
        primary: 'bg-[#DDF8A9] text-[#172008] border border-[#84CC16]/50 font-bold',
        obsidian: 'bg-obsidian text-limeAccent border border-obsidian',
        success: 'bg-emerald-50 text-emerald-800 border border-emerald-200',
        warning: 'bg-amber-50 text-amber-800 border border-amber-200',
        danger: 'bg-red-50 text-red-800 border border-red-200',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
);

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        'h-11 w-full rounded-2xl border border-[#D8DBD2] bg-[#FAFBF9] px-4 text-sm text-ink placeholder:text-[#8E94A0] focus:border-obsidian focus:bg-white focus:outline-none focus:ring-2 focus:ring-limeAccent/50 disabled:opacity-50',
        className
      )}
      {...props}
    />
  )
);
Input.displayName = 'Input';

export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, children, ...props }, ref) => (
    <select
      ref={ref}
      className={cn(
        'h-11 w-full rounded-2xl border border-[#D8DBD2] bg-[#FAFBF9] px-3.5 text-sm text-ink focus:border-obsidian focus:bg-white focus:outline-none focus:ring-2 focus:ring-limeAccent/50 disabled:opacity-50',
        className
      )}
      {...props}
    >
      {children}
    </select>
  )
);
Select.displayName = 'Select';

export function Label({ className, ...props }: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return <label className={cn('mb-1.5 block text-xs font-semibold text-[#2E3239]', className)} {...props} />;
}

export function Alert({
  tone = 'info',
  title,
  children,
  className,
}: {
  tone?: 'info' | 'success' | 'warning' | 'danger';
  title?: string;
  children: React.ReactNode;
  className?: string;
}) {
  const styles = {
    info: 'border-[#C7E782] bg-[#F5FBE8] text-[#1D2414]',
    success: 'border-emerald-200 bg-emerald-50 text-emerald-950',
    warning: 'border-amber-200 bg-amber-50 text-amber-950',
    danger: 'border-red-200 bg-red-50 text-red-950',
  };
  const iconColors = {
    info: 'text-[#4D7C0F]',
    success: 'text-emerald-600',
    warning: 'text-amber-600',
    danger: 'text-red-600',
  };
  const Icon =
    tone === 'success' ? CheckCircle2 : tone === 'warning' ? AlertTriangle : tone === 'danger' ? AlertCircle : Info;
  return (
    <div role={tone === 'danger' ? 'alert' : tone === 'success' ? 'status' : undefined}
      className={cn('flex gap-3 rounded-2xl border px-4 py-3 text-xs leading-relaxed', styles[tone], className)}>
      <Icon className={cn('mt-0.5 h-4 w-4 shrink-0', iconColors[tone])} />
      <div className="min-w-0 flex-1">
        {title && <div className="mb-0.5 font-bold">{title}</div>}
        <div>{children}</div>
      </div>
    </div>
  );
}

export function StatCard({
  label,
  value,
  sub,
  icon: Icon,
  tone = 'primary',
}: {
  label: string;
  value: string | number;
  sub?: string;
  icon: React.ComponentType<{ className?: string }>;
  tone?: 'primary' | 'success' | 'warning' | 'danger';
}) {
  const iconStyles = {
    primary: 'bg-obsidian text-limeAccent',
    success: 'bg-emerald-600 text-white',
    warning: 'bg-amber-500 text-obsidian',
    danger: 'bg-red-600 text-white',
  };
  return (
    <Card className="p-5 transition-transform duration-150 hover:-translate-y-0.5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold text-muted">{label}</p>
          <p className="mt-2 font-display text-3xl font-bold tracking-tight text-ink">{value}</p>
          {sub && <p className="mt-1 text-xs text-muted">{sub}</p>}
        </div>
        <div className={cn('flex h-10 w-10 shrink-0 items-center justify-center rounded-full shadow-sm', iconStyles[tone])}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
    </Card>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <Card className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-obsidian text-limeAccent shadow-sm">
        <Database className="h-6 w-6" />
      </div>
      <h3 className="mt-4 font-display text-lg font-bold text-ink">{title}</h3>
      <p className="mt-1.5 max-w-md text-xs leading-relaxed text-muted">{description}</p>
      {action && <div className="mt-6">{action}</div>}
    </Card>
  );
}

export function NoDatasetSelected() {
  return (
    <EmptyState
      title="No dataset selected yet"
      description="Upload a CSV, XLSX, or JSON dataset or pick an existing dataset in the top bar to start analyzing."
      action={
        <Link href="/upload">
          <Button variant="lime">
            <UploadCloud className="h-4 w-4" />
            Upload Dataset
          </Button>
        </Link>
      }
    />
  );
}
