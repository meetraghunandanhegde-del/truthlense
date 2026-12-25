import { useMemo, useState } from 'react';
import { ExternalLink, Filter, Search, ShieldCheck, ArrowUpDown } from 'lucide-react';
import type { Claim, Source } from '../types';
import Card from './ui/Card';

interface SourcesExplorerProps {
  sources: Source[];
  claims: Claim[];
  onInspectClaim?: (claim: Claim) => void;
}

export function sourceCategoryLabel(sourceType?: string | null): string {
  const map: Record<string, string> = {
    government: 'Government',
    university_research: 'University/research',
    academic: 'University/research',
    fact_checking: 'Fact-checking organization',
    news_organization: 'News organization',
    news: 'News organization',
    industry_report: 'Industry report',
    blog_opinion: 'Blog/opinion',
    social: 'Blog/opinion',
    unknown: 'Unknown',
  };
  const key = (sourceType || 'unknown').toLowerCase();
  return map[key] || 'Unknown';
}

interface EnrichedSource {
  source: Source;
  categoryLabel: string;
  relationships: Set<string>;
  maxRelevance: number;
  affectedClaims: Claim[];
}

export default function SourcesExplorer({
  sources,
  claims,
  onInspectClaim,
}: SourcesExplorerProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [relationshipFilter, setRelationshipFilter] = useState<string>('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [sortBy, setSortBy] = useState<'quality' | 'relevance' | 'name'>('quality');

  // Cross-reference sources with claims & evidence items
  const enrichedSources: EnrichedSource[] = useMemo(() => {
    return sources.map((src) => {
      const srcDomain = (src.domain || '').toLowerCase();
      const srcUrl = (src.url || '').toLowerCase();
      const srcName = (src.name || src.title || '').toLowerCase();

      const relationships = new Set<string>();
      const affectedClaimIds = new Set<number>();
      const affectedClaims: Claim[] = [];
      let maxRelevance = 0;

      for (const claim of claims) {
        for (const ev of claim.evidence_items || []) {
          const evDomain = (ev.source_domain || ev.source?.domain || '').toLowerCase();
          const evUrl = (ev.source_url || ev.source?.url || '').toLowerCase();
          const evName = (ev.source_name || ev.source?.title || '').toLowerCase();

          const matches =
            (srcUrl && evUrl && srcUrl === evUrl) ||
            (srcDomain && evDomain && srcDomain === evDomain) ||
            (srcName && evName && srcName === evName);

          if (matches) {
            const rel =
              ev.relationship_type ||
              (ev.supports_claim === true
                ? 'supports'
                : ev.supports_claim === false
                ? 'contradicts'
                : 'neutral');
            relationships.add(rel);
            if (ev.relevance_score != null && ev.relevance_score > maxRelevance) {
              maxRelevance = ev.relevance_score;
            }
            if (!affectedClaimIds.has(claim.id)) {
              affectedClaimIds.add(claim.id);
              affectedClaims.push(claim);
            }
          }
        }
      }

      return {
        source: src,
        categoryLabel: sourceCategoryLabel(src.source_type),
        relationships,
        maxRelevance,
        affectedClaims,
      };
    });
  }, [sources, claims]);

  // Distinct categories present in this analysis
  const availableCategories = useMemo(() => {
    const set = new Set<string>();
    for (const item of enrichedSources) {
      set.add(item.categoryLabel);
    }
    return Array.from(set).sort();
  }, [enrichedSources]);

  // Filtered and sorted list
  const filtered = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    const list = enrichedSources.filter((item) => {
      const name = (item.source.name || item.source.title || '').toLowerCase();
      const domain = (item.source.domain || '').toLowerCase();
      const url = (item.source.url || '').toLowerCase();

      const matchesSearch = !q || name.includes(q) || domain.includes(q) || url.includes(q);
      const matchesRel =
        relationshipFilter === 'all' || item.relationships.has(relationshipFilter);
      const matchesCat =
        categoryFilter === 'all' || item.categoryLabel === categoryFilter;

      return matchesSearch && matchesRel && matchesCat;
    });

    list.sort((a, b) => {
      if (sortBy === 'quality') {
        return (b.source.credibility_score ?? 0) - (a.source.credibility_score ?? 0);
      }
      if (sortBy === 'relevance') {
        return b.maxRelevance - a.maxRelevance;
      }
      const nameA = (a.source.name || a.source.domain || '').toLowerCase();
      const nameB = (b.source.name || b.source.domain || '').toLowerCase();
      return nameA.localeCompare(nameB);
    });

    return list;
  }, [enrichedSources, searchTerm, relationshipFilter, categoryFilter, sortBy]);

  if (!sources || sources.length === 0) {
    return (
      <Card
        title="Sources Explorer"
        subtitle="Consulted publishers, research outlets, and domain credibility estimates"
      >
        <p className="text-sm text-slate-500 py-2">
          No external sources were retrieved during this analysis. Claims without independent coverage remain marked as unverified or insufficient evidence.
        </p>
      </Card>
    );
  }

  return (
    <Card
      title="Sources Explorer"
      subtitle="Search, filter, and inspect which claims are affected by each consulted source"
    >
      <div className="space-y-4">
        {/* Controls bar */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 no-print">
          {/* Search */}
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              aria-label="Search sources"
              placeholder="Search publisher or domain..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {/* Relationship Filter */}
          <div className="relative flex items-center">
            <Filter className="w-3.5 h-3.5 absolute left-3 text-slate-400 pointer-events-none" />
            <select
              aria-label="Filter by evidence relationship"
              value={relationshipFilter}
              onChange={(e) => setRelationshipFilter(e.target.value)}
              className="w-full pl-8 pr-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All relationships</option>
              <option value="supports">Supports claim</option>
              <option value="partially_supports">Partially supports</option>
              <option value="contradicts">Contradicts claim</option>
              <option value="neutral">Neutral / Contextual</option>
            </select>
          </div>

          {/* Category Filter */}
          <div>
            <select
              aria-label="Filter by source category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All source categories</option>
              {availableCategories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          {/* Sort */}
          <div className="relative flex items-center">
            <ArrowUpDown className="w-3.5 h-3.5 absolute left-3 text-slate-400 pointer-events-none" />
            <select
              aria-label="Sort sources"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as 'quality' | 'relevance' | 'name')}
              className="w-full pl-8 pr-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="quality">Sort by assistive quality</option>
              <option value="relevance">Sort by claim relevance</option>
              <option value="name">Sort alphabetically</option>
            </select>
          </div>
        </div>

        {/* Source Cards Grid */}
        {filtered.length === 0 ? (
          <div className="p-6 text-center rounded-xl border border-dashed border-slate-200 text-xs text-slate-500">
            No sources match the active filters.
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
            {filtered.map(({ source: src, categoryLabel, maxRelevance, affectedClaims }) => {
              const credScore = Math.round((src.credibility_score ?? 0.55) * 100);
              const isHigh = credScore >= 85;
              const isModerate = credScore >= 65 && credScore < 85;

              return (
                <div
                  key={src.id}
                  className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/40 hover:bg-slate-100/70 dark:hover:bg-slate-800/60 transition-colors flex flex-col justify-between gap-3"
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-semibold text-slate-600 dark:text-slate-300 bg-white dark:bg-slate-800 px-2 py-0.5 rounded border border-slate-200 dark:border-slate-700">
                        {categoryLabel}
                      </span>
                      <span
                        className={`text-[11px] px-2 py-0.5 rounded-full font-semibold ${
                          isHigh
                            ? 'bg-emerald-100 text-emerald-800'
                            : isModerate
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-slate-200 text-slate-700'
                        }`}
                      >
                        {credScore}% · {src.credibility_label || 'Estimated'}
                      </span>
                    </div>

                    <div>
                      <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-100 truncate">
                        {src.name || src.title || src.domain}
                      </h4>
                      {src.domain && (
                        <p className="text-xs text-slate-400 font-mono truncate">{src.domain}</p>
                      )}
                    </div>

                    {maxRelevance > 0 && (
                      <p className="text-[11px] text-slate-500">
                        Peak match relevance: <span className="font-mono font-semibold">{Math.round(maxRelevance * 100)}%</span>
                      </p>
                    )}

                    {/* Affected Claims */}
                    {affectedClaims.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1 pt-1">
                        <span className="text-[11px] text-slate-500 mr-0.5">Claims:</span>
                        {affectedClaims.map((c) => (
                          <button
                            key={c.id}
                            type="button"
                            onClick={() => onInspectClaim && onInspectClaim(c)}
                            title={`Inspect Claim #${c.claim_number}: ${c.text.slice(0, 80)}`}
                            className="text-[11px] font-semibold px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 hover:bg-blue-100 transition-colors"
                          >
                            #{c.claim_number}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  {src.url && (
                    <div className="pt-2 border-t border-slate-200/70 dark:border-slate-800 flex items-center justify-between">
                      <a
                        href={src.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs text-blue-600 hover:underline inline-flex items-center gap-1 font-medium"
                      >
                        Open source <ExternalLink size={11} />
                      </a>
                      <ShieldCheck size={13} className="text-slate-400" />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {/* Mandatory Assistive Source-Quality Disclaimer */}
        <p className="text-xs text-slate-500 pt-3 border-t border-slate-100 dark:border-slate-800">
          Source quality is an assistive estimate based on publisher type, transparency, recency, and available evidence. It is not an absolute ranking of truth.
        </p>
      </div>
    </Card>
  );
}
