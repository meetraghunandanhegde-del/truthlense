import { useEffect, useState, useMemo } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ExternalLink,
  Printer,
  PlusCircle,
  Calendar,
  Globe,
  User,
  AlertTriangle,
  Download,
  FileDown,
  Copy,
  Check,
  Search,
  Filter,
  Layers,
} from 'lucide-react';
import { getAnalysis } from '../api';
import type { Analysis, Claim } from '../types';
import Button from '../components/ui/Button';
import Spinner from '../components/ui/Spinner';
import AnalysisSummary from '../components/AnalysisSummary';
import ClaimDistributionChart from '../components/ClaimDistributionChart';
import ClaimCard from '../components/ClaimCard';
import EvidenceDrawer from '../components/EvidenceDrawer';
import LanguageAnalysisSection from '../components/LanguageAnalysisSection';
import SourcesExplorer from '../components/SourcesExplorer';
import Card from '../components/ui/Card';
import Badge from '../components/ui/Badge';

function formatDate(iso?: string) {
  if (!iso) return 'Unknown date';
  return new Date(iso).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
}

export default function ResultsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Phase 5: Interactive filters & search
  const [selectedVerdict, setSelectedVerdict] = useState<string>('all');
  const [claimSearch, setClaimSearch] = useState('');
  const [selectedClaimForDrawer, setSelectedClaimForDrawer] = useState<Claim | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!id) return;
    getAnalysis(parseInt(id))
      .then(setAnalysis)
      .catch(() => setError('Could not load analysis. Please check that the backend is running.'))
      .finally(() => setLoading(false));
  }, [id]);

  const { article, claims = [], sources = [] } = analysis || {};

  // Filter claims based on selected filter chip & search query
  const filteredClaims = useMemo(() => {
    return claims.filter((claim) => {
      const matchesVerdict =
        selectedVerdict === 'all'
          ? true
          : selectedVerdict === 'supported_all'
          ? ['supported', 'mostly_supported'].includes(claim.verdict)
          : selectedVerdict === 'disputed_all'
          ? ['disputed'].includes(claim.verdict)
          : selectedVerdict === 'partial_or_unverified'
          ? ['partially_supported', 'unverified', 'insufficient_evidence'].includes(claim.verdict)
          : selectedVerdict === 'opinion_or_prediction'
          ? ['opinion', 'prediction'].includes(claim.verdict) || ['opinion', 'prediction'].includes(claim.claim_type)
          : claim.verdict === selectedVerdict;

      const query = claimSearch.toLowerCase().trim();
      const matchesSearch =
        !query ||
        claim.text.toLowerCase().includes(query) ||
        (claim.explanation && claim.explanation.toLowerCase().includes(query));

      return matchesVerdict && matchesSearch;
    });
  }, [claims, selectedVerdict, claimSearch]);

  const handleExportJson = () => {
    if (!analysis) return;
    const blob = new Blob([JSON.stringify(analysis, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `truthlens-analysis-${analysis.id}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleExportMarkdown = async () => {
    if (!analysis) return;
    try {
      const apiBase = import.meta.env.VITE_API_BASE_URL || '/api';
      const res = await fetch(`${apiBase}/analyses/${analysis.id}/report/markdown`);
      if (!res.ok) throw new Error('Markdown export failed');
      const mdText = await res.text();
      const blob = new Blob([mdText], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `truthlens-report-${analysis.id}.md`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch {
      alert('Could not download Markdown report.');
    }
  };

  const handleCopySummary = () => {
    if (!analysis) return;
    const summaryText = `TruthLens Analysis Report
Article: "${article?.title || 'Untitled'}" (${article?.source_name || 'Direct Input'})
Overall Assessment: ${analysis.overall_assessment || 'N/A'} (Confidence: ${Math.round((analysis.overall_confidence || 0) * 100)}%)
Total Claims: ${claims.length}
Emotional Language Tone: ${analysis.emotional_language_label || 'Objective tone'}

View full interactive verification report on TruthLens.`;

    navigator.clipboard.writeText(summaryText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-3">
        <Spinner size="lg" />
        <p className="text-sm text-slate-500 dark:text-slate-400 font-medium">Loading comprehensive verification report…</p>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="max-w-md mx-auto text-center py-20">
        <AlertTriangle size={40} className="text-red-500 mx-auto mb-3" />
        <h2 className="text-lg font-bold text-slate-800 dark:text-slate-100 mb-1">Failed to load report</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mb-5">{error ?? 'Analysis not found.'}</p>
        <Button onClick={() => navigate('/app/new')}>Start New Analysis</Button>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Evidence Drawer Modal */}
      <EvidenceDrawer
        claim={selectedClaimForDrawer}
        sources={sources}
        retrievedAt={analysis.completed_at || analysis.created_at}
        onClose={() => setSelectedClaimForDrawer(null)}
      />

      {/* Top action toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 no-print">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100 tracking-tight">Verification Report</h2>
            {analysis.is_demo && (
              <Badge variant="warning">Sample Demo Report</Badge>
            )}
          </div>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Claim-by-claim multi-source evidence audit · Report #{analysis.id}
            {analysis.completed_at && ` · Completed ${formatDate(analysis.completed_at)}`}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            leftIcon={copied ? <Check size={14} className="text-emerald-600" /> : <Copy size={14} />}
            onClick={handleCopySummary}
            title="Copy summary text to clipboard"
          >
            {copied ? 'Copied!' : 'Copy Summary'}
          </Button>

          <Button
            variant="outline"
            size="sm"
            leftIcon={<FileDown size={14} />}
            onClick={handleExportMarkdown}
            title="Download full verification report as Markdown (.md)"
          >
            Export MD
          </Button>

          <Button
            variant="outline"
            size="sm"
            leftIcon={<Download size={14} />}
            onClick={handleExportJson}
            title="Download full analysis payload as JSON"
          >
            Export JSON
          </Button>

          <Button
            variant="outline"
            size="sm"
            leftIcon={<Printer size={14} />}
            onClick={() => window.print()}
            title="Print or export as PDF"
          >
            Print Report
          </Button>

          <Button
            size="sm"
            leftIcon={<PlusCircle size={14} />}
            onClick={() => navigate('/app/new')}
          >
            New Analysis
          </Button>
        </div>
      </div>

      {/* Article metadata card */}
      <Card noPadding className="overflow-hidden border-slate-200 dark:border-slate-800">
        <div className="p-5 sm:p-6 space-y-3">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-blue-600 dark:text-blue-300 uppercase tracking-wider bg-blue-50 dark:bg-blue-950/60 px-2.5 py-0.5 rounded-full border border-blue-100 dark:border-blue-800/70">
              Evaluated Article
            </span>
            {article?.source_domain && (
              <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                {article.source_domain}
              </span>
            )}
          </div>

          {article?.title && (
            <h3 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100 leading-snug">
              {article.title}
            </h3>
          )}

          <div className="flex flex-wrap gap-4 text-xs sm:text-sm text-slate-500 dark:text-slate-400 pt-1">
            {article?.source_name && (
              <span className="flex items-center gap-1.5 font-medium text-slate-700 dark:text-slate-200">
                <Globe size={14} className="text-slate-400 dark:text-slate-500" />
                {article.source_name}
              </span>
            )}
            {article?.author && (
              <span className="flex items-center gap-1.5">
                <User size={14} className="text-slate-400 dark:text-slate-500" />
                {article.author}
              </span>
            )}
            {article?.published_at && (
              <span className="flex items-center gap-1.5">
                <Calendar size={14} className="text-slate-400 dark:text-slate-500" />
                {formatDate(article.published_at)}
              </span>
            )}
            {article?.url && (
              <a
                href={article.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1 text-blue-600 dark:text-blue-400 hover:underline font-medium"
              >
                <ExternalLink size={13} />
                Original publication
              </a>
            )}
          </div>
        </div>
      </Card>

      {/* Synthesis Summary */}
      <AnalysisSummary analysis={analysis} />

      {/* Visual Analytics Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-start">
        {/* Claim verdict distribution chart */}
        {claims.length > 0 && (
          <Card
            title="Claim Breakdown"
            subtitle="Distribution of evidence findings across extracted statements"
          >
            <ClaimDistributionChart claims={claims} />
          </Card>
        )}

        {/* Phase 7: Structured Language & Presentation Analysis */}
        <LanguageAnalysisSection
          emotionalScore={analysis.emotional_language_score}
          emotionalLabel={analysis.emotional_language_label}
          signals={analysis.language_signals}
        />
      </div>

      {/* Phase 8: Interactive Sources Explorer */}
      <SourcesExplorer
        sources={sources}
        claims={claims}
        onInspectClaim={(c) => setSelectedClaimForDrawer(c)}
      />

      {/* Phase 5: Interactive Claims Filtering & Search Section */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <Layers className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              Claim-by-Claim Verification
              <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                {filteredClaims.length} of {claims.length}
              </span>
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Inspect specific evidence matches, source snippets, and confidence levels.
            </p>
          </div>

          {/* Search bar inside claims */}
          <div className="relative w-full sm:w-64">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search claims or explanation..."
              value={claimSearch}
              onChange={(e) => setClaimSearch(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 placeholder:text-slate-400 dark:placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        {/* Filter chips */}
        <div className="flex flex-wrap items-center gap-1.5 no-print">
          <span className="text-xs text-slate-500 dark:text-slate-400 font-medium mr-1 flex items-center gap-1">
            <Filter size={12} /> Filter:
          </span>
          {[
            { id: 'all', label: 'All Claims' },
            { id: 'supported_all', label: 'Supported' },
            { id: 'partial_or_unverified', label: 'Partially / Unverified' },
            { id: 'disputed_all', label: 'Disputed' },
            { id: 'opinion_or_prediction', label: 'Opinions / Predictions' },
          ].map((chip) => (
            <button
              key={chip.id}
              onClick={() => setSelectedVerdict(chip.id)}
              className={`px-3 py-1 rounded-full text-xs font-semibold transition-all ${
                selectedVerdict === chip.id
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800'
              }`}
            >
              {chip.label}
            </button>
          ))}
        </div>

        {/* Claims cards list */}
        <div className="space-y-3">
          {filteredClaims.length === 0 ? (
            <Card className="p-8 text-center space-y-2">
              <p className="text-sm font-semibold text-slate-700 dark:text-slate-200">No matching claims found</p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Try adjusting your search keywords or switching the verdict filter chip.
              </p>
            </Card>
          ) : (
            filteredClaims.map((claim) => (
              <ClaimCard
                key={claim.id}
                claim={claim}
                defaultOpen={true}
                onInspect={(c) => setSelectedClaimForDrawer(c)}
              />
            ))
          )}
        </div>
      </div>

      {/* Safety & Academic Disclaimer Banner */}
      <div className="bg-amber-50/80 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/70 rounded-xl p-4 flex items-start gap-3">
        <AlertTriangle size={16} className="text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="text-xs font-bold text-amber-900 dark:text-amber-200 uppercase tracking-wider">
            Assistive Research Tool — Transparent Uncertainty Note
          </p>
          <p className="text-xs text-amber-800 dark:text-amber-300/90 leading-relaxed">
            TruthLens provides AI-assisted evidence synthesis and does not present findings as absolute truth detector verdicts. Real-world journalism involves nuance, developing stories, and conflicting eyewitness accounts. Always verify citations through primary source documentation and certified fact-checking organizations.
          </p>
        </div>
      </div>
    </div>
  );
}
