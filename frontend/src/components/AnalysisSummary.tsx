import { AlertTriangle, BarChart2, Info } from 'lucide-react';
import type { Analysis, Claim } from '../types';
import Badge, { verdictLabel } from './ui/Badge';
import Progress from './ui/Progress';

interface AnalysisSummaryProps {
  analysis: Analysis;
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

function claimStats(claims: Claim[]): Array<[string, number]> {
  const counts: Record<string, number> = {};
  for (const c of claims) {
    const key = c.verdict || 'unverified';
    counts[key] = (counts[key] ?? 0) + 1;
  }
  const ordered = [
    ...VERDICT_ORDER.filter((v) => (counts[v] ?? 0) > 0),
    ...Object.keys(counts).filter((v) => !VERDICT_ORDER.includes(v) && counts[v] > 0),
  ];
  return ordered.map((v) => [v, counts[v]]);
}

function assessmentVariant(assessment?: string): Parameters<typeof Badge>[0]['variant'] {
  const lower = (assessment ?? '').toLowerCase();
  if (lower.includes('mostly supported') || lower === 'supported') return 'supported';
  if (lower.includes('disputed')) return 'disputed';
  if (lower.includes('mixed') || lower.includes('partial')) return 'partially_supported';
  if (lower.includes('insufficient') || lower.includes('unverified') || lower.includes('verification')) {
    return 'insufficient_evidence';
  }
  if (lower.includes('opinion') || lower.includes('prediction')) return 'opinion';
  return 'default';
}

export default function AnalysisSummary({ analysis }: AnalysisSummaryProps) {
  const claims = analysis.claims ?? [];
  const stats = claimStats(claims);
  const confidencePct =
    analysis.overall_confidence != null
      ? Math.round(analysis.overall_confidence * 100)
      : null;
  const emotionalPct =
    analysis.emotional_language_score != null
      ? Math.round(analysis.emotional_language_score * 100)
      : null;

  const verdictBadge = assessmentVariant(analysis.overall_assessment);
  const confidenceColor =
    confidencePct == null
      ? 'blue'
      : confidencePct >= 70
      ? 'green'
      : confidencePct >= 40
      ? 'yellow'
      : 'red';

  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-5 space-y-5">
      {/* Overall verdict & top metrics */}
      <div className="flex flex-wrap items-center gap-6">
        <div>
          <p className="text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider font-semibold mb-1.5">
            Overall Assessment
          </p>
          {analysis.overall_assessment ? (
            <Badge variant={verdictBadge} size="md">
              {verdictLabel(analysis.overall_assessment)}
            </Badge>
          ) : (
            <span className="text-sm text-slate-400 dark:text-slate-500">—</span>
          )}
        </div>

        {confidencePct !== null && (
          <div className="border-l border-slate-200 dark:border-slate-800 pl-5 min-w-[140px]">
            <p className="text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider font-semibold mb-1">
              Confidence Estimate
            </p>
            <div className="flex items-center gap-3">
              <p className="text-2xl font-bold text-slate-900 dark:text-slate-100 tabular-nums">
                {confidencePct}%
              </p>
              <div className="w-24">
                <Progress value={confidencePct} showPercent={false} color={confidenceColor} size="sm" />
              </div>
            </div>
          </div>
        )}

        <div className="border-l border-slate-200 dark:border-slate-800 pl-5">
          <p className="text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider font-semibold mb-1">
            Total Claims
          </p>
          <p className="text-2xl font-bold text-slate-900 dark:text-slate-100 tabular-nums">
            {claims.length}
          </p>
        </div>
      </div>

      {/* Claim count grid */}
      {stats.length > 0 && (
        <div>
          <div className="flex items-center gap-1.5 mb-2.5">
            <BarChart2 size={14} className="text-slate-400 dark:text-slate-500" />
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
              Claim Breakdown
            </p>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {stats.map(([verdict, count]) => (
              <div
                key={verdict}
                className="flex flex-col items-center justify-center bg-slate-50 dark:bg-slate-800/60 rounded-lg py-2.5 px-3 border border-slate-200/70 dark:border-slate-700/80"
              >
                <span className="text-lg font-bold text-slate-900 dark:text-slate-100 tabular-nums">
                  {count}
                </span>
                <Badge
                  variant={verdict as Parameters<typeof Badge>[0]['variant']}
                  className="mt-1"
                >
                  {verdictLabel(verdict)}
                </Badge>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Emotional language */}
      {emotionalPct !== null && (
        <div className="flex items-start gap-2.5 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/70 rounded-lg p-3.5">
          <AlertTriangle size={15} className="text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-amber-900 dark:text-amber-200">
              Emotional Language Score: {emotionalPct}%
            </p>
            <p className="text-xs text-amber-800 dark:text-amber-300/90 mt-0.5">
              {emotionalPct > 50
                ? 'This article uses significant emotional language. Consider this when evaluating claims.'
                : emotionalPct > 20
                ? 'Moderate level of emotional or persuasive framing detected.'
                : 'Low emotional framing detected; presentation is largely measured.'}
            </p>
          </div>
        </div>
      )}

      {/* Disclaimer */}
      <div className="flex items-start gap-2.5 bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800/70 rounded-lg p-3.5">
        <Info size={14} className="text-blue-600 dark:text-blue-400 shrink-0 mt-0.5" />
        <p className="text-xs text-blue-800 dark:text-blue-200 leading-relaxed">
          TruthLens uses AI to assist in claim verification. Results should be treated as a
          starting point for research, not a definitive verdict. Always consult primary sources.
        </p>
      </div>
    </div>
  );
}
