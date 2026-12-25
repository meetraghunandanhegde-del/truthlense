export interface ServiceStatus {
  name: string;
  status: 'operational' | 'degraded' | 'not_configured' | 'offline';
  message?: string;
  details?: Record<string, any>;
}

export interface SystemStatusResponse {
  status: string;
  backend_version: string;
  demo_mode: boolean;
  ollama: ServiceStatus;
  news_api: ServiceStatus;
  database: ServiceStatus;
  timestamp: string;
}

export interface SettingsStatusResponse {
  app_env: string;
  demo_mode: boolean;
  ollama_base_url: string;
  ollama_model: string;
  news_api_configured: boolean;
  tavily_configured: boolean;
  enable_tavily: boolean;
  enable_fact_check_api: boolean;
  max_article_characters: number;
  max_claims_per_article: number;
}

export interface ApiError {
  error: string;
  message: string;
  detail?: string;
}
