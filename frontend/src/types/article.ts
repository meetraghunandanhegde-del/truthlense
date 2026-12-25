export interface Article {
  id: number;
  title: string;
  url?: string | null;
  source_name?: string | null;
  source_domain?: string | null;
  author?: string | null;
  published_at?: string | null;
  content: string;
  content_hash?: string;
  created_at: string;
}

export interface NewsSearchResult {
  title: string;
  source: string;
  url: string;
  publishedAt: string;
  description: string;
  urlToImage?: string | null;
  domain: string;
}
