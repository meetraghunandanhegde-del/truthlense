import { clsx } from 'clsx';
import type { ReactNode } from 'react';

type BadgeVariant =
  | 'supported'
  | 'mostly_supported'
  | 'partially_supported'
  | 'disputed'
  | 'unverified'
  | 'insufficient_evidence'
  | 'opinion'
  | 'prediction'
  | 'fact'
  | 'statistic'
  | 'low'
  | 'medium'
  | 'high'
  | 'default'
  | 'success'
  | 'danger'
  | 'warning'
  | 'neutral'
  | 'info';

interface BadgeProps {
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
  size?: 'sm' | 'md';
}

const variantClasses: Record<BadgeVariant, string> = {
  supported:
    'bg-green-100 text-green-800 border border-green-200 dark:bg-green-950/60 dark:text-green-300 dark:border-green-800/70',
  mostly_supported:
    'bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800/70',
  partially_supported:
    'bg-amber-100 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70',
  disputed:
    'bg-red-100 text-red-800 border border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800/70',
  unverified:
    'bg-slate-100 text-slate-700 border border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  insufficient_evidence:
    'bg-slate-200/80 text-slate-700 border border-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  opinion:
    'bg-violet-100 text-violet-800 border border-violet-200 dark:bg-violet-950/60 dark:text-violet-300 dark:border-violet-800/70',
  prediction:
    'bg-blue-100 text-blue-700 border border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800/70',
  fact:
    'bg-blue-100 text-blue-700 border border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800/70',
  statistic:
    'bg-indigo-100 text-indigo-700 border border-indigo-200 dark:bg-indigo-950/60 dark:text-indigo-300 dark:border-indigo-800/70',
  low:
    'bg-slate-100 text-slate-600 border border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  medium:
    'bg-amber-100 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70',
  high:
    'bg-orange-100 text-orange-800 border border-orange-200 dark:bg-orange-950/60 dark:text-orange-300 dark:border-orange-800/70',
  default:
    'bg-slate-100 text-slate-700 border border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  success:
    'bg-green-100 text-green-800 border border-green-200 dark:bg-green-950/60 dark:text-green-300 dark:border-green-800/70',
  danger:
    'bg-red-100 text-red-800 border border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800/70',
  warning:
    'bg-amber-100 text-amber-800 border border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800/70',
  neutral:
    'bg-slate-100 text-slate-600 border border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
  info:
    'bg-blue-100 text-blue-700 border border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800/70',
};

export function verdictLabel(verdict: string): string {
  const labels: Record<string, string> = {
    supported: 'Supported',
    mostly_supported: 'Mostly Supported',
    partially_supported: 'Partially Supported',
    disputed: 'Disputed',
    unverified: 'Unverified',
    insufficient_evidence: 'Insufficient Evidence',
    opinion: 'Opinion',
    prediction: 'Prediction',
  };
  return labels[verdict] ?? verdict;
}

export function Badge({ variant = 'default', children, className, size = 'sm' }: BadgeProps) {
  return (
    <span
      className={clsx(
        'inline-flex items-center font-medium rounded-full',
        size === 'sm' ? 'px-2.5 py-0.5 text-xs' : 'px-3 py-1 text-sm',
        variantClasses[variant] ?? variantClasses.default,
        className
      )}
    >
      {children}
    </span>
  );
}

export default Badge;
