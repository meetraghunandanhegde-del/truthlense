import { ExternalLink, Newspaper } from 'lucide-react';
import type { NewsArticle } from '../types';
import Button from './ui/Button';

interface ArticleCardProps {
  article: NewsArticle;
  onAnalyze: (article: NewsArticle) => void;
  loading?: boolean;
}

function formatDate(iso?: string) {
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
}

export default function ArticleCard({ article, onAnalyze, loading }: ArticleCardProps) {
  return (
    <div className="bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden flex flex-col">
      {/* Thumbnail */}
      {article.urlToImage ? (
        <img
          src={article.urlToImage}
          alt={article.title}
          className="w-full h-40 object-cover"
          onError={(e) => {
            (e.target as HTMLImageElement).style.display = 'none';
          }}
        />
      ) : (
        <div className="w-full h-32 bg-slate-100 dark:bg-slate-800 flex items-center justify-center">
          <Newspaper size={32} className="text-slate-300 dark:text-slate-600" />
        </div>
      )}

      <div className="p-4 flex flex-col flex-1">
        {/* Source + date */}
        <div className="flex items-center gap-2 mb-1.5">
          <span className="text-xs font-semibold text-primary-600 dark:text-blue-400">
            {article.source.name}
          </span>
          {article.publishedAt && (
            <span className="text-xs text-slate-400 dark:text-slate-500">
              {formatDate(article.publishedAt)}
            </span>
          )}
        </div>

        {/* Title */}
        <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100 leading-snug mb-1 line-clamp-2">
          {article.title}
        </h3>

        {/* Description */}
        {article.description && (
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed line-clamp-3 flex-1">
            {article.description}
          </p>
        )}

        {/* Actions */}
        <div className="flex items-center gap-2 mt-3 pt-3 border-t border-slate-100 dark:border-slate-800">
          <Button
            size="sm"
            variant="primary"
            onClick={() => onAnalyze(article)}
            loading={loading}
            className="flex-1"
          >
            Analyze
          </Button>
          <a
            href={article.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-medium rounded-lg text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
          >
            <ExternalLink size={12} />
            Source
          </a>
        </div>
      </div>
    </div>
  );
}
