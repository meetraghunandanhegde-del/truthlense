import { useState } from 'react';
import { clsx } from 'clsx';
import { ChevronDown, ChevronUp, AlertTriangle, ExternalLink, Eye } from 'lucide-react';
import type { Claim } from '../types';
import Badge, { verdictLabel } from './ui/Badge';
import Progress from './ui/Progress';

interface ClaimCardProps {
  claim: Claim;
  defaultOpen?: boolean;
  onInspect?: (claim: Claim) => void;
}

export default function ClaimCard({ claim, defaultOpen = false, onInspect }: ClaimCardProps) {
  const [expanded, setExpanded] = useState(defaultOpen);
  const [evidenceOpen, setEvidenceOpen] = useState(false);

  const confidencePct = Math.round((claim.confidence ?? 0.5) * 100);
  const confidenceColor =
    confidencePct >= 70 ? 'green' : confidencePct >= 40 ? 'yellow' : 'red';

  const evidenceItems = claim.evidence_items || [];
  const supportingCount = evidenceItems.filter(
    (e) => e.relationship_type === 'supports' || e.supports_claim === true
  ).length;
  const contradictingCount = evidenceItems.filter(
    (e) => e.relationship_type === 'contradicts' || e.supports_claim === false
  ).length;

  const isHighImportance = (claim.importance || '').toLowerCase() === 'high';

  return (
    <div
      className={clsx(
        'claim-card bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden transition-all duration-200 hover:border-slate-300 dark:hover:border-slate-700',
        isHighImportance && 'border-l-4 border-l-blue-600'
      )}
    >
      {/* Header */}
      <div className="px-5 py-4 flex items-start gap-3">
        {/* Claim number badge */}
        <span className="shrink-0 w-7 h-7 rounded-full bg-blue-100 dark:bg-blue-950/70 text-blue-700 dark:text-blue-300 text-xs font-bold flex items-center justify-center mt-0.5">
          #{claim.claim_number}
        </span>

        <div className="flex-1 min-w-0">
          {/* 1. Claim text */}
          <p className="text-sm sm:text-base font-semibold text-slate-900 dark:text-slate-100 leading-snug">
            {claim.text}
          </p>

          {/* 2. Verdict & Metadata Badges */}
          <div className="flex flex-wrap items-center gap-2 mt-2.5">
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
              <span className="inline-flex items-center gap-1 text-xs text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/50 border border-amber-200 dark:border-amber-800/70 rounded-full px-2.5 py-0.5 font-medium">
                <AlertTriangle size={11} />
                Emotional framing
              </span>
            )}
          </div>

          {/* 3. Confidence meter + Evidence count summary */}
          <div className="mt-3 flex flex-col sm:flex-row sm:items-center gap-3">
            <div className="flex-1 max-w-xs">
              <Progress
                value={confidencePct}
                label="Confidence estimate"
                color={confidenceColor}
                size="sm"
              />
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-2.5">
              <span>
                Supporting: <strong className="text-emerald-700 dark:text-emerald-400">{supportingCount}</strong>
              </span>
              <span>·</span>
              <span>
                Contradicting: <strong className="text-red-700 dark:text-red-400">{contradictingCount}</strong>
              </span>
            </div>
          </div>
        </div>

        {/* Controls */}
        <div className="flex items-center gap-1.5 shrink-0">
          {onInspect && (
              <button
                type="button"
                onClick={() => onInspect(claim)}
                className="px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-slate-800 transition-colors inline-flex items-center gap-1.5"
              >
              <Eye size={13} />
              <span className="hidden sm:inline">View evidence</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            aria-expanded={expanded}
            aria-label={expanded ? 'Collapse claim details' : 'Expand claim details'}
          >
            {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
          </button>
        </div>
      </div>

      {/* Expanded content */}
      {expanded && (
        <div className="border-t border-slate-100 dark:border-slate-800 px-5 pb-5 pt-3.5 space-y-4 bg-slate-50/40 dark:bg-slate-900/50">
          {/* 4. Explanation */}
          {claim.explanation && (
            <div className="bg-white dark:bg-slate-900 p-3.5 rounded-lg border border-slate-200/80 dark:border-slate-800">
              <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">
                Explanation
              </h4>
              <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
                {claim.explanation}
              </p>
            </div>
          )}

          {/* 5. Evidence controls & inline preview */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <button
                type="button"
                className="flex items-center gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300 uppercase tracking-wider hover:text-blue-600 dark:hover:text-blue-400 transition-colors"
                onClick={() => setEvidenceOpen(!evidenceOpen)}
                aria-expanded={evidenceOpen}
              >
                {evidenceOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                Evidence Snippets ({evidenceItems.length})
              </button>
              {onInspect && (
                <button
                  type="button"
                  onClick={() => onInspect(claim)}
                  className="text-xs text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 font-medium"
                >
                  Open Evidence Drawer &rarr;
                </button>
              )}
            </div>

            {evidenceOpen && (
              evidenceItems.length === 0 ? (
                <p className="text-xs text-slate-500 italic">
                  No matching coverage snippets were retrieved for this claim.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {evidenceItems.map((ev) => {
                    const isSupporting = ev.relationship_type === 'supports' || ev.supports_claim === true;
                    const isContradicting = ev.relationship_type === 'contradicts' || ev.supports_claim === false;
                    const sourceName = ev.source_name || ev.source_domain || ev.source?.domain || ev.source?.title || 'Independent Source';
                    const sourceUrl = ev.source_url || ev.source?.url;
                    const snippetText = ev.snippet || ev.content || 'Evidence snippet recorded during analysis.';

                    return (
                      <div
                        key={ev.id}
                        className={clsx(
                          'rounded-lg p-3.5 text-xs sm:text-sm border transition-all',
                          isSupporting
                            ? 'bg-emerald-50/80 dark:bg-emerald-950/35 border-emerald-200 dark:border-emerald-800/70'
                            : isContradicting
                            ? 'bg-red-50/80 dark:bg-red-950/35 border-red-200 dark:border-red-800/70'
                            : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-700'
                        )}
                      >
                        <div className="flex items-center justify-between gap-2 mb-1.5">
                          <span
                            className={clsx(
                              'text-xs font-semibold px-2 py-0.5 rounded-full inline-block',
                              isSupporting
                                ? 'bg-emerald-100 dark:bg-emerald-900/60 text-emerald-800 dark:text-emerald-200'
                                : isContradicting
                                ? 'bg-red-100 dark:bg-red-900/60 text-red-800 dark:text-red-200'
                                : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                            )}
                          >
                            {isSupporting ? '✓ Supports' : isContradicting ? '✕ Contradicts' : '◐ Partially supports'}
                          </span>
                          {ev.relevance_score != null && (
                            <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                              {Math.round(ev.relevance_score * 100)}% relevance
                            </span>
                          )}
                        </div>

                        <p className="text-slate-800 dark:text-slate-200 leading-relaxed">
                          &ldquo;{snippetText}&rdquo;
                        </p>

                        <div className="flex items-center gap-2 mt-2 pt-2 border-t border-slate-200/50 dark:border-slate-700/60">
                          <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                            Source: {sourceName}
                          </span>
                          {sourceUrl && (
                            <a
                              href={sourceUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-xs text-blue-600 dark:text-blue-400 hover:underline inline-flex items-center gap-1 font-medium"
                            >
                              Open original source <ExternalLink size={11} />
                            </a>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}
