import { clsx } from 'clsx';

interface SkeletonProps {
  className?: string;
  rows?: number;
}

export function SkeletonLine({ className }: { className?: string }) {
  return (
    <div
      className={clsx(
        'animate-pulse bg-slate-200 dark:bg-slate-800 rounded',
        className
      )}
    />
  );
}

export default function Skeleton({ className, rows = 3 }: SkeletonProps) {
  return (
    <div className={clsx('space-y-3', className)} aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <SkeletonLine
          key={i}
          className={clsx('h-4 rounded', i === rows - 1 ? 'w-3/4' : 'w-full')}
        />
      ))}
    </div>
  );
}
