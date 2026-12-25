import { useNavigate } from 'react-router-dom';
import {
  ScanSearch,
  CheckCircle2,
  BarChart3,
  ShieldCheck,
  ArrowRight,
  Zap,
  BookOpen,
  Search,
  FileText,
  Brain,
  Link2,
  Star,
  Sun,
  Moon,
} from 'lucide-react';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import { useTheme } from '../hooks/useTheme';

const features = [
  {
    icon: CheckCircle2,
    title: 'Claim-level Analysis',
    description:
      'Every factual claim in an article is extracted and evaluated independently against available evidence.',
    color: 'text-green-600 dark:text-green-400 bg-green-50 dark:bg-green-950/60',
  },
  {
    icon: BarChart3,
    title: 'Evidence-backed Reporting',
    description:
      'Each verdict is supported by retrieved evidence, with relevance scores and source attribution.',
    color: 'text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/60',
  },
  {
    icon: ShieldCheck,
    title: 'Transparent Confidence',
    description:
      'No black box. Every claim shows a confidence score and explanation so you can judge for yourself.',
    color: 'text-violet-600 dark:text-violet-400 bg-violet-50 dark:bg-violet-950/60',
  },
];

const steps = [
  { n: 1, icon: Link2, title: 'Paste a URL or text', desc: 'Provide an article URL, paste the full text, or choose a sample article to get started.' },
  { n: 2, icon: Brain, title: 'AI extracts claims', desc: 'The LLM identifies and classifies every verifiable factual claim in the article.' },
  { n: 3, icon: Search, title: 'Evidence retrieval', desc: 'Sources are searched and relevant evidence fragments are collected for each claim.' },
  { n: 4, icon: FileText, title: 'Claim verification', desc: 'Each claim is evaluated against the evidence and assigned a verdict and confidence score.' },
  { n: 5, icon: Zap, title: 'Emotional analysis', desc: 'Charged or persuasive language is flagged to help distinguish facts from framing.' },
  { n: 6, icon: BookOpen, title: 'Full report', desc: 'A structured, transparent report with all claims, verdicts, and evidence is delivered.' },
];

const sampleClaim = {
  text: '"Global renewable energy capacity increased by 50% in just two years."',
  verdict: 'partially_supported' as const,
  confidence: 62,
  type: 'statistic' as const,
  explanation:
    'Renewable capacity did grow significantly during that period, but the 50% figure applies to solar capacity specifically, not total renewables.',
};

