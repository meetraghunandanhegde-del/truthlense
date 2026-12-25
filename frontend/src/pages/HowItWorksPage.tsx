import { BookOpen, ShieldAlert, CheckCircle2, Search, Brain, Scale, Layers, AlertTriangle } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';

export function HowItWorksPage() {
  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      <div>
        <Badge variant="default" size="sm" className="mb-2">Methodology & Research Guide</Badge>
        <h2 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white tracking-tight">
          How TruthLens Works
        </h2>
        <p className="text-slate-500 text-sm mt-1">
          TruthLens is an assistive verification pipeline that evaluates individual claims against independent news and research.
        </p>
      </div>

      {/* The 7-Step Pipeline */}
      <Card>
        <CardHeader>
          <CardTitle>The 7-Step Analytical Pipeline</CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          {[
            {
              step: '1. Article Input & Content Ingestion',
              desc: 'Accepts URLs, direct text, or topic queries. URL extraction uses Trafilatura to isolate body prose without advertising or boilerplate scripts, respecting robots.txt and paywalls.'
            },
            {
              step: '2. Claim Extraction & Classification',
              desc: 'A local LLM (Ollama) extracts checkable assertions into structured schema (facts, statistics, predictions, opinions) with importance rankings.'
            },
            {
              step: '3. Targeted News Coverage Retrieval',
              desc: 'Queries NewsAPI and reputable news indexes using deterministic search queries generated specifically for each high-importance claim.'
            },
            {
              step: '4. Multi-Source Evidence Collection',
              desc: 'Normalizes search results, selects relevant verbatim snippets, and records publisher metadata, timestamps, and article URLs.'
            },
            {
              step: '5. Deterministic Claim/Evidence Comparison',
              desc: 'Compares evidence against the claim. Classifies relationships as supporting, contradicting, partially supporting, or neutral using transparent logic.'
            },
            {
              step: '6. Source-Quality Heuristic Estimation',
              desc: 'Evaluates baseline credibility factors (publisher type: government, research institute, newsroom; author presence; publication dates).'
            },
            {
              step: '7. Synthesis & Uncertainty Communication',
              desc: 'Aggregates signals into claim-level verdicts, measures confidence, identifies sensational language, and outputs complete citations.'
            }
          ].map((item, idx) => (
            <div key={idx} className="flex items-start gap-4 pb-4 border-b border-slate-100 dark:border-slate-800 last:border-0 last:pb-0">
              <span className="w-7 h-7 rounded-full bg-brand-100 dark:bg-brand-900/60 text-brand-700 dark:text-brand-300 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                {idx + 1}
              </span>
              <div>
                <h4 className="text-sm font-semibold text-slate-900 dark:text-slate-100">{item.step}</h4>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">{item.desc}</p>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* What TruthLens DOES NOT do */}
      <Card className="border-amber-200 dark:border-amber-900/50 bg-amber-50/20 dark:bg-amber-950/10">
        <CardHeader>
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-amber-600 dark:text-amber-400" />
            <CardTitle className="text-amber-900 dark:text-amber-200">
              What TruthLens Does NOT Do
            </CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-3 text-xs text-slate-700 dark:text-slate-300">
          <ul className="space-y-2.5 list-disc pl-5">
            <li><strong>It does not guarantee absolute truth:</strong> AI and automated search have limitations. Findings should assist human judgment, not replace it.</li>
            <li><strong>It does not make binary "Real vs Fake" labels:</strong> Real news often contains nuanced, disputed, or outdated statistics without being deliberately deceptive.</li>
            <li><strong>It does not replace professional fact-checkers:</strong> Full verification requires investigative journalism and on-the-ground confirmation.</li>
            <li><strong>It does not provide legal, medical, or financial advice:</strong> Claims relating to health or finance must be reviewed with certified professionals.</li>
            <li><strong>It does not treat one source as absolute proof:</strong> A single corroborating article may stem from identical press releases or unverified wire reports.</li>
            <li><strong>It does not bypass security or paywalls:</strong> Respects copyright, robots.txt, and authentication boundaries.</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
