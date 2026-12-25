import { AlertCircle, CheckCircle2, HeartPulse, Info, Quote, ShieldAlert } from 'lucide-react';
import type { LanguageSignal } from '../types';
import Badge from './ui/Badge';
import Card from './ui/Card';
import Progress from './ui/Progress';

interface LanguageAnalysisSectionProps {
  emotionalScore?: number | null;
  emotionalLabel?: string | null;
  signals?: LanguageSignal[];
}

function severityBadgeVariant(severity: string): 'low' | 'medium' | 'high' {
  const s = (severity || 'low').toLowerCase();
  if (s === 'high') return 'high';
  if (s === 'medium') return 'medium';
  return 'low';
}

function SeverityIcon({ severity }: { severity: string }) {
  const s = (severity || 'low').toLowerCase();
  if (s === 'high') return <ShieldAlert size={13} className="text-orange-600 dark:text-orange-400 shrink-0" />;
  if (s === 'medium') return <AlertCircle size={13} className="text-amber-600 dark:text-amber-400 shrink-0" />;
  return <Info size={13} className="text-slate-500 dark:text-slate-400 shrink-0" />;
}

export default function LanguageAnalysisSection({
  emotionalScore,
  emotionalLabel,
  signals = [],
}: LanguageAnalysisSectionProps) {
  const scorePct = Math.round((emotionalScore ?? 0) * 100);
  const toneLabel = emotionalLabel || 'Objective and measured tone';
  const scoreColor = scorePct >= 60 ? 'red' : scorePct >= 30 ? 'yellow' : 'green';

  return (
    <Card
      title="Language & Presentation Analysis"
      subtitle="Writing-style and emotional framing signals — evaluated separately from factual accuracy"
    >
      <div className="space-y-4">
        {/* Prominent mandatory disclaimer (Section 4.10) */}
        <div
          role="note"
          className="p-3.5 rounded-lg bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800/70 flex items-start gap-2.5 text-xs text-blue-900 dark:text-blue-200 leading-relaxed"
        >
          <Info size={15} className="text-blue-600 dark:text-blue-400 shrink-0 mt-0.5" />
          <p className="font-medium">
            Language signals describe presentation style. Emotional language does not prove that an article is false.
          </p>
        </div>

        {/* Summary tone bar */}
        <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800/50 space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-start gap-3">
              <HeartPulse className="w-5 h-5 text-amber-500 dark:text-amber-400 shrink-0 mt-0.5" />
              <div>
                <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                  Assessed Presentation Tone
                </p>
                <p className="text-sm font-bold text-slate-900 dark:text-slate-100 mt-0.5">
                  {toneLabel}
                </p>
              </div>
            </div>

            <div className="sm:text-right shrink-0">
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider block">
                Framing Density
              </span>
              <span className="text-lg font-bold text-slate-900 dark:text-slate-100 tabular-nums">
                {scorePct}%
              </span>
            </div>
          </div>

          <Progress value={scorePct} showPercent={false} color={scoreColor} size="sm" />
        </div>

        {/* Detected signals list */}
        {signals.length === 0 ? (
          <div className="p-4 rounded-xl border border-emerald-200 dark:border-emerald-800/70 bg-emerald-50/60 dark:bg-emerald-950/40 flex items-center gap-2.5 text-xs sm:text-sm text-emerald-800 dark:text-emerald-200">
            <CheckCircle2 size={16} className="text-emerald-600 dark:text-emerald-400 shrink-0" />
            <span>No strong sensationalist or manipulative framing signals were detected in this article.</span>
          </div>
        ) : (
          <div className="space-y-2.5">
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
              Detected Style Signals ({signals.length})
            </p>
            {signals.map((sig, idx) => (
              <div
                key={`${sig.signal_name}-${idx}`}
                className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/80 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <SeverityIcon severity={sig.severity} />
                    <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      {sig.signal_name}
                    </span>
                  </div>
                  <Badge variant={severityBadgeVariant(sig.severity)} size="sm">
                    {sig.severity} severity
                  </Badge>
                </div>

                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                  {sig.explanation}
                </p>

                {sig.example_phrase && (
                  <div className="flex items-start gap-2 bg-slate-50 dark:bg-slate-800/70 rounded-lg px-3 py-2 border border-slate-200/80 dark:border-slate-700 text-xs text-slate-700 dark:text-slate-200">
                    <Quote size={12} className="text-slate-400 dark:text-slate-500 shrink-0 mt-0.5" />
                    <span className="italic">&ldquo;{sig.example_phrase}&rdquo;</span>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </Card>
  );
}
