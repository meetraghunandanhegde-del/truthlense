import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import ClaimCard from '../components/ClaimCard';
import ClaimDistributionChart from '../components/ClaimDistributionChart';
import AnalysisSummary from '../components/AnalysisSummary';
import EvidenceDrawer from '../components/EvidenceDrawer';
import LanguageAnalysisSection from '../components/LanguageAnalysisSection';
import SourcesExplorer from '../components/SourcesExplorer';
import TopBar from '../components/layout/TopBar';
import NewAnalysisPage from '../pages/NewAnalysisPage';
import type { Analysis, Claim, Source } from '../types';

vi.mock('../api', () => ({
  checkHealth: vi.fn().mockResolvedValue({ status: 'healthy', ollama_available: false }),
  analyzeUrl: vi.fn().mockRejectedValue(new Error('Unable to extract readable article text. Paste text instead.')),
  analyzeText: vi.fn().mockResolvedValue({ article_id: 1, analysis_id: 1 }),
  analyzeSample: vi.fn().mockResolvedValue({ article_id: 1, analysis_id: 1 }),
}));

const sampleClaim: Claim = {
  id: 101,
  analysis_id: 1,
  claim_number: 1,
  text: 'Electric vehicle sales rose 40% in Q3 2026.',
  claim_type: 'statistic',
  importance: 'high',
  verdict: 'partially_supported',
  confidence: 0.72,
  explanation: 'Global sales rose sharply, though regional totals vary.',
  emotional_flag: false,
  evidence_items: [
    {
      id: 1,
      claim_id: 101,
      relationship_type: 'supports',
      snippet: 'Industry figures confirm EV sales grew 40% year-over-year in Q3 2026.',
      source_name: 'Reuters',
      source_url: 'https://reuters.com/ev-q3',
      source_domain: 'reuters.com',
      relevance_score: 0.88,
    },
    {
      id: 2,
      claim_id: 101,
      relationship_type: 'contradicts',
      snippet: 'Regional filings suggest slower growth in rural markets.',
      source_name: 'Auto Report',
      source_url: 'https://autoreport.example.com/rural',
      source_domain: 'autoreport.example.com',
      relevance_score: 0.61,
    },
  ],
};

const sampleSources: Source[] = [
  {
    id: 1,
    analysis_id: 1,
    name: 'Reuters',
    domain: 'reuters.com',
    url: 'https://reuters.com/ev-q3',
    credibility_score: 0.88,
    credibility_label: 'High Assistive Score',
    source_type: 'news_organization',
  },
  {
    id: 2,
    analysis_id: 1,
    name: 'National Energy Lab',
    domain: 'energy.gov',
    url: 'https://energy.gov/ev-data',
    credibility_score: 0.94,
    credibility_label: 'High Assistive Score',
    source_type: 'government',
  },
];

describe('ClaimCard', () => {
  it('displays claim text, counts, expands explanation, and opens drawer', () => {
    const onInspect = vi.fn();
    render(<ClaimCard claim={sampleClaim} onInspect={onInspect} />);

    expect(screen.getByText(sampleClaim.text)).toBeInTheDocument();
    expect(screen.getByText('Partially Supported')).toBeInTheDocument();

    const expandBtn = screen.getByLabelText('Expand claim details');
    expect(expandBtn).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(expandBtn);
    expect(screen.getByText(sampleClaim.explanation!)).toBeInTheDocument();

    fireEvent.click(screen.getByText('View evidence'));
    expect(onInspect).toHaveBeenCalledWith(sampleClaim);
  });
});

