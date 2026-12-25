import { useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Calendar,
  Check,
  Copy,
  ExternalLink,
  Info,
  MessageSquare,
  SearchCheck,
} from 'lucide-react';
import { checkForward } from '../api';
import type { FactCheckMatch, ForwardCheckResponse } from '../types';
import Badge from '../components/ui/Badge';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';

const MAX_FORWARD_CHARS = 15_000;

function formatReviewDate(raw?: string | null): string {
  if (!raw) return 'Date not listed';
  try {
    const d = new Date(raw);
    if (Number.isNaN(d.getTime())) return raw;
    return d.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  } catch {
    return raw;
  }
}

function ratingBadgeVariant(rating: string): 'supported' | 'disputed' | 'partially_supported' | 'neutral' {
  const r = (rating || '').toLowerCase();
  if (r.includes('false') || r.includes('fake') || r.includes('pants on fire') || r.includes('incorrect') || r.includes('fabricated')) {
    return 'disputed';
  }
  if (r.includes('true') && !r.includes('mostly') && !r.includes('partly') && !r.includes('half')) {
    return 'supported';
  }
  if (r.includes('misleading') || r.includes('mostly') || r.includes('partly') || r.includes('mixed') || r.includes('altered')) {
    return 'partially_supported';
  }
  return 'neutral';
}

function buildCopyText(res: ForwardCheckResponse): string {
  const lines: string[] = ['TruthLens — WhatsApp Forward Fact-Check Summary', ''];
  for (const claim of res.claims) {
    lines.push(`Claim #${claim.claim_number}: ${claim.claim_text}`);
    if (claim.status === 'matched' && claim.matches.length > 0) {
      for (const m of claim.matches) {
        lines.push(
          `  - [${m.match_label}] ${m.publisher} | Rating: ${m.rating} | Date: ${formatReviewDate(m.review_date)}`
        );
        if (m.url) lines.push(`    Link: ${m.url}`);
      }
    } else if (claim.status === 'no_match') {
      lines.push('  - No published fact-check found (does not mean true or false).');
    } else if (claim.notice) {
      lines.push(`  - ${claim.notice}`);
    }
    lines.push('');
  }
  lines.push(res.disclaimer);
  return lines.join('\n');
}

