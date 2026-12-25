import { SystemStatusResponse, SettingsStatusResponse } from '../types/api';
import { Analysis, ClaimItem, SourceItem, EvidenceItem } from '../types/analysis';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

async function fetchJson<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = endpoint.startsWith('http') ? endpoint : `${BASE_URL}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
  try {
    const response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      let errorMessage = `Request failed with status ${response.status}`;
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch {
        // use default status message
      }
      throw new Error(errorMessage);
    }

    return await response.json();
  } catch (error: any) {
    if (error.name === 'TypeError' && error.message.includes('fetch')) {
      throw new Error('Could not connect to the TruthLens backend server. Please check if the backend is running on http://localhost:8000.');
    }
    throw error;
  }
}

export interface AnalysisInitiationResult {
  article_id: number;
  analysis_id: number;
  status: string;
  message: string;
}

export const api = {
  getHealth: () => fetchJson<{ status: string; app: string; version: string; demo_mode: boolean }>('/health'),
  getHealthServices: () => fetchJson<{ status: string; services: Record<string, string> }>('/health/services'),
  getSettingsStatus: () => fetchJson<SettingsStatusResponse>('/settings/status'),

  getSystemStatus: async (): Promise<SystemStatusResponse> => {
    try {
      const data = await fetchJson<{ status: string; services: Record<string, string> }>('/health/services');
      const settings = await fetchJson<any>('/settings/status').catch(() => ({}));
      return {
        status: data.status || 'operational',
        backend_version: '1.0.0',
        demo_mode: !!settings.demo_mode,
        ollama: {
          name: 'Ollama',
          status: data.services?.ollama === 'ok' ? 'operational' : 'offline',
          message:
            data.services?.ollama === 'ok'
              ? `Connected (${settings.ollama_model || 'llama3.2:3b'})`
              : 'Local Ollama not detected — using deterministic fallback',
          details: { model: settings.ollama_model || 'llama3.2:3b' },
        },
        news_api: {
          name: 'NewsAPI',
          status: settings.news_api_configured ? 'operational' : 'not_configured',
          message: settings.news_api_configured
            ? 'NewsAPI key configured in backend/.env'
            : 'Not configured — Demo Mode coverage active',
        },
        database: {
          name: 'SQLite Database',
          status: 'operational',
          details: {
            tavily_configured: !!settings.tavily_configured,
            enable_tavily: !!settings.enable_tavily,
          },
        },
        timestamp: new Date().toISOString(),
      };
    } catch {
      return {
        status: 'degraded',
        backend_version: '1.0.0',
        demo_mode: true,
        ollama: { name: 'Ollama', status: 'offline', details: { model: 'llama3.2:3b' } },
        news_api: { name: 'NewsAPI', status: 'not_configured' },
        database: { name: 'SQLite', status: 'operational' },
        timestamp: new Date().toISOString(),
      };
    }
  },

  // Analyses & History
  getHistory: () => fetchJson<Analysis[]>('/history'),
  clearHistory: () =>
    fetchJson<{ cleared: boolean; deleted_count: number; message: string }>('/history', {
      method: 'DELETE',
    }),
  getAnalysis: (id: string | number) => fetchJson<Analysis>(`/analyses/${id}`),
  getAnalysisStatus: (id: string | number) =>
    fetchJson<{
      id: number;
      status: string;
      progress_step: number;
      progress_percent?: number;
      progress_message?: string;
      error_message?: string;
    }>(`/analyses/${id}/status`),
  getAnalysisClaims: (id: string | number) => fetchJson<ClaimItem[]>(`/analyses/${id}/claims`),
  getAnalysisSources: (id: string | number) => fetchJson<SourceItem[]>(`/analyses/${id}/sources`),
  getAnalysisEvidence: (id: string | number) => fetchJson<EvidenceItem[]>(`/analyses/${id}/evidence`),
  getAnalysisReport: (id: string | number) =>
    fetchJson<{ analysis: Analysis; claims: ClaimItem[]; sources: SourceItem[]; evidence: EvidenceItem[] }>(
      `/analyses/${id}/report`
    ),
  deleteAnalysis: (id: string | number) =>
    fetchJson<{ deleted: boolean; id: number }>(`/analyses/${id}`, { method: 'DELETE' }),

  // Articles & Submission
  analyzeUrl: (url: string) =>
    fetchJson<AnalysisInitiationResult>('/articles/from-url', {
      method: 'POST',
      body: JSON.stringify({ url }),
    }),
  analyzeText: (payload: { content: string; title?: string; source_name?: string; url?: string; author?: string }) =>
    fetchJson<AnalysisInitiationResult>('/articles/from-text', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  analyzeSample: (sample_id: string) =>
    fetchJson<AnalysisInitiationResult>('/articles/from-sample', {
      method: 'POST',
      body: JSON.stringify({ sample_id }),
    }),
  analyzeSearchArticle: (payload: {
    title: string;
    content: string;
    source_name: string;
    url: string;
    source_domain?: string;
    author?: string;
    published_at?: string;
  }) =>
    fetchJson<AnalysisInitiationResult>('/articles/from-search', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // News search
  searchNews: (
    query: string,
    opts?: { sortBy?: string; language?: string; fromDate?: string }
  ) => {
    const params = new URLSearchParams({ q: query });
    if (opts?.sortBy) params.set('sort_by', opts.sortBy);
    if (opts?.language) params.set('language', opts.language);
    if (opts?.fromDate) params.set('from_date', opts.fromDate);
    return fetchJson<{ articles: any[]; total: number; demo: boolean; demo_message?: string }>(
      `/news/search?${params.toString()}`
    );
  },
};