export default function LandingPage() {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen bg-white dark:bg-slate-950 text-slate-800 dark:text-slate-100">
      {/* Nav */}
      <nav className="sticky top-0 z-10 bg-white/90 dark:bg-slate-950/90 backdrop-blur border-b border-slate-100 dark:border-slate-800">
        <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 bg-primary-600 rounded-lg flex items-center justify-center">
              <ScanSearch className="text-white" size={15} />
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900 dark:text-slate-100">
              Truth<span className="text-primary-600 dark:text-blue-400">Lens</span>
            </span>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/app/how-it-works')}
              className="text-sm text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white font-medium hidden sm:inline"
            >
              How it works
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="p-1.5 rounded-lg text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-800 dark:hover:text-slate-100 transition-colors"
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
              title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <Button size="sm" onClick={() => navigate('/app/new')}>
              Try it free
            </Button>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="max-w-6xl mx-auto px-6 pt-20 pb-16 text-center">
        <div className="inline-flex items-center gap-2 bg-primary-50 dark:bg-blue-950/60 text-primary-700 dark:text-blue-300 text-xs font-semibold px-3 py-1.5 rounded-full mb-6 border border-primary-100 dark:border-blue-800/70">
          <Star size={12} />
          AI-Assisted News Verification
        </div>
        <h1 className="text-5xl sm:text-6xl font-extrabold text-slate-900 dark:text-slate-100 leading-tight tracking-tight mb-5">
          Understand the evidence
          <br />
          <span className="text-primary-600 dark:text-blue-400">behind the headline.</span>
        </h1>
        <p className="max-w-2xl mx-auto text-lg text-slate-500 dark:text-slate-400 mb-8 leading-relaxed">
          TruthLens uses AI to extract and verify every factual claim in a news article —
          providing transparent verdicts, confidence scores, and source-backed evidence.
        </p>
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
          <Button size="lg" onClick={() => navigate('/app/new')} rightIcon={<ArrowRight size={18} />}>
            Analyze an article
          </Button>
          <Button size="lg" variant="outline" onClick={() => navigate('/app/how-it-works')}>
            See how it works
          </Button>
        </div>
      </section>

      {/* Product preview */}
      <section className="max-w-3xl mx-auto px-6 pb-20">
        <div className="bg-slate-50 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-sm">
          <p className="text-xs text-slate-400 dark:text-slate-500 uppercase tracking-wider font-semibold mb-4">
            Sample claim analysis
          </p>
          <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-5">
            <div className="flex items-start gap-3">
              <span className="w-7 h-7 rounded-full bg-primary-100 dark:bg-blue-950/70 text-primary-700 dark:text-blue-300 text-xs font-bold flex items-center justify-center shrink-0">
                1
              </span>
              <div className="flex-1">
                <p className="text-sm font-medium text-slate-800 dark:text-slate-100 mb-2">
                  {sampleClaim.text}
                </p>
                <div className="flex flex-wrap gap-2 mb-3">
                  <Badge variant={sampleClaim.verdict}>Partially Supported</Badge>
                  <Badge variant={sampleClaim.type}>statistic</Badge>
                </div>
                <div className="mb-2">
                  <div className="flex justify-between text-xs text-slate-500 dark:text-slate-400 mb-1">
                    <span>Confidence</span>
                    <span>{sampleClaim.confidence}%</span>
                  </div>
                  <div className="h-2 bg-slate-100 dark:bg-slate-800 rounded-full">
                    <div
                      className="h-2 bg-amber-500 rounded-full"
                      style={{ width: `${sampleClaim.confidence}%` }}
                    />
                  </div>
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                  {sampleClaim.explanation}
                </p>
              </div>
            </div>
          </div>
          <p className="text-xs text-slate-400 dark:text-slate-500 mt-3 text-center">
            Results shown are illustrative. Actual analysis uses your article&apos;s content.
          </p>
        </div>
      </section>

      {/* Features */}
      <section className="bg-slate-50 dark:bg-slate-900/50 border-y border-slate-100 dark:border-slate-800 py-20">
        <div className="max-w-6xl mx-auto px-6">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-slate-900 dark:text-slate-100 mb-3">Why TruthLens?</h2>
            <p className="text-slate-500 dark:text-slate-400 max-w-xl mx-auto">
              Built for readers who want more than a headline — giving you the tools to think critically about news.
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {features.map(({ icon: Icon, title, description, color }) => (
              <div key={title} className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center mb-4 ${color}`}>
                  <Icon size={20} />
                </div>
                <h3 className="text-base font-semibold text-slate-800 dark:text-slate-100 mb-2">{title}</h3>
                <p className="text-sm text-slate-500 dark:text-slate-400 leading-relaxed">{description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="max-w-6xl mx-auto px-6 py-20">
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-slate-900 dark:text-slate-100 mb-3">How it works</h2>
          <p className="text-slate-500 dark:text-slate-400 max-w-xl mx-auto">
            Six steps from raw article to structured, evidence-backed verification report.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {steps.map(({ n, icon: Icon, title, desc }) => (
            <div key={n} className="flex gap-4">
              <div className="shrink-0 flex flex-col items-center">
                <div className="w-9 h-9 rounded-full bg-primary-600 text-white flex items-center justify-center font-bold text-sm">
                  {n}
                </div>
                {n < steps.length && <div className="w-px flex-1 bg-slate-200 dark:bg-slate-800 mt-2 hidden lg:block" />}
              </div>
              <div className="pb-6">
                <div className="flex items-center gap-2 mb-1">
                  <Icon size={15} className="text-primary-600 dark:text-blue-400" />
                  <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">{title}</h3>
                </div>
                <p className="text-sm text-slate-500 dark:text-slate-400 leading-relaxed">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Trust statement */}
      <section className="bg-primary-600 dark:bg-blue-900 py-16 text-center text-white">
        <div className="max-w-2xl mx-auto px-6">
          <h2 className="text-3xl font-bold mb-4">Built for transparency.</h2>
          <p className="text-primary-100 text-lg mb-8 leading-relaxed">
            TruthLens never hides its reasoning. Every verdict comes with an explanation,
            a confidence score, and the evidence behind it — so you can always check our work.
          </p>
          <Button
            variant="outline"
            size="lg"
            onClick={() => navigate('/app/new')}
            className="!bg-white !text-primary-700 hover:!bg-primary-50 !border-transparent"
          >
            Start analyzing
          </Button>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-100 dark:border-slate-800 py-8">
        <div className="max-w-6xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 bg-primary-600 rounded flex items-center justify-center">
              <ScanSearch size={12} className="text-white" />
            </div>
            <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">TruthLens</span>
            <span className="text-xs text-slate-400 dark:text-slate-500">v1.0.0</span>
          </div>
          <div className="flex items-center gap-6 text-sm text-slate-500 dark:text-slate-400">
            <button onClick={() => navigate('/app/how-it-works')} className="hover:text-slate-700 dark:hover:text-slate-200">
              How it works
            </button>
            <button onClick={() => navigate('/app/new')} className="hover:text-slate-700 dark:hover:text-slate-200">
              New analysis
            </button>
            <button onClick={() => navigate('/app/settings')} className="hover:text-slate-700 dark:hover:text-slate-200">
              Settings
            </button>
          </div>
          <p className="text-xs text-slate-400 dark:text-slate-500">
            AI-assisted · Not a substitute for professional fact-checking
          </p>
        </div>
      </footer>
    </div>
  );
}
