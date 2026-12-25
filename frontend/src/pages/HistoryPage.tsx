import { useState } from 'react';
import { Link } from 'react-router-dom';
import { History, Search, Trash2, ExternalLink, AlertCircle, RefreshCw, PlusCircle, CheckCircle2 } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { useHistory } from '../hooks/useHistory';

export function HistoryPage() {
  const [searchTerm, setSearchTerm] = useState('');
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const { data: analyses, isLoading, isError, error, refetch, deleteAnalysis } = useHistory();

  const handleDelete = async (id: number, title: string) => {
    if (!window.confirm(`Are you sure you want to remove the analysis for "${title}"?`)) {
      return;
    }
    try {
      setDeletingId(id);
      await deleteAnalysis(id);
    } catch (err: any) {
      alert(`Failed to delete analysis: ${err.message || 'Unknown error'}`);
    } finally {
      setDeletingId(null);
    }
  };

  const getAssessmentBadge = (assessment?: string | null) => {
    const text = assessment || 'Pending';
    const lower = text.toLowerCase();
    if (lower.includes('mostly supported') || lower.includes('supported')) {
      return <Badge variant="success" size="sm">{text}</Badge>;
    }
    if (lower.includes('disputed')) {
      return <Badge variant="danger" size="sm">{text}</Badge>;
    }
    if (lower.includes('mixed') || lower.includes('partial')) {
      return <Badge variant="warning" size="sm">{text}</Badge>;
    }
    return <Badge variant="neutral" size="sm">{text}</Badge>;
  };

  const formatDate = (isoString?: string | null) => {
    if (!isoString) return '';
    try {
      const date = new Date(isoString);
      return date.toLocaleDateString(undefined, {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      });
    } catch {
      return isoString;
    }
  };

  const filteredAnalyses = (analyses || []).filter((item) => {
    const term = searchTerm.toLowerCase();
    const title = item.article?.title?.toLowerCase() || '';
    const source = item.article?.source_name?.toLowerCase() || '';
    const assessment = item.overall_assessment?.toLowerCase() || '';
    return title.includes(term) || source.includes(term) || assessment.includes(term);
  });

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight flex items-center gap-2">
            <History className="w-6 h-6 text-brand-600 dark:text-brand-400" />
            Analysis History
          </h2>
          <p className="text-sm text-slate-500 mt-1">
            Review past articles, inspect evidence reports, and track verified claims.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative w-full sm:w-64">
            <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
            <input
              type="text"
              placeholder="Filter by headline, source..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <Link to="/app/new">
            <Button size="sm" className="gap-1.5 shrink-0">
              <PlusCircle className="w-4 h-4" /> New
            </Button>
          </Link>
        </div>
      </div>

      {/* Loading Skeletons */}
      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((n) => (
            <Card key={n} className="p-5 animate-pulse flex flex-col sm:flex-row justify-between gap-4">
              <div className="space-y-2.5 flex-1">
                <div className="h-4 bg-slate-200 dark:bg-slate-800 rounded w-1/4" />
                <div className="h-5 bg-slate-200 dark:bg-slate-800 rounded w-3/4" />
              </div>
              <div className="h-9 bg-slate-200 dark:bg-slate-800 rounded w-28 shrink-0" />
            </Card>
          ))}
        </div>
      )}

      {/* Error State */}
      {isError && (
        <Card className="p-6 border-amber-200 bg-amber-50 dark:bg-amber-950/20 dark:border-amber-900/40">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div className="space-y-2">
              <h3 className="text-sm font-semibold text-amber-900 dark:text-amber-200">
                Could not load analysis history
              </h3>
              <p className="text-sm text-amber-700 dark:text-amber-300">
                {(error as Error)?.message || 'Make sure the backend is running at http://localhost:8000.'}
              </p>
              <Button size="sm" variant="outline" onClick={() => refetch()} className="gap-1.5">
                <RefreshCw className="w-3.5 h-3.5" /> Retry
              </Button>
            </div>
          </div>
        </Card>
      )}

      {/* Loaded Content */}
      {!isLoading && !isError && (
        <>
          {filteredAnalyses.length === 0 ? (
            <Card className="p-12 text-center space-y-4">
              <div className="w-12 h-12 rounded-full bg-slate-100 dark:bg-slate-800 mx-auto flex items-center justify-center text-slate-400">
                <History className="w-6 h-6" />
              </div>
              <div className="space-y-1">
                <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                  {searchTerm ? 'No matching analyses found' : 'No analyses yet'}
                </h3>
                <p className="text-sm text-slate-500 max-w-sm mx-auto">
                  {searchTerm
                    ? 'Try searching with a different keyword or headline phrase.'
                    : 'Analyze your first news article or URL to see transparent claim verification here.'}
                </p>
              </div>
              {!searchTerm && (
                <Link to="/app/new">
                  <Button className="gap-2">
                    <PlusCircle className="w-4 h-4" /> Start your first analysis
                  </Button>
                </Link>
              )}
            </Card>
          ) : (
            <div className="space-y-3">
              {filteredAnalyses.map((item) => (
                <Card
                  key={item.id}
                  hover
                  className="p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 transition-all"
                >
                  <div className="space-y-1.5 flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      {getAssessmentBadge(item.overall_assessment)}
                      <span className="text-xs font-medium text-slate-600 dark:text-slate-300">
                        {item.article?.source_name || 'Direct Input'}
                      </span>
                      {item.created_at && (
                        <>
                          <span className="text-xs text-slate-300 dark:text-slate-700">•</span>
                          <span className="text-xs text-slate-400">{formatDate(item.created_at)}</span>
                        </>
                      )}
                      <span className="text-xs text-slate-300 dark:text-slate-700">•</span>
                      <span className="text-xs text-slate-400">
                        {item.total_claims} {item.total_claims === 1 ? 'claim' : 'claims'}
                      </span>
                      {item.overall_confidence != null && (
                        <span className="text-xs font-mono text-brand-600 dark:text-brand-400">
                          {Math.round(item.overall_confidence * 100)}% conf.
                        </span>
                      )}
                    </div>
                    <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100 truncate">
                      {item.article?.title || 'Untitled Article'}
                    </h3>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <Link to={`/app/analysis/${item.id}`}>
                      <Button size="sm" variant="outline" className="gap-1.5">
                        Open Report <ExternalLink className="w-3.5 h-3.5" />
                      </Button>
                    </Link>
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={deletingId === item.id}
                      onClick={() => handleDelete(item.id, item.article?.title || 'this analysis')}
                      className="text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/20"
                      title="Delete this analysis"
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
