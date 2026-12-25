import { Link } from 'react-router-dom';
import {
  PlusCircle,
  History,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  Scale,
  Sparkles,
  ArrowRight
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { useSystemStatus } from '../hooks/useSystemStatus';
import { SAMPLE_ARTICLES } from '../lib/constants';

export function OverviewPage() {
  const { data: status } = useSystemStatus();

  return (
    <div className="space-y-8">
      {/* Welcome Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-brand-900 via-indigo-900 to-slate-900 text-white p-6 sm:p-8 shadow-elevation relative overflow-hidden">
        <div className="relative z-10 max-w-2xl">
          <Badge variant="default" size="sm" className="bg-brand-500/20 text-brand-200 border-brand-400/30 mb-3">
            Evidence Verification Workspace
          </Badge>
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight">
            Research-Grade News Analysis
          </h2>
          <p className="mt-2 text-slate-300 text-sm sm:text-base leading-relaxed">
            TruthLens separates journalism into verifiable statements, corroborates facts against multi-source evidence, and measures uncertainty with clear citations.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/app/new">
              <Button size="md" className="bg-white !text-slate-900 hover:bg-slate-100 gap-2 font-semibold">
                <PlusCircle className="w-4 h-4 text-brand-600" />
                Analyze New Article
              </Button>
            </Link>
            <Link to="/app/new?mode=sample">
              <Button size="md" variant="outline" className="border-white/40 !bg-transparent !text-white hover:!bg-white/10 gap-2">
                <Sparkles className="w-4 h-4 text-brand-300" />
                Try Sample Article
              </Button>
            </Link>
          </div>
        </div>
      </div>

      {/* Quick Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Analysis Mode</span>
            <Sparkles className="w-4 h-4 text-brand-500" />
          </div>
          <div className="mt-2">
            <span className="text-xl font-bold text-slate-900 dark:text-slate-100">
              {status?.demo_mode ? 'Demo Mode' : 'Live Mode'}
            </span>
            <p className="text-xs text-slate-500 mt-1">
              {status?.demo_mode ? 'Sample articles ready' : 'Connected to APIs'}
            </p>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Ollama Model</span>
            <ShieldCheck className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2">
            <span className="text-xl font-bold text-slate-900 dark:text-slate-100">
              {status?.ollama.details?.model || 'llama3.2:3b'}
            </span>
            <p className="text-xs text-slate-500 mt-1">
              Status: {status?.ollama.status || 'Offline'}
            </p>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Verification Scope</span>
            <Scale className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2">
            <span className="text-xl font-bold text-slate-900 dark:text-slate-100">Claim-Level</span>
            <p className="text-xs text-slate-500 mt-1">Non-binary multi-class assessment</p>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Database</span>
            <CheckCircle2 className="w-4 h-4 text-sky-500" />
          </div>
          <div className="mt-2">
            <span className="text-xl font-bold text-slate-900 dark:text-slate-100">SQLite Active</span>
            <p className="text-xs text-slate-500 mt-1">Local persistent cache</p>
          </div>
        </Card>
      </div>

      {/* Sample Articles Quick Start */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>Curated Demo Articles</CardTitle>
              <CardDescription>
                Test TruthLens instantly without external API keys or network latency.
              </CardDescription>
            </div>
            <Badge variant="info">Zero Config</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          {SAMPLE_ARTICLES.map((article) => (
            <div
              key={article.id}
              className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/40 hover:bg-slate-100/80 dark:hover:bg-slate-800 transition-colors flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <Badge variant="neutral" size="sm">{article.category}</Badge>
                  <span className="text-xs text-slate-400">{article.source}</span>
                </div>
                <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  {article.title}
                </h4>
              </div>
              <Link to={`/app/new?mode=sample&id=${article.id}`}>
                <Button size="sm" variant="outline" className="shrink-0 gap-1.5">
                  Load Article <ArrowRight className="w-3.5 h-3.5" />
                </Button>
              </Link>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
