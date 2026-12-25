import axios from 'axios';
import type { Analysis, AnalysisStatus, ForwardCheckResponse, NewsArticle } from '../types';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const api = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail =
      error?.response?.data?.detail ||
      error?.response?.data?.message ||
      error?.message ||
      'Request failed. Please try again.';
    return Promise.reject(new Error(typeof detail === 'string' ? detail : JSON.stringify(detail)));
  }
);

export async function analyzeUrl(url: string): Promise<{ article_id: number; analysis_id: number }> {
  const res = await api.post('/articles/from-url', { url });
  return res.data;
}

export async function analyzeText(
  title: string,
  content: string,
  source_name?: string
): Promise<{ article_id: number; analysis_id: number }> {
  const res = await api.post('/articles/from-text', { title, content, source_name });
  return res.data;
}

export async function analyzeSample(
  sample_id: string
): Promise<{ article_id: number; analysis_id: number }> {
  const res = await api.post('/articles/from-sample', { sample_id });
  return res.data;
}

export async function analyzeSearchArticle(
  article: NewsArticle
): Promise<{ article_id: number; analysis_id: number }> {
  const res = await api.post('/articles/from-search', article);
  return res.data;
}

export async function getAnalysisStatus(id: number): Promise<AnalysisStatus> {
  const res = await api.get(`/analyses/${id}/status`);
  return res.data;
}

export async function getAnalysis(id: number): Promise<Analysis> {
  const res = await api.get(`/analyses/${id}`);
  return res.data;
}

export async function getAnalyses(): Promise<Analysis[]> {
  const res = await api.get('/analyses');
  return res.data;
}

export async function deleteAnalysis(id: number): Promise<void> {
  await api.delete(`/analyses/${id}`);
}

export async function searchNews(
  query: string,
  page = 1
): Promise<{ articles: NewsArticle[]; totalResults: number }> {
  const res = await api.get('/news/search', { params: { q: query, page } });
  return res.data;
}

export async function getTopics(): Promise<string[]> {
  const res = await api.get('/news/topics');
  return res.data;
}

export async function checkHealth(): Promise<{ status: string; ollama_available: boolean }> {
  const res = await api.get('/health');
  return res.data;
}

export async function checkForward(text: string): Promise<ForwardCheckResponse> {
  const res = await api.post('/forward-check', { text });
  return res.data;
}

export default api;
