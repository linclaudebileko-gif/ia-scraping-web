from pydantic import BaseModel, Field, HttpUrl
from typing import List, Dict, Optional, Any
from datetime import datetime

# Request Schemas
class ScrapeRequest(BaseModel):
    url: str = Field(..., description="L'URL complète du site à scraper (ex: https://example.com)")
    respect_robots: bool = Field(True, description="Respecter les règles du fichier robots.txt")
    crawl_entire_site: bool = Field(False, description="Explorer récursivement tout le site via le sitemap")
    max_pages: int = Field(100, description="Nombre maximum de pages à explorer pour une exploration complète")
    exclude_paths: Optional[List[str]] = Field(None, description="Liste des chemins ou motifs à exclure (ex: ['/admin', '/private'])")

class AnalyzeRequest(BaseModel):
    scraped_page_id: str = Field(..., description="ID de la page scrapée à analyser avec l'IA")

# Structured Gemini Analysis Models (used for structured LLM parsing)
class SEOReport(BaseModel):
    score: int = Field(..., description="Score SEO global entre 0 et 100")
    forces: List[str] = Field(..., description="Points forts du SEO")
    faiblesses: List[str] = Field(..., description="Points faibles du SEO")
    recommandations: List[str] = Field(..., description="Actions d'optimisation SEO recommandées")

class UXReport(BaseModel):
    score: int = Field(..., description="Score UX global entre 0 et 100")
    forces: List[str] = Field(..., description="Points forts de l'UX")
    faiblesses: List[str] = Field(..., description="Points faibles de l'UX")
    recommandations: List[str] = Field(..., description="Actions d'optimisation UX recommandées")

class MarketingReport(BaseModel):
    score: int = Field(..., description="Score marketing global entre 0 et 100")
    forces: List[str] = Field(..., description="Points forts marketing et conversion")
    faiblesses: List[str] = Field(..., description="Points faibles marketing et conversion")
    recommandations: List[str] = Field(..., description="Actions marketing et conversion recommandées")

class EntityExtraction(BaseModel):
    products: List[str] = Field(..., description="Liste des produits ou services mentionnés sur le site")
    companies: List[str] = Field(..., description="Liste des entreprises ou marques associées")
    people: List[str] = Field(..., description="Liste des personnes physiques clés (fondateurs, équipe, etc.)")

class GeminiAnalysisSchema(BaseModel):
    summary: str = Field(..., description="Résumé complet, informatif et synthétique du site (en français, 2-3 paragraphes)")
    seoScore: int = Field(..., description="Score SEO sur 100")
    seoAnalysis: SEOReport
    uxScore: int = Field(..., description="Score UX sur 100")
    uxAnalysis: UXReport
    marketingScore: int = Field(..., description="Score marketing sur 100")
    marketingAnalysis: MarketingReport
    conversionScore: int = Field(..., description="Score de conversion sur 100")
    performanceScore: int = Field(..., description="Score estimé de performance de chargement sur 100")
    accessibilityScore: int = Field(..., description="Score estimé d'accessibilité sur 100")
    entities: EntityExtraction
    cleanedDataSummary: str = Field(..., description="Résumé nettoyé sans doublons de tous les contenus analysés du site")

# Response Schemas
class ScrapedPageResponse(BaseModel):
    id: str
    url: str
    title: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[str] = None
    headers: Optional[Dict[str, List[str]]] = None
    paragraphs: Optional[str] = None
    images: Optional[List[Dict[str, str]]] = None
    videos: Optional[List[str]] = None
    internalLinks: Optional[List[str]] = None
    externalLinks: Optional[List[str]] = None
    pdfs: Optional[List[str]] = None
    emails: Optional[List[str]] = None
    phones: Optional[List[str]] = None
    socials: Optional[List[str]] = None
    tables: Optional[List[Dict[str, Any]]] = None
    lists: Optional[List[List[str]]] = None
    products: Optional[List[Dict[str, str]]] = None
    faqs: Optional[List[Dict[str, str]]] = None
    seoMetadata: Optional[Dict[str, str]] = None
    openGraph: Optional[Dict[str, str]] = None
    jsonLd: Optional[List[Dict[str, Any]]] = None
    analytics: Optional[List[Dict[str, str]]] = None
    techStack: Optional[List[str]] = None
    performance: Optional[Dict[str, Any]] = None
    domStructure: Optional[str] = None
    createdAt: datetime

class AIAnalysisResponse(BaseModel):
    id: str
    scrapedPageId: str
    summary: str
    seoScore: int
    seoAnalysis: Dict[str, Any]
    uxScore: int
    uxAnalysis: Dict[str, Any]
    marketingScore: int
    marketingAnalysis: Dict[str, Any]
    conversionScore: int
    performanceScore: int
    accessibilityScore: int
    entities: Optional[Dict[str, Any]] = None
    cleanedData: Optional[Dict[str, Any]] = None
    createdAt: datetime

class ScrapedPageDetailResponse(ScrapedPageResponse):
    analysis: Optional[AIAnalysisResponse] = None

class HistoryListResponse(BaseModel):
    id: str
    url: str
    title: Optional[str] = None
    createdAt: datetime
    status: str = "SUCCESS"  # or FAILED
    techStack: Optional[List[str]] = None

# Crawl Control & Progress
class CrawlProgressResponse(BaseModel):
    id: str
    sitemapUrl: str
    status: str
    maxPages: int
    pagesScrapedCount: int
    createdAt: datetime
    updatedAt: datetime
    urlsQueue: List[str]
    urlsScraped: List[str]
