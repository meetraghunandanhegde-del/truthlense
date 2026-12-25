import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, ExternalLink, AlertCircle, Newspaper, Loader2, RefreshCw } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { api } from '../lib/api';
import { SUGGESTED_TOPICS } from '../lib/constants';

interface NewsArticle {
  title: string;
  description?: string;
  url?: string;
  source?: { id?: string; name?: string };
  source_name?: string;
  source_domain?: string;
  published_at?: string;
  publishedAt?: string;
  url_to_image?: string;
  urlToImage?: string;
  content?: string;
  author?: string;
}

function normalizeArticle(raw: NewsArticle): NewsArticle {
  let domain = raw.source_domain;
  if (!domain && raw.url) {
    try {
      domain = new URL(raw.url).hostname.replace(/^www\./, '');
    } catch {
      domain = '';
    }
  }
  return {
    ...raw,
    source_name: raw.source_name || raw.source?.name || domain || 'Unknown source',
    source_domain: domain,
    published_at: raw.published_at || raw.publishedAt,
    url_to_image: raw.url_to_image || raw.urlToImage,
  };
}

export default function SearchPage() {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<NewsArticle[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isDemo, setIsDemo] = useState(false);
  const [demoMessage, setDemoMessage] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [sortBy, setSortBy] = useState<'publishedAt' | 'relevancy' | 'popularity'>('publishedAt');
  const [language, setLanguage] = useState<string>('en');
  const [dateWindow, setDateWindow] = useState<'all' | '7d' | '30d'>('all');

  const computeFromDate = (windowVal: 'all' | '7d' | '30d'): string | undefined => {
    if (windowVal === 'all') return undefined;
    const days = windowVal === '7d' ? 7 : 30;
    const d = new Date(Date.now() - days * 86400 * 1000);
    return d.toISOString().slice(0, 10);
  };

  const handleSearch = async (q: string) => {
    if (!q.trim()) return;
    setIsLoading(true);
    setError(null);
    setHasSearched(true);
    try {
      const data = await api.searchNews(q.trim(), {
        sortBy,
        language,
        fromDate: computeFromDate(dateWindow),
      });
      setResults((data.articles || []).map(normalizeArticle));
      setIsDemo(!!data.demo);
      setDemoMessage(data.demo_message || '');
    } catch (err: any) {
      setError(err.message || 'Search failed. Is the backend running?');
      setResults([]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAnalyze = async (article: NewsArticle) => {
    setAnalyzing(article.title);
    try {
      const result = await api.analyzeSearchArticle({
        title: article.title,
        content: article.content || article.description || article.title,
        source_name: article.source_name || '',
        url: article.url || '',
        source_domain: article.source_domain,
        author: article.author,
        published_at: article.published_at,
      });
      navigate(`/app/analysis/${result.analysis_id}/progress`);
    } catch (err: any) {
      alert(`Failed to start analysis: ${err.message}`);
    } finally {
      setAnalyzing(null);
    }
  };

  const formatDate = (iso?: string) => {
    if (!iso) return '';
    try {
      return new Date(iso).toLocaleDateString(undefined, {
        month: 'short', day: 'numeric', year: 'numeric',
      });
    } catch { return iso; }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100 tracking-tight flex items-center gap-2">
          <Newspaper className="w-6 h-6 text-blue-600 dark:text-blue-400" />
          Search News
        </h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Search for news articles by topic and analyze their claims.
        </p>
      </div>

      {/* Search Input */}
      <Card>
        <div className="p-5 space-y-4">
          <div className="flex gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-3 w-4 h-4 text-slate-400" />
              <input
                type="text"
                placeholder="Search topics: AI, climate change, electric vehicles..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleSearch(query)}
                className="w-full pl-9 pr-3 py-2.5 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <Button
              onClick={() => handleSearch(query)}
              loading={isLoading}
              leftIcon={<Search className="w-4 h-4" />}
            >
              Search
            </Button>
          </div>

          {/* Filters: Date, Sort, Language */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <div>
              <label htmlFor="date-filter" className="block text-[11px] font-medium text-slate-500 dark:text-slate-400 mb-1">
                Date range
              </label>
              <select
                id="date-filter"
                value={dateWindow}
                onChange={(e) => setDateWindow(e.target.value as 'all' | '7d' | '30d')}
                className="w-full px-3 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="all">Any recent date</option>
                <option value="7d">Past 7 days</option>
                <option value="30d">Past 30 days</option>
              </select>
            </div>
            <div>
              <label htmlFor="sort-filter" className="block text-[11px] font-medium text-slate-500 dark:text-slate-400 mb-1">
                Sort by
              </label>
              <select
                id="sort-filter"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as 'publishedAt' | 'relevancy' | 'popularity')}
                className="w-full px-3 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="publishedAt">Most recent</option>
                <option value="relevancy">Relevancy</option>
                <option value="popularity">Popularity</option>
              </select>
            </div>
            <div>
              <label htmlFor="lang-filter" className="block text-[11px] font-medium text-slate-500 dark:text-slate-400 mb-1">
                Language
              </label>
              <select
                id="lang-filter"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full px-3 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="en">English (en)</option>
                <option value="es">Spanish (es)</option>
                <option value="fr">French (fr)</option>
                <option value="de">German (de)</option>
              </select>
            </div>
          </div>

          {/* Topic Chips */}
          <div className="flex flex-wrap gap-2">
            {SUGGESTED_TOPICS.map((topic) => (
              <button
                key={topic}
                onClick={() => { setQuery(topic); handleSearch(topic); }}
                className="px-3 py-1 text-xs font-medium rounded-full border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-blue-50 dark:hover:bg-blue-950/60 hover:border-blue-200 dark:hover:border-blue-800 hover:text-blue-700 dark:hover:text-blue-300 transition-colors"
              >
                {topic}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {/* Demo Banner */}
      {isDemo && demoMessage && (
        <div className="flex items-start gap-3 p-4 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/70">
          <AlertCircle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-semibold text-amber-900 dark:text-amber-200">Demo Mode Active</p>
            <p className="text-xs text-amber-700 dark:text-amber-300/90 mt-0.5">{demoMessage}</p>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <Card className="border-red-200 dark:border-red-800/70 bg-red-50 dark:bg-red-950/40">
          <div className="p-5 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-red-900 dark:text-red-200">Search failed</p>
              <p className="text-xs text-red-700 dark:text-red-300 mt-1">{error}</p>
              <Button size="sm" variant="outline" onClick={() => handleSearch(query)} className="mt-2 gap-1.5">
                <RefreshCw className="w-3.5 h-3.5" /> Retry
              </Button>
            </div>
          </div>
        </Card>
      )}

      {/* Loading Skeletons */}
      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 p-5 animate-pulse">
              <div className="flex gap-4">
                <div className="w-20 h-16 bg-slate-200 dark:bg-slate-800 rounded shrink-0" />
                <div className="flex-1 space-y-2.5">
                  <div className="h-3 bg-slate-200 dark:bg-slate-800 rounded w-1/4" />
                  <div className="h-4 bg-slate-200 dark:bg-slate-800 rounded w-3/4" />
                  <div className="h-3 bg-slate-200 dark:bg-slate-800 rounded w-full" />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Results */}
      {!isLoading && hasSearched && results.length === 0 && !error && (
        <Card className="p-12 text-center">
          <Newspaper className="w-10 h-10 text-slate-300 dark:text-slate-600 mx-auto mb-3" />
          <h3 className="text-base font-semibold text-slate-700 dark:text-slate-200">No articles found</h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Try a different search term or topic.</p>
        </Card>
      )}

      {!isLoading && results.length > 0 && (
        <div className="space-y-3">
          <p className="text-xs text-slate-500 dark:text-slate-400 font-medium">
            {results.length} article{results.length !== 1 ? 's' : ''} found
            {isDemo && <Badge variant="warning" className="ml-2">Demo Data</Badge>}
          </p>
          {results.map((article, idx) => (
            <Card key={idx} hover>
              <div className="p-5 flex flex-col sm:flex-row gap-4">
                {/* Thumbnail */}
                {article.url_to_image && (
                  <div className="shrink-0">
                    <img
                      src={article.url_to_image}
                      alt=""
                      className="w-20 h-16 object-cover rounded"
                      onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }}
                    />
                  </div>
                )}

                <div className="flex-1 min-w-0 space-y-2">
                  {/* Meta */}
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-medium text-blue-700 dark:text-blue-300 bg-blue-50 dark:bg-blue-950/60 px-2 py-0.5 rounded-full border border-blue-100 dark:border-blue-800/70">
                      {article.source_name || article.source_domain || 'Unknown source'}
                    </span>
                    {article.source_domain && (
                      <span className="text-xs font-mono text-slate-400 dark:text-slate-500">{article.source_domain}</span>
                    )}
                    {article.published_at && (
                      <span className="text-xs text-slate-400 dark:text-slate-500">{formatDate(article.published_at)}</span>
                    )}
                  </div>

                  {/* Title */}
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 leading-snug">
                    {article.title}
                  </h3>

                  {/* Description */}
                  {article.description && (
                    <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed line-clamp-2">
                      {article.description}
                    </p>
                  )}

                  {/* Actions */}
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <Button
                      size="sm"
                      loading={analyzing === article.title}
                      onClick={() => handleAnalyze(article)}
                      disabled={!!analyzing}
                    >
                      {analyzing === article.title ? 'Starting...' : 'Analyze this article'}
                    </Button>
                    {article.url && (
                      <a
                        href={article.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-medium rounded-lg border border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                      >
                        Open source <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
