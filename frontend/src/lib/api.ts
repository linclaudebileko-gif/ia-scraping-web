const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface ScrapeRequest {
  url: string;
  respect_robots: boolean;
  crawl_entire_site: boolean;
  max_pages?: number;
}

export interface ScrapeResponse {
  id: string;
  url: string;
  title: string | null;
  description: string | null;
  keywords: string | null;
  headers: Record<string, string[]> | null;
  paragraphs: string | null;
  images: Array<{ url: string; alt: string }> | null;
  videos: string[] | null;
  internalLinks: string[] | null;
  externalLinks: string[] | null;
  pdfs: string[] | null;
  emails: string[] | null;
  phones: string[] | null;
  socials: string[] | null;
  tables: Array<{ headers: string[]; rows: string[][] }> | null;
  lists: string[][] | null;
  products: Array<{ name: string; price: string }> | null;
  faqs: Array<{ question: string; answer: string }> | null;
  seoMetadata: Record<string, string> | null;
  openGraph: Record<string, string> | null;
  jsonLd: any[] | null;
  analytics: Array<{ name: string; type: string }> | null;
  techStack: string[] | null;
  performance: { loadTimeMs: number; pageSizeBytes: number; isDynamic: boolean } | null;
  domStructure: string | null;
  createdAt: string;
}

export interface AIAnalysisResponse {
  id: string;
  scrapedPageId: string;
  summary: string;
  seoScore: number;
  seoAnalysis: { score: number; forces: string[]; faiblesses: string[]; recommandations: string[] };
  uxScore: number;
  uxAnalysis: { score: number; forces: string[]; faiblesses: string[]; recommandations: string[] };
  marketingScore: number;
  marketingAnalysis: { score: number; forces: string[]; faiblesses: string[]; recommandations: string[] };
  conversionScore: number;
  performanceScore: number;
  accessibilityScore: number;
  entities: { products: string[]; companies: string[]; people: string[] } | null;
  cleanedData: { cleanedSummary: string } | null;
  createdAt: string;
}

export interface ScrapeDetailsResponse extends ScrapeResponse {
  analysis: AIAnalysisResponse | null;
}

export interface HistoryItem {
  id: string;
  url: string;
  title: string;
  createdAt: string;
  status: string;
  techStack: string[] | null;
}

export interface CrawlProgressResponse {
  id: string;
  sitemapUrl: string;
  status: string;
  maxPages: number;
  pagesScrapedCount: number;
  createdAt: string;
  updatedAt: string;
  urlsQueue: string[];
  urlsScraped: string[];
}

/**
 * Perform an API fetch request with default headers.
 */
async function fetchAPI<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  
  // Retrieve token from Supabase localStorage if available
  let token = '';
  try {
    const supabaseAuth = localStorage.getItem('sb-auth-token');
    if (supabaseAuth) {
      const session = JSON.parse(supabaseAuth);
      token = session?.access_token || '';
    }
  } catch (e) {
    // Ignore error if running in server-side context
  }
  
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  } as HeadersInit;

  const config = {
    ...options,
    headers,
  };

  const response = await fetch(url, config);
  
  if (!response.ok) {
    const errText = await response.text();
    let errMsg = `API error: ${response.statusText}`;
    try {
      const errJson = JSON.parse(errText);
      errMsg = errJson.detail || errMsg;
    } catch {
      if (errText) errMsg = errText;
    }
    throw new Error(errMsg);
  }

  return response.json() as Promise<T>;
}

export const scraperAPI = {
  // Scrape single URL
  scrapeUrl: (req: ScrapeRequest): Promise<ScrapeResponse> => {
    return fetchAPI<ScrapeResponse>('/scrape/start', {
      method: 'POST',
      body: JSON.stringify(req),
    });
  },

  // Trigger Gemini Analysis
  analyzePage: (pageId: string): Promise<AIAnalysisResponse> => {
    return fetchAPI<AIAnalysisResponse>('/scrape/analyze', {
      method: 'POST',
      body: JSON.stringify({ scraped_page_id: pageId }),
    });
  },

  // Get full details (page + analysis)
  getDetails: (id: string): Promise<ScrapeDetailsResponse> => {
    return fetchAPI<ScrapeDetailsResponse>(`/scrape/details/${id}`);
  },

  // Sitemap bulk crawling
  startCrawl: (req: ScrapeRequest): Promise<CrawlProgressResponse> => {
    return fetchAPI<CrawlProgressResponse>('/scrape/crawl/start', {
      method: 'POST',
      body: JSON.stringify(req),
    });
  },

  pauseCrawl: (id: string): Promise<{ message: string }> => {
    return fetchAPI<{ message: string }>(`/scrape/crawl/${id}/pause`, { method: 'POST' });
  },

  resumeCrawl: (id: string): Promise<{ message: string }> => {
    return fetchAPI<{ message: string }>(`/scrape/crawl/${id}/resume`, { method: 'POST' });
  },

  getCrawlProgress: (id: string): Promise<CrawlProgressResponse> => {
    return fetchAPI<CrawlProgressResponse>(`/scrape/crawl/${id}/progress`);
  },

  // History operations
  getHistory: (query = '', tech = ''): Promise<HistoryItem[]> => {
    const params = new URLSearchParams();
    if (query) params.append('q', query);
    if (tech) params.append('tech', tech);
    return fetchAPI<HistoryItem[]>(`/history?${params.toString()}`);
  },

  deleteHistoryItem: (id: string): Promise<{ message: string }> => {
    return fetchAPI<{ message: string }>(`/history/${id}`, { method: 'DELETE' });
  },

  clearHistory: (): Promise<{ message: string }> => {
    return fetchAPI<{ message: string }>('/history', { method: 'DELETE' });
  },

  // Export link helper (returns the final url to open in browser for downloading)
  getExportUrl: (id: string, format: string): string => {
    return `${API_BASE_URL}/scrape/details/${id}/export?format=${format}`;
  }
};
