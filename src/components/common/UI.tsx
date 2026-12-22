import React from 'react';
import { clsx } from 'clsx';
import { Loader2, AlertCircle, Inbox } from 'lucide-react';

export function Badge({
  children,
  variant = 'neutral',
  className,
}: {
  children: React.ReactNode;
  variant?: 'neutral' | 'violet' | 'success' | 'warning' | 'danger' | 'info';
  className?: string;
}) {
  const styles: Record<string, string> = {
    neutral: 'bg-zinc-800/80 text-zinc-300 border-zinc-700/60',
    violet: 'bg-violet-500/15 text-violet-300 border-violet-500/30',
    success: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    warning: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    danger: 'bg-red-500/15 text-red-300 border-red-500/30',
    info: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
  };
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap',
        styles[variant],
        className
      )}
    >
      {children}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const low = (status || '').toLowerCase();
  if (low.includes('verified') || low.includes('matched') || low === 'accepted' || low === 'selected' || low === 'confirmed' || low === 'finalized' || low === 'published' || low === 'active') {
    return <Badge variant="success">{status}</Badge>;
  }
  if (low.includes('reject') || low.includes('declined') || low.includes('duplicate') || low.includes('mismatch') || low.includes('failed')) {
    return <Badge variant="danger">{status}</Badge>;
  }
  if (low.includes('resubmission') || low.includes('manual') || low.includes('pending') || low.includes('under review') || low.includes('self-declared') || low.includes('evidence required')) {
    return <Badge variant="warning">{status}</Badge>;
  }
  if (low.includes('analysis') || low.includes('shortlisted') || low.includes('applied') || low.includes('submitted')) {
    return <Badge variant="info">{status}</Badge>;
  }
  return <Badge variant="neutral">{status}</Badge>;
}

export function StatCard({
  label,
  value,
  sub,
  icon: Icon,
  accent = false,
}: {
  label: string;
  value: string | number;
  sub?: string;
  icon?: React.ComponentType<{ className?: string }>;
  accent?: boolean;
}) {
  return (
    <div className="sti-card p-4 flex flex-col justify-between gap-3 hover:border-zinc-700 transition-colors">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-zinc-400">{label}</span>
        {Icon && (
          <div
            className={clsx(
              'h-8 w-8 rounded-lg flex items-center justify-center border',
              accent
                ? 'bg-violet-500/15 border-violet-500/30 text-violet-300'
                : 'bg-elevated border-border text-zinc-400'
            )}
          >
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>
      <div>
        <div className="text-2xl font-semibold tracking-tight text-zinc-50">{value}</div>
        {sub && <p className="mt-1 text-xs text-zinc-500">{sub}</p>}
      </div>
    </div>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-zinc-50">{title}</h1>
        {description && <p className="text-sm text-zinc-400 mt-0.5">{description}</p>}
      </div>
      {actions && <div className="flex items-center gap-2 flex-wrap">{actions}</div>}
    </div>
  );
}

export function LoadingState({ label = 'Loading data...' }: { label?: string }) {
  return (
    <div className="sti-card p-10 flex flex-col items-center justify-center gap-2 text-zinc-400">
      <Loader2 className="h-5 w-5 animate-spin text-violet-400" />
      <span className="text-sm">{label}</span>
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 flex items-start gap-3 text-red-300">
      <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
      <div className="text-sm">{message}</div>
    </div>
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
    <div className="sti-card p-10 flex flex-col items-center justify-center text-center gap-2">
      <div className="h-10 w-10 rounded-xl bg-elevated border border-border flex items-center justify-center text-zinc-400 mb-1">
        <Inbox className="h-5 w-5" />
      </div>
      <h3 className="text-sm font-medium text-zinc-200">{title}</h3>
      <p className="text-xs text-zinc-500 max-w-md">{description}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}
