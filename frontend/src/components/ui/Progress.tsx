import { clsx } from 'clsx';

interface ProgressProps {
  value: number; // 0-100
  label?: string;
  showPercent?: boolean;
  color?: 'blue' | 'green' | 'yellow' | 'red';
  size?: 'sm' | 'md';
  className?: string;
}

const colorClasses = {
  blue: 'bg-primary-600 dark:bg-blue-500',
  green: 'bg-green-500 dark:bg-emerald-500',
  yellow: 'bg-amber-500 dark:bg-amber-400',
  red: 'bg-red-500 dark:bg-red-400',
};

export default function Progress({
  value,
  label,
  showPercent = true,
  color = 'blue',
  size = 'md',
  className,
}: ProgressProps) {
  const pct = Math.min(100, Math.max(0, value));

  return (
    <div className={clsx('w-full', className)}>
      {(label || showPercent) && (
        <div className="flex justify-between items-center mb-1">
          {label && <span className="text-xs text-slate-600 dark:text-slate-400">{label}</span>}
          {showPercent && (
            <span className="text-xs font-medium text-slate-700 dark:text-slate-200 ml-auto">
              {Math.round(pct)}%
            </span>
          )}
        </div>
      )}
      <div
        className={clsx(
          'w-full bg-slate-200/80 dark:bg-slate-800 rounded-full overflow-hidden',
          size === 'sm' ? 'h-1.5' : 'h-2.5'
        )}
      >
        <div
          className={clsx('h-full rounded-full transition-all duration-500', colorClasses[color])}
          style={{ width: `${pct}%` }}
          role="progressbar"
          aria-valuenow={pct}
          aria-valuemin={0}
          aria-valuemax={100}
        />
      </div>
    </div>
  );
}