function MatchCard({ match }: { match: FactCheckMatch }) {
  return (
    <div
      className={`rounded-lg border p-3.5 space-y-2 ${
        match.is_same_claim
          ? 'bg-slate-50/70 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700'
          : 'bg-amber-50/60 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800/70'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            {match.publisher}
          </span>
          <Badge variant={ratingBadgeVariant(match.rating)} size="sm">
            {match.rating}
          </Badge>
          <Badge variant={match.is_same_claim ? 'supported' : 'warning'} size="sm">
            {match.match_label}
          </Badge>
        </div>

        <span className="inline-flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400">
          <Calendar size={12} />
          {formatReviewDate(match.review_date)}
        </span>
      </div>

      {!match.is_same_claim && match.mismatch_reason && (
        <div className="flex items-start gap-1.5 text-xs text-amber-800 dark:text-amber-300">
          <AlertTriangle size={13} className="shrink-0 mt-0.5" />
          <span>{match.mismatch_reason}</span>
        </div>
      )}

      <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
        <span className="font-medium text-slate-700 dark:text-slate-200">Reviewed claim: </span>
        {match.reviewed_claim}
      </p>

      {match.url && (
        <div>
          <a
            href={match.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 dark:text-blue-400 hover:underline"
          >
            Open fact-check <ExternalLink size={12} />
          </a>
        </div>
      )}
    </div>
  );
}

export default function ForwardCheckPage() {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ForwardCheckResponse | null>(null);
  const [copied, setCopied] = useState(false);

  async function handleSubmit() {
    setError(null);
    const cleaned = text.trim();
    if (!cleaned) {
      setError('Please paste a forwarded message to check.');
      return;
    }
    if (cleaned.length > MAX_FORWARD_CHARS) {
      setError(`Forwarded message exceeds maximum length (${MAX_FORWARD_CHARS.toLocaleString()} characters).`);
      return;
    }

    setLoading(true);
    try {
      const data = await checkForward(cleaned);
      setResult(data);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Could not check this message right now.';
      setError(msg);
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  async function handleCopy() {
    if (!result) return;
    const summary = buildCopyText(result);
    if (navigator?.clipboard?.writeText) {
      await navigator.clipboard.writeText(summary);
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100 tracking-tight flex items-center gap-2">
          <MessageSquare className="w-6 h-6 text-blue-600 dark:text-blue-400" />
          Check a Forward
        </h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Paste a WhatsApp forward or social message to extract up to 3 checkable claims and search published fact-checks.
        </p>
      </div>

      {/* Input box */}
      <Card>
        <div className="space-y-4">
          <div>
            <div className="flex justify-between items-center mb-1.5">
              <label
                htmlFor="forward-message-input"
                className="block text-sm font-medium text-slate-700 dark:text-slate-200"
              >
                Forwarded message
              </label>
              <span className="text-xs text-slate-400 dark:text-slate-500">
                {text.length.toLocaleString()} / {MAX_FORWARD_CHARS.toLocaleString()} characters
              </span>
            </div>
            <textarea
              id="forward-message-input"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste the forwarded WhatsApp message here..."
              rows={6}
              className="w-full px-3 py-2.5 border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 resize-y"
            />
          </div>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-red-200 dark:border-red-800/70 bg-red-50 dark:bg-red-950/40 px-3.5 py-2.5 text-xs sm:text-sm text-red-700 dark:text-red-300">
              <AlertCircle size={15} className="shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-2">
            <Button
              onClick={handleSubmit}
              loading={loading}
              leftIcon={<SearchCheck size={15} />}
            >
              Check Forward
            </Button>
            {(text || result) && (
              <Button
                variant="outline"
                onClick={() => {
                  setText('');
                  setResult(null);
                  setError(null);
                }}
              >
                Clear
              </Button>
            )}
          </div>
        </div>
      </Card>

      {/* Results */}
      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
                Fact-Check Lookup Results
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Checked {result.extracted_count} extracted {result.extracted_count === 1 ? 'claim' : 'claims'}
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleCopy}
              leftIcon={copied ? <Check size={14} className="text-emerald-600" /> : <Copy size={14} />}
            >
              {copied ? 'Copied!' : 'Copy result'}
            </Button>
          </div>

          {result.error_message && (
            <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 dark:border-amber-800/70 bg-amber-50 dark:bg-amber-950/40 p-4 text-xs sm:text-sm text-amber-900 dark:text-amber-200">
              <AlertTriangle size={16} className="shrink-0 mt-0.5 text-amber-600 dark:text-amber-400" />
              <span>{result.error_message}</span>
            </div>
          )}

          {result.claims.map((claim) => (
            <Card key={claim.claim_number}>
              <div className="space-y-3">
                <div className="flex items-start gap-3">
                  <span className="shrink-0 w-7 h-7 rounded-full bg-blue-100 dark:bg-blue-950/70 text-blue-700 dark:text-blue-300 text-xs font-bold flex items-center justify-center mt-0.5">
                    #{claim.claim_number}
                  </span>
                  <div className="flex-1 space-y-1.5">
                    <p className="text-sm sm:text-base font-semibold text-slate-900 dark:text-slate-100 leading-snug">
                      {claim.claim_text}
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <Badge variant="default" size="sm">
                        {claim.claim_type}
                      </Badge>
                      {claim.status === 'matched' && (
                        <Badge variant="info" size="sm">
                          {claim.matches.length} published {claim.matches.length === 1 ? 'review' : 'reviews'}
                        </Badge>
                      )}
                      {claim.status === 'no_match' && (
                        <Badge variant="neutral" size="sm">
                          No published fact-check found
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>

                {claim.status === 'matched' && (
                  <div className="space-y-2.5 pt-1">
                    {claim.matches.map((m, idx) => (
                      <MatchCard key={`${claim.claim_number}-${idx}`} match={m} />
                    ))}
                  </div>
                )}

                {claim.status === 'no_match' && (
                  <div className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 p-3.5 text-xs text-slate-600 dark:text-slate-300">
                    <p className="font-semibold text-slate-800 dark:text-slate-100">
                      No published fact-check found
                    </p>
                    <p className="mt-0.5">
                      No published fact-check found does not mean this claim is true or false. Consider checking primary official sources before sharing.
                    </p>
                  </div>
                )}

                {claim.status === 'api_error' && claim.notice && (
                  <div className="rounded-lg border border-amber-200 dark:border-amber-800/70 bg-amber-50/70 dark:bg-amber-950/30 p-3 text-xs text-amber-800 dark:text-amber-300">
                    {claim.notice}
                  </div>
                )}
              </div>
            </Card>
          ))}

          <div className="flex items-start gap-2.5 rounded-xl border border-blue-200 dark:border-blue-800/70 bg-blue-50 dark:bg-blue-950/40 p-3.5 text-xs text-blue-800 dark:text-blue-200 leading-relaxed">
            <Info size={14} className="shrink-0 mt-0.5 text-blue-600 dark:text-blue-400" />
            <span>{result.disclaimer}</span>
          </div>
        </div>
      )}
    </div>
  );
}