describe('EvidenceDrawer', () => {
  it('shows citation IDs, source category, and closes on Escape', () => {
    const onClose = vi.fn();
    render(
      <EvidenceDrawer
        claim={sampleClaim}
        sources={sampleSources}
        retrievedAt="2026-12-12T10:00:00Z"
        onClose={onClose}
      />
    );

    expect(screen.getByText('[C1-E1]')).toBeInTheDocument();
    expect(screen.getByText('News organization')).toBeInTheDocument();
    expect(screen.getAllByText(/Not provided by source/i).length).toBeGreaterThan(0);

    fireEvent.keyDown(window, { key: 'Escape' });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});

describe('SourcesExplorer', () => {
  it('filters by search and triggers claim inspection', () => {
    const onInspectClaim = vi.fn();
    render(
      <SourcesExplorer
        sources={sampleSources}
        claims={[sampleClaim]}
        onInspectClaim={onInspectClaim}
      />
    );

    expect(screen.getByText('Reuters')).toBeInTheDocument();
    expect(screen.getByText('National Energy Lab')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Search sources'), {
      target: { value: 'reuters' },
    });
    expect(screen.getByText('Reuters')).toBeInTheDocument();
    expect(screen.queryByText('National Energy Lab')).not.toBeInTheDocument();

    fireEvent.click(screen.getByText('#1'));
    expect(onInspectClaim).toHaveBeenCalledWith(sampleClaim);
  });
});

describe('LanguageAnalysisSection', () => {
  it('renders prominent disclaimer and verbatim signal examples', () => {
    render(
      <LanguageAnalysisSection
        emotionalScore={0.36}
        emotionalLabel="Moderate emotional framing"
        signals={[
          {
            signal_name: 'Sensational headline',
            severity: 'medium',
            explanation: 'Uses dramatic phrasing.',
            example_phrase: 'Electric vehicle sales SURGE!',
          },
        ]}
      />
    );

    expect(
      screen.getByText(/Emotional language does not prove that an article is false/i)
    ).toBeInTheDocument();
    expect(screen.getByText('Sensational headline')).toBeInTheDocument();
    expect(screen.getByText(/Electric vehicle sales SURGE!/)).toBeInTheDocument();
  });
});

describe('TopBar theme toggle', () => {
  it('toggles dark class on documentElement cleanly', () => {
    document.documentElement.classList.remove('dark');
    localStorage.clear();

    render(
      <MemoryRouter initialEntries={['/app/new']}>
        <TopBar onMenuClick={vi.fn()} />
      </MemoryRouter>
    );

    const toggle = screen.getByLabelText('Switch to dark mode');
    fireEvent.click(toggle);
    expect(document.documentElement.classList.contains('dark')).toBe(true);

    const toggleBack = screen.getByLabelText('Switch to light mode');
    fireEvent.click(toggleBack);
    expect(document.documentElement.classList.contains('dark')).toBe(false);
  });
});

describe('ClaimDistributionChart & AnalysisSummary', () => {
  it('renders accessible legend counts, percentages, and empty state', () => {
    const claims: Claim[] = [
      { ...sampleClaim, id: 1, verdict: 'unverified' },
      { ...sampleClaim, id: 2, verdict: 'insufficient_evidence' },
    ];

    const { rerender } = render(<ClaimDistributionChart claims={claims} />);
    expect(screen.getByText('Unverified')).toBeInTheDocument();
    expect(screen.getByText('Insufficient Evidence')).toBeInTheDocument();
    expect(screen.getAllByText('(50%)')).toHaveLength(2);
    expect(screen.getByText('Claim Counts by Verdict')).toBeInTheDocument();

    rerender(<ClaimDistributionChart claims={[]} />);
    expect(screen.getByText('No claims to display.')).toBeInTheDocument();
  });

  it('renders overall confidence, breakdown counts, and emotional summary', () => {
    const mockAnalysis: Analysis = {
      id: 13,
      article_id: 1,
      status: 'completed',
      current_step: 7,
      total_steps: 7,
      progress_percent: 100,
      is_demo: false,
      overall_assessment: 'insufficient_evidence',
      overall_confidence: 0.42,
      emotional_language_score: 0.15,
      claims: [
        { ...sampleClaim, id: 1, verdict: 'unverified' },
        { ...sampleClaim, id: 2, verdict: 'insufficient_evidence' },
      ],
      sources: [],
      language_signals: [],
      created_at: '2026-12-24T00:00:00Z',
    };

    render(<AnalysisSummary analysis={mockAnalysis} />);
    expect(screen.getByText('42%')).toBeInTheDocument();
    expect(screen.getByText('Emotional Language Score: 15%')).toBeInTheDocument();
    expect(screen.getAllByText('Insufficient Evidence')).toHaveLength(2);
    expect(screen.getByText('Unverified')).toBeInTheDocument();
  });
});

describe('NewAnalysisPage validation & sample mode', () => {
  it('opens Samples tab from ?mode=sample and rejects >50,000 char text client-side', () => {
    render(
      <MemoryRouter initialEntries={['/app/new?mode=sample']}>
        <NewAnalysisPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/Solid-State Battery Breakthrough/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText('Paste Text'));
    const textarea = screen.getByPlaceholderText(/Paste the full article text here/i);
    fireEvent.change(textarea, { target: { value: 'a'.repeat(50_005) } });
    fireEvent.click(screen.getByRole('button', { name: /Analyze Text/i }));

    expect(screen.getByText(/exceeds the maximum supported length/i)).toBeInTheDocument();
  });
});
