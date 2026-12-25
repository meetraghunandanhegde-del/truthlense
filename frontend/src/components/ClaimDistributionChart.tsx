import { useEffect, useState } from 'react';
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  LabelList,
} from 'recharts';
import type { Claim } from '../types';
import { verdictLabel } from './ui/Badge';

interface ClaimDistributionChartProps {
  claims: Claim[];
}

const VERDICT_ORDER = [
  'supported',
  'mostly_supported',
  'partially_supported',
  'disputed',
  'unverified',
  'insufficient_evidence',
  'opinion',
  'prediction',
];

const VERDICT_COLORS: Record<string, string> = {
  supported: '#16a34a',
  mostly_supported: '#10b981',
  partially_supported: '#d97706',
  disputed: '#dc2626',
  unverified: '#64748b',
  insufficient_evidence: '#475569',
  opinion: '#7c3aed',
  prediction: '#2563eb',
};

const VERDICT_SYMBOLS: Record<string, string> = {
  supported: '✓',
  mostly_supported: '✓',
  partially_supported: '◐',
  disputed: '✕',
  unverified: '?',
  insufficient_evidence: '∅',
  opinion: '◇',
  prediction: '◔',
};

interface ChartEntry {
  name: string;
  verdict: string;
  value: number;
  pct: number;
  color: string;
  symbol: string;
}

function useIsDarkMode(): boolean {
  const [isDark, setIsDark] = useState(() =>
    typeof document !== 'undefined' ? document.documentElement.classList.contains('dark') : false
  );

  useEffect(() => {
    if (typeof document === 'undefined') return;
    const target = document.documentElement;
    const update = () => setIsDark(target.classList.contains('dark'));
    update();
    const observer = new MutationObserver(update);
    observer.observe(target, { attributes: true, attributeFilter: ['class'] });
    return () => observer.disconnect();
  }, []);

  return isDark;
}

function ChartTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ payload: ChartEntry }>;
}) {
  if (!active || !payload || payload.length === 0) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 shadow-lg text-xs">
      <div className="flex items-center gap-2 font-semibold text-slate-900 dark:text-slate-100">
        <span
          className="inline-block w-2.5 h-2.5 rounded-full shrink-0"
          style={{ backgroundColor: item.color }}
        />
        <span>{item.name}</span>
      </div>
      <p className="text-slate-600 dark:text-slate-300 mt-1">
        {item.value} {item.value === 1 ? 'claim' : 'claims'} ({item.pct}%)
      </p>
    </div>
  );
}

export default function ClaimDistributionChart({ claims }: ClaimDistributionChartProps) {
  const isDark = useIsDarkMode();

  const counts: Record<string, number> = {};
  for (const c of claims) {
    const key = c.verdict || 'unverified';
    counts[key] = (counts[key] ?? 0) + 1;
  }

  const total = claims.length;
  const orderedKeys = [
    ...VERDICT_ORDER.filter((v) => (counts[v] ?? 0) > 0),
    ...Object.keys(counts).filter((v) => !VERDICT_ORDER.includes(v) && counts[v] > 0),
  ];

  const data: ChartEntry[] = orderedKeys.map((verdict) => {
    const value = counts[verdict];
    return {
      name: verdictLabel(verdict),
      verdict,
      value,
      pct: total > 0 ? Math.round((value / total) * 100) : 0,
      color: VERDICT_COLORS[verdict] ?? '#64748b',
      symbol: VERDICT_SYMBOLS[verdict] ?? '•',
    };
  });

  if (data.length === 0) {
    return (
      <div className="flex items-center justify-center h-32 text-slate-500 dark:text-slate-400 text-sm">
        No claims to display.
      </div>
    );
  }

  const tickColor = isDark ? '#cbd5e1' : '#334155';
  const mutedTickColor = isDark ? '#94a3b8' : '#64748b';
  const gridColor = isDark ? '#334155' : '#e2e8f0';
  const sliceStroke = isDark ? '#0f172a' : '#ffffff';
  const barHeight = Math.max(130, data.length * 42 + 32);

  return (
    <div
      className="space-y-5"
      role="region"
      aria-label={`Verdict distribution across ${total} analyzed claims`}
    >
      {/* Donut chart with center total (no overlapping outer labels) */}
      <div className="relative">
        <ResponsiveContainer width="100%" height={220}>
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={58}
              outerRadius={90}
              paddingAngle={data.length > 1 ? 3 : 0}
              dataKey="value"
              nameKey="name"
              stroke={sliceStroke}
              strokeWidth={2}
              isAnimationActive={false}
            >
              {data.map((entry) => (
                <Cell key={entry.verdict} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip content={<ChartTooltip />} />
          </PieChart>
        </ResponsiveContainer>

        {/* Centered summary inside donut hole */}
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-bold text-slate-900 dark:text-slate-100 leading-none">
            {total}
          </span>
          <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400 mt-1">
            {total === 1 ? 'Claim' : 'Claims'}
          </span>
        </div>
      </div>

      {/* Accessible breakdown legend (color + symbol + count + %) */}
      <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2" aria-label="Verdict breakdown legend">
        {data.map((entry) => (
          <li
            key={entry.verdict}
            className="flex items-center justify-between gap-2 rounded-lg border border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/50 px-3 py-2 text-xs"
          >
            <div className="flex items-center gap-2 min-w-0">
              <span
                className="w-4 h-4 rounded flex items-center justify-center text-[10px] font-bold text-white shrink-0"
                style={{ backgroundColor: entry.color }}
                aria-hidden="true"
              >
                {entry.symbol}
              </span>
              <span className="font-medium text-slate-800 dark:text-slate-200 truncate">
                {entry.name}
              </span>
            </div>
            <span className="font-semibold text-slate-700 dark:text-slate-300 shrink-0 tabular-nums">
              {entry.value} <span className="text-slate-400 dark:text-slate-500 font-normal">({entry.pct}%)</span>
            </span>
          </li>
        ))}
      </ul>

      {/* Horizontal bar chart */}
      <div className="pt-2 border-t border-slate-100 dark:border-slate-800">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
          Claim Counts by Verdict
        </p>
        <ResponsiveContainer width="100%" height={barHeight}>
          <BarChart data={data} layout="vertical" margin={{ top: 4, right: 32, left: 4, bottom: 4 }}>
            <CartesianGrid stroke={gridColor} strokeDasharray="3 3" horizontal={false} />
            <XAxis
              type="number"
              allowDecimals={false}
              domain={[0, (dataMax: number) => Math.max(2, dataMax)]}
              tick={{ fontSize: 12, fill: mutedTickColor }}
              axisLine={{ stroke: gridColor }}
              tickLine={{ stroke: gridColor }}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={148}
              tick={{ fontSize: 12, fill: tickColor }}
              axisLine={{ stroke: gridColor }}
              tickLine={false}
            />
            <Tooltip
              content={<ChartTooltip />}
              cursor={{ fill: isDark ? 'rgba(148, 163, 184, 0.12)' : 'rgba(148, 163, 184, 0.14)' }}
            />
            <Bar dataKey="value" barSize={24} radius={[0, 6, 6, 0]} isAnimationActive={false}>
              {data.map((entry) => (
                <Cell key={entry.verdict} fill={entry.color} />
              ))}
              <LabelList
                dataKey="value"
                position="right"
                style={{ fill: tickColor, fontSize: 12, fontWeight: 600 }}
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
