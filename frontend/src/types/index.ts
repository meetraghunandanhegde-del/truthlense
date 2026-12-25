export interface Article {
  id: number;
  title?: string;
  author?: string;
  source_name?: string;
  source_domain?: string;
  url?: string;
  content: string;
  content_hash?: string;
  published_at?: string;
  created_at: string;
}

export interface Claim {
  id: number;
  analysis_id: number;
  claim_number: number;
  text: string;
  claim_type: 'fact' | 'statistic' | 'prediction' | 'opinion';
  importance: 'low' | 'medium' | 'high';
  verdict: 'supported' | 'mostly_supported' | 'partially_supported' | 'disputed' | 'unverified' | 'insufficient_evidence' | 'opinion' | 'prediction';
  confidence: number;
  explanation?: string;
  emotional_flag: boolean;
  evidence_items?: Evidence[];
}

export interface Evidence {
  id: number;
  claim_id: number;
  source_id?: number;
  content?: string;
  snippet?: string;
  relationship_type?: string;
  source_name?: string;
  source_url?: string;
  source_domain?: string;
  relevance_score?: number | null;
  supports_claim?: boolean;
  source?: Source;
}

export interface Source {
  id: number;
  analysis_id: number;
  title?: string;
  name?: string;
  url?: string;
  domain?: string;
  published_at?: string;
  description?: string;
  credibility_score?: number | null;
  credibility_label?: string | null;
  source_type?: string;
}

export interface LanguageSignal {
  signal_name: string;
  severity: 'low' | 'medium' | 'high' | string;
  explanation: string;
  example_phrase?: string | null;
}

export interface Analysis {
  id: number;
  article_id: number;
  status: 'pending' | 'running' | 'completed' | 'failed';
  current_step: number;
  total_steps: number;
  progress_percent: number;
  overall_assessment?: string;
  overall_confidence?: number;
  emotional_language_score?: number;
  emotional_language_label?: string;
  language_signals?: LanguageSignal[];
  error_message?: string;
  is_demo: boolean;
  created_at: string;
  completed_at?: string;
  article?: Article;
  claims?: Claim[];
  sources?: Source[];
}

export interface AnalysisStatus {
  id: number;
  status: string;
  current_step?: number;
  progress_step?: number;
  total_steps?: number;
  progress_percent?: number;
  current_step_name?: string;
  progress_message?: string;
  error_message?: string;
}

export interface NewsArticle {
  title: string;
  description?: string;
  url: string;
  source: { name: string };
  publishedAt?: string;
  urlToImage?: string;
  content?: string;
}

export interface FactCheckMatch {
  reviewed_claim: string;
  claimant?: string | null;
  publisher: string;
  publisher_site?: string | null;
  rating: string;
  review_date?: string | null;
  url?: string | null;
  title?: string | null;
  is_same_claim: boolean;
  match_label: 'Match' | 'Related, may not be the same claim';
  mismatch_reason?: string | null;
}

export interface ForwardClaimResult {
  claim_number: number;
  claim_text: string;
  claim_type: string;
  status: 'matched' | 'no_match' | 'api_error';
  notice?: string | null;
  matches: FactCheckMatch[];
}

export interface ForwardCheckResponse {
  checked_at: string;
  api_configured: boolean;
  extracted_count: number;
  error_message?: string | null;
  claims: ForwardClaimResult[];
  disclaimer: string;
}
