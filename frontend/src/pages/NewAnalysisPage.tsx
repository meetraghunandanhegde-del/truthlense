import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Link2, FileText, Newspaper, Search, AlertCircle } from 'lucide-react';
import { clsx } from 'clsx';
import Button from '../components/ui/Button';
import { analyzeUrl, analyzeText, analyzeSample } from '../api';
import { SAMPLE_ARTICLES } from '../lib/constants';

type Tab = 'search' | 'url' | 'text' | 'sample';

const MAX_ARTICLE_CHARACTERS = 50_000;

function isValidUrl(s: string) {
  try {
    const u = new URL(s);
    if (u.protocol !== 'http:' && u.protocol !== 'https:') return false;
    const host = u.hostname.toLowerCase();
    if (!host || host === 'localhost' || host === '127.0.0.1' || host === '0.0.0.0' || host === '::1') {
      return false;
    }
    if (host.endsWith('.local') || !host.includes('.')) return false;
    return true;
  } catch {
    return false;
  }
}

export default function NewAnalysisPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const initialMode = searchParams.get('mode');
  const [tab, setTab] = useState<Tab>(
    initialMode === 'sample' || initialMode === 'text' || initialMode === 'url' ? initialMode : 'url'
  );
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [sourceName, setSourceName] = useState('');
  const [loading, setLoading] = useState(false);
  const [sampleLoading, setSampleLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const m = searchParams.get('mode');
    if (m === 'sample' || m === 'text' || m === 'url') {
      setTab(m);
    }
  }, [searchParams]);

  const tabs: { id: Tab; label: string; icon: typeof Link2 }[] = [
    { id: 'search', label: 'Search News', icon: Search },
    { id: 'url', label: 'Paste URL', icon: Link2 },
    { id: 'text', label: 'Paste Text', icon: FileText },
    { id: 'sample', label: 'Samples', icon: Newspaper },
  ];

  async function handleUrl() {
    setError(null);
    if (!url.trim()) return setError('Please enter a URL.');
    if (!isValidUrl(url.trim())) {
      return setError('Please enter a valid public URL starting with http:// or https://');
    }
    setLoading(true);
    try {
      const { analysis_id } = await analyzeUrl(url.trim());
      navigate(`/app/analysis/${analysis_id}/progress`);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Failed to start analysis. Please try again.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleText() {
    setError(null);
    const trimmed = content.trim();
    if (!trimmed) return setError('Please paste the article text.');
    if (trimmed.length < 100) return setError('Content is too short (minimum 100 characters).');
    if (trimmed.length > MAX_ARTICLE_CHARACTERS) {
      return setError(
        `Article content exceeds the maximum supported length (${MAX_ARTICLE_CHARACTERS.toLocaleString()} characters).`
      );
    }
    setLoading(true);
    try {
      const { analysis_id } = await analyzeText(
        title.trim() || 'Untitled Article',
        trimmed,
        sourceName.trim() || undefined
      );
      navigate(`/app/analysis/${analysis_id}/progress`);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Failed to start analysis. Please try again.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleSample(id: string) {
    setError(null);
    setSampleLoading(id);
    try {
      const { analysis_id } = await analyzeSample(id);
      navigate(`/app/analysis/${analysis_id}/progress`);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Failed to start sample analysis.';
      setError(msg);
    } finally {
      setSampleLoading(null);
    }
  }

  return (
    <div className="max-w-2xl mx-auto py-2">
      <div className="mb-8">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-400 dark:text-slate-500 mb-2">Verification workspace</p>
        <h2 className="text-2xl font-semibold text-slate-900 dark:text-slate-100 tracking-tight">Analyze an article</h2>
        <p className="text-slate-500 dark:text-slate-400 mt-1.5 text-sm">Add an article in the format that works best for you.</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-slate-100/80 dark:bg-slate-800/80 p-1 rounded-lg mb-6 border border-slate-200/70 dark:border-slate-700">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => { setTab(id); setError(null); if (id === 'search') navigate('/app/search'); }}
            className={clsx(
              'flex-1 flex items-center justify-center gap-1.5 py-2 px-2 rounded-md text-xs font-medium transition-colors',
              tab === id
                ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 shadow-sm'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
            )}
          >
            <Icon size={13} />
            <span className="hidden sm:inline">{label}</span>
          </button>
        ))}
      </div>

      {error && (
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800/70 rounded-lg px-4 py-3 mb-5 text-sm text-red-700 dark:text-red-300">
          <div className="flex items-start gap-2">
            <AlertCircle size={15} className="mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
          {tab === 'url' && (
            <button
              type="button"
              onClick={() => { setTab('text'); setError(null); }}
              className="text-xs font-semibold underline shrink-0 text-red-800 dark:text-red-200 hover:opacity-80"
            >
              Switch to Paste Text
            </button>
          )}
        </div>
      )}

      {/* URL tab */}
      {tab === 'url' && (
        <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-[0_1px_2px_rgba(15,23,42,0.03)] p-6 sm:p-7 space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">Article URL</label>
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com/article"
              className="w-full px-3 py-2.5 border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              onKeyDown={(e) => e.key === 'Enter' && handleUrl()}
            />
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Paste any publicly accessible article URL. Note: some sites or paywalls block automated extraction — you can paste article text manually if blocked.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button onClick={handleUrl} loading={loading} leftIcon={<Link2 size={15} />} className="w-full sm:w-auto">
              Analyze URL
            </Button>
            {url && (
              <Button variant="outline" onClick={() => { setUrl(''); setError(null); }}>
                Clear
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Text tab */}
      {tab === 'text' && (
        <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-[0_1px_2px_rgba(15,23,42,0.03)] p-6 sm:p-7 space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">Article Title <span className="text-slate-400 dark:text-slate-500">(optional)</span></label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Scientists discover new species in deep ocean"
              className="w-full px-3 py-2.5 border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-200 mb-1.5">Source Name <span className="text-slate-400 dark:text-slate-500">(optional)</span></label>
            <input
              type="text"
              value={sourceName}
              onChange={(e) => setSourceName(e.target.value)}
              placeholder="e.g. BBC News"
              className="w-full px-3 py-2.5 border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>
          <div>
            <div className="flex justify-between items-center mb-1.5">
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-200">Article Content</label>
              <span
                className={clsx(
                  'text-xs',
                  content.length > MAX_ARTICLE_CHARACTERS
                    ? 'text-red-600 dark:text-red-400 font-semibold'
                    : 'text-slate-400 dark:text-slate-500'
                )}
              >
                {content.length.toLocaleString()} / {MAX_ARTICLE_CHARACTERS.toLocaleString()} characters
              </span>
            </div>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Paste the full article text here…"
              rows={10}
              className="w-full px-3 py-2.5 border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-y"
            />
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Minimum 100 characters, maximum {MAX_ARTICLE_CHARACTERS.toLocaleString()} characters.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button onClick={handleText} loading={loading} leftIcon={<FileText size={15} />} className="w-full sm:w-auto">
              Analyze Text
            </Button>
            {(content || title || sourceName) && (
              <Button variant="outline" onClick={() => { setContent(''); setTitle(''); setSourceName(''); setError(null); }}>
                Clear
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Sample tab */}
      {tab === 'sample' && (
        <div className="space-y-4">
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Try TruthLens on one of these clearly labeled sample demo articles (fictional/illustrative demo content).
          </p>
          {SAMPLE_ARTICLES.map((article) => (
            <div key={article.id} className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-[0_1px_2px_rgba(15,23,42,0.03)] p-5 flex gap-4">
              <div className="flex-1 min-w-0">
                <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100 mb-1">{article.title}</h3>
                <p className="text-xs text-primary-600 dark:text-blue-400 font-medium mb-1.5">
                  {article.source} · {article.category}
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed line-clamp-3">
                  {article.content}
                </p>
              </div>
              <div className="shrink-0 flex items-center">
                <Button
                  size="sm"
                  onClick={() => handleSample(article.id)}
                  loading={sampleLoading === article.id}
                >
                  Analyze
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
