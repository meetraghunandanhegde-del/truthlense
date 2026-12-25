export type AnalysisStatus =
  | 'pending'
  | 'running'
  | 'queued'
  | 'extracting'
  | 'extracting_claims'
  | 'searching_sources'
  | 'comparing_evidence'
  | 'analyzing_language'
  | 'generating_report'
  | 'completed'
  | 'failed';

export type OverallAssessment =
  | 'Mostly supported'
  | 'Mixed evidence'
  | 'Contains disputed claims'
  | 'Several claims need verification'
  | 'Insufficient evidence'
  | 'Primarily opinion or prediction'
  | string;

export type ClaimType = 'fact' | 'statistic' | 'prediction' | 'opinion' | string;

export type ClaimImportance = 'low' | 'medium' | 'high' | string;

export type Verdict =
  | 'supported'
  | 'mostly_supported'
  | 'partially_supported'
  | 'disputed'
  | 'unverified'
  | 'insufficient_evidence'
  | 'opinion'
  | 'prediction'
  | string;

export type EvidenceRelationship = 'supports' | 'contradicts' | 'partially_supports' | 'neutral' | string;

export interface EvidenceItem {
  id: number;
  claim_id: number;
  relationship_type: EvidenceRelationship;
  snippet: string;
  source_name: string;
  source_url: string;
  source_domain: string;
  relevance_score?: number | null;
}

export interface SourceItem {
  id: number;
  analysis_id: number;
  name: string;
  domain: string;
  url: string;
  credibility_score?: number | null;
  credibility_label?: string | null;
  source_type: string;
}

export interface ClaimItem {
  id: number;
  analysis_id: number;
  claim_number: number;
  text: string;
  claim_type: ClaimType;
  importance: ClaimImportance;
  verdict: Verdict;
  confidence?: number | null;
  explanation?: string | null;
  evidence_items?: EvidenceItem[];
}

export interface LanguageSignal {
  signal_name: string;
  severity: 'low' | 'medium' | 'high' | string;
  explanation: string;
  example_phrase?: string | null;
}

export interface ArticleInfo {
  id: number;
  title: string;
  source_name: string;
  source_domain?: string | null;
  url?: string | null;
  content?: string;
  author?: string | null;
  published_at?: string | null;
  retrieved_at?: string;
  input_method?: string;
}

export interface Analysis {
  id: number;
  article_id: number;
  status: AnalysisStatus;
  progress_step?: number;
  progress_percent?: number;
  progress_message?: string | null;
  error_message?: string | null;
  overall_assessment?: OverallAssessment | null;
  overall_confidence?: number | null;
  emotional_language_score?: number | null;
  emotional_language_label?: string | null;
  total_claims: number;
  supported_count: number;
  mostly_supported_count: number;
  partially_supported_count?: number;
  partial_count?: number;
  disputed_count: number;
  unverified_count: number;
  opinion_count: number;
  prediction_count: number;
  created_at: string;
  completed_at?: string | null;
  article?: ArticleInfo | null;
  claims?: ClaimItem[];
  sources?: SourceItem[];
}
