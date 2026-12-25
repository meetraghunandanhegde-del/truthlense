export const SAMPLE_ARTICLES = [
  {
    id: 'sample-ai-chip',
    title: 'Next-Gen Quantum-AI Hybrid Chip Slashes Data Center Power by 85%, Study Claims',
    source: 'TechPulse Daily (Sample Demo Article)',
    domain: 'techpulse-sample.io',
    category: 'Technology',
    published_at: '2026-03-10T14:30:00Z',
    content: `A Silicon Valley startup has unveiled what it describes as the world's first hybrid quantum-photonic AI accelerator, claiming it cuts server power consumption by an astounding 85% compared to existing GPUs. The company asserts that over 10,000 units are already deployed across Tier-1 cloud facilities in North America and Europe.

Industry analysts have expressed cautious optimism. Independent benchmark testing conducted by the National Semiconductor Research Lab verified a 42% reduction in typical matrix multiplication workloads, though researchers emphasized that real-world savings depend heavily on cooling infrastructure and model architecture.

Furthermore, competitors contend that photonic computing remains highly sensitive to ambient thermal fluctuations and that mass manufacturing at standard semiconductor yields has yet to be proven at commercial scale.

Some venture investors insist that conventional silicon architectures will be completely obsolete within eighteen months. However, supply chain records suggest that legacy hardware orders continue to grow at record volumes.`
  },
  {
    id: 'sample-ev-battery',
    title: 'Solid-State Battery Breakthrough Promises 1,000-Mile Range and 5-Minute Charging by 2027',
    source: 'Clean Energy Dispatch (Sample Demo Article)',
    domain: 'cleanenergy-sample.org',
    category: 'Electric Vehicles',
    published_at: '2026-02-18T09:15:00Z',
    content: `Automotive researchers announced a new ceramic solid-state electrolyte formulation that reportedly achieves 550 Watt-hours per kilogram at cell level. The research team stated that commercial passenger electric vehicles equipped with this technology will routinely exceed 1,000 miles on a single charge and recharge from 10% to 80% in under five minutes.

According to peer-reviewed data published in the Journal of Applied Electrochemistry, pouch cell prototypes successfully demonstrated 1,200 charge-discharge cycles with over 90% capacity retention at room temperature.

However, battery manufacturing specialists caution that scaling pouch cells to automotive-grade multi-layer battery packs involves unresolved mechanical stresses during rapid charging. Several leading automakers have set more conservative deployment targets, predicting pilot fleet trials no earlier than 2029 rather than widespread consumer availability by 2027.`
  },
  {
    id: 'sample-climate-ocean',
    title: 'Global Ocean Heat Content Reaches New High in 2025, Accelerating Coral Bleaching Cycles',
    source: 'Planetary Science Monitor (Sample Demo Article)',
    domain: 'planetary-sample.edu',
    category: 'Climate & Science',
    published_at: '2026-01-22T11:00:00Z',
    content: `An international consortium of marine scientists reports that the upper 2,000 meters of global oceans absorbed an estimated 310 zettajoules of excess heat in 2025, setting an unprecedented observational record since continuous satellite altimetry began in 1993.

The comprehensive observational dataset, compiled from over 4,000 automated Argo robotic floats, confirms that tropical reef ecosystems experienced prolonged thermal stress exceeding historical baselines by 1.8 standard deviations. Field surveys across the Indo-Pacific recorded extensive bleaching across 74% of surveyed barrier reefs.

Marine biologists caution that while localized micro-refugia offer temporary protection for heat-tolerant coral strains, sustained warm anomalies will likely compress natural recovery windows between bleaching events from decades to under three years.`
  }
];

export const ANALYSIS_STEPS = [
  { id: 'reading', label: 'Reading article', desc: 'Parsing content, metadata, and checking length limits' },
  { id: 'extracting_claims', label: 'Extracting claims', desc: 'Identifying factual statements, statistics, and assertions' },
  { id: 'searching_sources', label: 'Finding related coverage', desc: 'Querying news coverage and independent reporting' },
  { id: 'comparing_evidence', label: 'Comparing evidence', desc: 'Detecting supporting and contradicting coverage' },
  { id: 'evaluating_sources', label: 'Evaluating source quality', desc: 'Estimating baseline credibility and transparency' },
  { id: 'analyzing_language', label: 'Analyzing language signals', desc: 'Checking for sensationalism, false urgency, or emotional framing' },
  { id: 'generating_report', label: 'Preparing report', desc: 'Synthesizing evidence, confidence, and explanations' },
];

export const SUGGESTED_TOPICS = [
  'Artificial intelligence',
  'Electric vehicles',
  'Climate change',
  'Semiconductors',
  'Public health',
  'Clean energy',
  'Space exploration',
];
