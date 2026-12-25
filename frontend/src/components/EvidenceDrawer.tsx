import { useEffect } from 'react';
import { clsx } from 'clsx';
import { X, ExternalLink, ShieldCheck, Scale, AlertTriangle, FileText, Clock, Info } from 'lucide-react';
import type { Claim, Source } from '../types';
import Badge, { verdictLabel } from './ui/Badge';
import Progress from './ui/Progress';
import { sourceCategoryLabel } from './SourcesExplorer';

interface EvidenceDrawerProps {
  claim: Claim | null;
  sources?: Source[];
  retrievedAt?: string | null;
  onClose: () => void;
}

function formatShortDate(iso?: string | null): string | null {
  if (!iso) return null;
  try {
    return new Date(iso).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  } catch {
    return null;
  }
}

export default function EvidenceDrawer({
  claim,
  sources = [],
  retrievedAt,
  onClose,
}: EvidenceDrawerProps) {
  useEffect(() => {
    if (!claim) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [claim, onClose]);

  if (!claim) return null;

  const confidencePct = Math.round((claim.confidence ?? 0.5) * 100);
  const retrievedDisplay = formatShortDate(retrievedAt);

  const matchSourceRecord = (domain?: string, url?: string, name?: string): Source | undefined => {
    const d = (domain || '').toLowerCase();
    const u = (url || '').toLowerCase();
    const n = (name || '').toLowerCase();
    return sources.find(
      (s) =>
        (u && s.url && s.url.toLowerCase() === u) ||
        (d && s.domain && s.domain.toLowerCase() === d) ||
        (n && s.name && s.name.toLowerCase() === n)
    );
  };

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-40 bg-slate-900/40 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Drawer (full-screen sheet on mobile, right-side drawer on desktop) */}
      <div
        className={clsx(
          'fixed inset-y-0 right-0 z-50 w-full sm:max-w-xl bg-white dark:bg-slate-900 shadow-2xl flex flex-col',
          'transform transition-transform duration-300 ease-in-out'
        )}
        role="dialog"
        aria-modal="true"
        aria-label={`Evidence for claim ${claim.claim_number}`}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 sm:px-6 py-4 border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900">
          <div>
            <div className="flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-blue-100 text-blue-700 font-bold text-xs flex items-center justify-center">
                #{claim.claim_number}
              </span>
              <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
                Evidence &amp; Citations
              </h2>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Retrieved source snippets, quality estimates, and original links
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800 hover:text-slate-700 transition-colors"
            aria-label="Close drawer"
          >
            <X size={18} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto px-5 sm:px-6 py-5 space-y-5">
          {/* Exact Claim (Visual priority #1) */}
          <div className="bg-slate-50 dark:bg-slate-800/60 rounded-xl p-4 border border-slate-200 dark:border-slate-700 space-y-3">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-blue-600" />
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Exact Claim
              </span>
            </div>
            <p className="text-sm sm:text-base font-semibold text-slate-900 dark:text-slate-100 leading-snug">
              &ldquo;{claim.text}&rdquo;
            </p>
            <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-200 dark:border-slate-700">
              <Badge variant={claim.verdict as Parameters<typeof Badge>[0]['variant']}>
                {verdictLabel(claim.verdict)}
              </Badge>
              <Badge variant={claim.claim_type as Parameters<typeof Badge>[0]['variant']}>
                {claim.claim_type}
              </Badge>
              <Badge variant={claim.importance as Parameters<typeof Badge>[0]['variant']}>
                {claim.importance} importance
              </Badge>
              {claim.emotional_flag && (
                <span className="inline-flex items-center gap-1 text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-full px-2 py-0.5 font-medium">
                  <AlertTriangle size={11} /> Emotional framing
                </span>
              )}
            </div>
          </div>

          {/* Confidence Estimate */}
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
            <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <Scale size={14} className="text-slate-500" />
              Confidence Estimate
            </h3>
            <Progress
              value={confidencePct}
              label={`${confidencePct}% Estimated Confidence`}
              color={confidencePct >= 70 ? 'green' : confidencePct >= 40 ? 'yellow' : 'red'}
              size="md"
            />
            <p className="text-xs text-slate-500 mt-2 leading-relaxed">
              Confidence is an assistive estimate based on evidence relevance, source agreement, and publisher transparency — not absolute certainty.
            </p>
          </div>

          {/* Explanation */}
          {claim.explanation && (
            <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
              <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
                Plain-Language Explanation
              </h3>
              <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
                {claim.explanation}
              </p>
            </div>
          )}

          {/* Evidence items */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wider flex items-center gap-1.5">
              <ShieldCheck size={14} className="text-blue-600" />
              Retrieved Evidence ({claim.evidence_items?.length ?? 0} item{(claim.evidence_items?.length ?? 0) === 1 ? '' : 's'})
            </h3>

            {!claim.evidence_items || claim.evidence_items.length === 0 ? (
              <div className="text-center py-8 px-4 rounded-xl border border-dashed border-slate-200 dark:border-slate-700 text-slate-500 text-xs">
                No matching external evidence snippets were retrieved for this claim. Unverified or insufficient-evidence claims should be checked manually via authoritative primary sources.
              </div>
            ) : (
              <div className="space-y-3">
                {claim.evidence_items.map((ev, idx) => {
                  const relType =
                    ev.relationship_type ||
                    (ev.supports_claim === true
                      ? 'supports'
                      : ev.supports_claim === false
                      ? 'contradicts'
                      : 'neutral');
                  const isSupporting = relType === 'supports';
                  const isPartial = relType === 'partially_supports';
                  const isContradicting = relType === 'contradicts';

                  const sourceName =
                    ev.source_name || ev.source_domain || ev.source?.domain || ev.source?.title || 'Unknown publisher';
                  const sourceDomain = ev.source_domain || ev.source?.domain || '';
                  const sourceUrl = ev.source_url || ev.source?.url || '';
                  const snippetText = ev.snippet || ev.content || 'Evidence snippet recorded during analysis.';

                  const matchedSrc = matchSourceRecord(sourceDomain, sourceUrl, sourceName);
                  const categoryLabel = sourceCategoryLabel(matchedSrc?.source_type);
                  const qualityPct =
                    matchedSrc?.credibility_score != null
                      ? Math.round(matchedSrc.credibility_score * 100)
                      : null;
                  const pubDate = formatShortDate(ev.source?.published_at);
                  const citationId = `C${claim.claim_number}-E${idx + 1}`;

                  return (
                    <div
                      key={ev.id}
                      className={clsx(
                        'rounded-xl p-4 border text-xs sm:text-sm transition-all space-y-2.5',
                        isSupporting
                          ? 'bg-emerald-50/70 border-emerald-200'
                          : isContradicting
                          ? 'bg-red-50/70 border-red-200'
                          : isPartial
                          ? 'bg-amber-50/60 border-amber-200'
                          : 'bg-slate-50 border-slate-200'
                      )}
                    >
                      {/* Top row: citation ID + relationship + relevance */}
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700">
                            [{citationId}]
                          </span>
                          <span
                            className={clsx(
                              'text-xs font-semibold px-2.5 py-0.5 rounded-full inline-block',
                              isSupporting
                                ? 'bg-emerald-100 text-emerald-800'
                                : isContradicting
                                ? 'bg-red-100 text-red-800'
                                : isPartial
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-slate-200 text-slate-700'
                            )}
                          >
                            {isSupporting
                              ? '✓ Supports'
                              : isContradicting
                              ? '✕ Contradicts'
                              : isPartial
                              ? '◐ Partially supports'
                              : '∼ Neutral'}
                          </span>
                        </div>
                        {ev.relevance_score != null && (
                          <span className="text-xs font-mono text-slate-500">
                            Relevance: {Math.round(ev.relevance_score * 100)}%
                          </span>
                        )}
                      </div>

                      {/* Verbatim Evidence Snippet */}
                      <p className="text-slate-800 leading-relaxed italic">
                        &ldquo;{snippetText}&rdquo;
                      </p>

                      {/* Publisher metadata */}
                      <div className="pt-2.5 border-t border-slate-200/70 space-y-1.5 text-xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div>
                            <span className="font-semibold text-slate-800">{sourceName}</span>
                            {sourceDomain && (
                              <span className="text-slate-500 font-mono ml-1.5">({sourceDomain})</span>
                            )}
                          </div>
                          <span className="px-2 py-0.5 rounded bg-white border border-slate-200 text-[11px] font-medium text-slate-700">
                            {categoryLabel}
                          </span>
                        </div>

                        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-500">
                          {qualityPct !== null && (
                            <span>
                              Assistive quality: <strong className="text-slate-700">{qualityPct}%</strong>
                              {matchedSrc?.credibility_label ? ` (${matchedSrc.credibility_label})` : ''}
                            </span>
                          )}
                          <span>Published: {pubDate ?? 'Not provided by source'}</span>
                          {retrievedDisplay && (
                            <span className="inline-flex items-center gap-1">
                              <Clock size={10} /> Retrieved: {retrievedDisplay}
                            </span>
                          )}
                        </div>

                        {sourceUrl && (
                          <div className="pt-1">
                            <a
                              href={sourceUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-slate-300 text-xs font-medium text-blue-600 hover:bg-blue-50 transition-colors"
                            >
                              Open original source <ExternalLink size={12} />
                            </a>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Mandatory Source Quality Explanation */}
          <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-start gap-2 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
            <Info size={14} className="text-slate-400 shrink-0 mt-0.5" />
            <p>
              Source quality is an assistive estimate based on publisher type, transparency, recency, and available evidence. It is not an absolute ranking of truth.
            </p>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold rounded-lg bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-300 transition-colors"
          >
            Close Evidence Drawer
          </button>
        </div>
      </div>
    </>
  );
}
