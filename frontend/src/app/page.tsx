'use client';

import React, { useState, useEffect, useRef } from 'react';
import { 
  Globe, Search, Trash2, ShieldAlert, BarChart3, Database, Clock, 
  Settings, User, Moon, Sun, Download, Loader2, Play, Pause, 
  ExternalLink, ChevronRight, CheckCircle2, AlertCircle, FileText, 
  HelpCircle, Sparkles, Server, Mail, Phone, Share2, Layers, 
  FileSpreadsheet, Image as ImageIcon, Video, Link2, ListCollapse, Eye
} from 'lucide-react';
import { scraperAPI, ScrapeResponse, AIAnalysisResponse, ScrapeDetailsResponse, HistoryItem, CrawlProgressResponse } from '../lib/api';

export default function Dashboard() {
  // Navigation
  const [activeTab, setActiveTab] = useState<'scraper' | 'history' | 'analytics'>('scraper');
  const [isDarkMode, setIsDarkMode] = useState(true);
  
  // Scraper Form State
  const [urlInput, setUrlInput] = useState('');
  const [respectRobots, setRespectRobots] = useState(true);
  const [crawlEntireSite, setCrawlEntireSite] = useState(false);
  const [maxPages, setMaxPages] = useState(10);
  const [excludePaths, setExcludePaths] = useState('');

  // Scraping Execution State
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStep, setLoadingStep] = useState('');
  const [currentScrapeId, setCurrentScrapeId] = useState<string | null>(null);
  const [scrapeDetails, setScrapeDetails] = useState<ScrapeDetailsResponse | null>(null);
  
  // Crawler Progress State
  const [crawlProgress, setCrawlProgress] = useState<CrawlProgressResponse | null>(null);
  const [crawlLogs, setCrawlLogs] = useState<string[]>([]);
  const crawlIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // History State
  const [historyList, setHistoryList] = useState<HistoryItem[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [techFilter, setTechFilter] = useState('');
  const [isHistoryLoading, setIsHistoryLoading] = useState(false);

  // Result view active sub-tab
  const [resultSubTab, setResultSubTab] = useState<'ai' | 'tech' | 'content' | 'assets' | 'json'>('ai');

  // Load history on mount
  useEffect(() => {
    fetchHistory();
    // Load default theme
    if (typeof window !== 'undefined') {
      const isLight = document.documentElement.classList.contains('light');
      setIsDarkMode(!isLight);
    }
  }, []);

  // Poll crawl progress when a crawl is running
  useEffect(() => {
    if (crawlProgress && crawlProgress.status === 'RUNNING') {
      crawlIntervalRef.current = setInterval(async () => {
        try {
          const progress = await scraperAPI.getCrawlProgress(crawlProgress.id);
          setCrawlProgress(progress);
          
          // Generate simulated crawler logs based on progress
          const unscrapedCount = progress.urlsQueue.length;
          const scrapedCount = progress.urlsScraped.length;
          
          const logs = [
            `[System] Statut: Exploration en cours...`,
            `[System] Total analysés: ${scrapedCount} pages sur un maximum de ${progress.maxPages}.`,
            `[Queue] Pages restantes dans la file d'attente: ${unscrapedCount}`,
          ];
          
          if (progress.urlsScraped.length > 0) {
            logs.push(`[Scraped] Dernier lien traité: ${progress.urlsScraped[progress.urlsScraped.length - 1]}`);
          }
          
          setCrawlLogs(logs);

          if (progress.status !== 'RUNNING') {
            if (crawlIntervalRef.current) clearInterval(crawlIntervalRef.current);
            // If completed, load history and automatically open the first crawled page
            fetchHistory();
            if (progress.status === 'COMPLETED' && progress.urlsScraped.length > 0) {
              setLoadingStep('Chargement des résultats de l\'exploration...');
              // Let's fetch history to find the ID of the scraped page
              const hist = await scraperAPI.getHistory();
              const match = hist.find(h => h.url === progress.sitemapUrl || progress.urlsScraped.includes(h.url));
              if (match) {
                viewScrapeDetails(match.id);
              }
            }
          }
        } catch (err) {
          console.error("Error polling crawl progress:", err);
        }
      }, 2000);
    } else {
      if (crawlIntervalRef.current) {
        clearInterval(crawlIntervalRef.current);
      }
    }

    return () => {
      if (crawlIntervalRef.current) clearInterval(crawlIntervalRef.current);
    };
  }, [crawlProgress]);

  // Dark Mode Toggle
  const toggleTheme = () => {
    if (isDarkMode) {
      document.documentElement.classList.remove('dark');
      document.documentElement.classList.add('light');
      localStorage.theme = 'light';
      setIsDarkMode(false);
    } else {
      document.documentElement.classList.remove('light');
      document.documentElement.classList.add('dark');
      localStorage.theme = 'dark';
      setIsDarkMode(true);
    }
  };

  // Fetch History List
  const fetchHistory = async (query = '', tech = '') => {
    setIsHistoryLoading(true);
    try {
      const data = await scraperAPI.getHistory(query, tech);
      setHistoryList(data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsHistoryLoading(false);
    }
  };

  // Run Scraper or Crawler
  const handleScrape = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!urlInput) return;

    // Reset results
    setScrapeDetails(null);
    setCrawlProgress(null);
    setIsLoading(true);
    setCurrentScrapeId(null);
    setCrawlLogs([]);

    const payload = {
      url: urlInput,
      respect_robots: respectRobots,
      crawl_entire_site: crawlEntireSite,
      max_pages: maxPages,
    };

    try {
      if (crawlEntireSite) {
        setLoadingStep('Recherche du sitemap et lancement de l\'exploration...');
        const progress = await scraperAPI.startCrawl(payload);
        setCrawlProgress(progress);
        setLoadingStep('');
      } else {
        setLoadingStep('Scraping de la page web (BeautifulSoup / Playwright)...');
        const scrapeRes = await scraperAPI.scrapeUrl(payload);
        
        setLoadingStep('Génération de l\'audit IA par Gemini 2.5 Flash...');
        const analysisRes = await scraperAPI.analyzePage(scrapeRes.id);
        
        setScrapeDetails({
          ...scrapeRes,
          analysis: analysisRes
        });
        
        setCurrentScrapeId(scrapeRes.id);
        fetchHistory();
      }
    } catch (err: any) {
      alert(`Erreur: ${err.message || 'Une erreur inconnue est survenue'}`);
    } finally {
      setIsLoading(false);
      setLoadingStep('');
    }
  };

  // Open Details of a previous scrape
  const viewScrapeDetails = async (id: string) => {
    setIsLoading(true);
    setLoadingStep('Chargement des résultats...');
    try {
      const data = await scraperAPI.getDetails(id);
      setScrapeDetails(data);
      setCurrentScrapeId(id);
      setActiveTab('scraper');
      setResultSubTab('ai');
    } catch (err: any) {
      alert(`Erreur: ${err.message}`);
    } finally {
      setIsLoading(false);
      setLoadingStep('');
    }
  };

  // Delete Scrape
  const handleDeleteItem = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm('Voulez-vous vraiment supprimer cet enregistrement ?')) return;
    try {
      await scraperAPI.deleteHistoryItem(id);
      setHistoryList(historyList.filter(item => item.id !== id));
      if (currentScrapeId === id) {
        setScrapeDetails(null);
        setCurrentScrapeId(null);
      }
    } catch (err: any) {
      alert(`Erreur: ${err.message}`);
    }
  };

  // Clear All History
  const handleClearHistory = async () => {
    if (!confirm('ATTENTION: Voulez-vous supprimer tout votre historique de scraping ?')) return;
    try {
      await scraperAPI.clearHistory();
      setHistoryList([]);
      setScrapeDetails(null);
      setCurrentScrapeId(null);
    } catch (err: any) {
      alert(`Erreur: ${err.message}`);
    }
  };

  // Crawler Pause/Resume
  const handlePauseCrawl = async () => {
    if (!crawlProgress) return;
    try {
      await scraperAPI.pauseCrawl(crawlProgress.id);
      setCrawlProgress({
        ...crawlProgress,
        status: 'PAUSED'
      });
      setCrawlLogs(prev => [...prev, `[System] Exploration suspendue par l'utilisateur.`]);
    } catch (err: any) {
      alert(`Erreur: ${err.message}`);
    }
  };

  const handleResumeCrawl = async () => {
    if (!crawlProgress) return;
    try {
      await scraperAPI.resumeCrawl(crawlProgress.id);
      setCrawlProgress({
        ...crawlProgress,
        status: 'RUNNING'
      });
      setCrawlLogs(prev => [...prev, `[System] Exploration reprise...`]);
    } catch (err: any) {
      alert(`Erreur: ${err.message}`);
    }
  };

  return (
    <div className="flex flex-col md:flex-row min-h-screen bg-zinc-50 dark:bg-zinc-950 text-zinc-900 dark:text-zinc-100 transition-colors duration-200">
      
      {/* Sidebar Navigation */}
      <aside className="w-full md:w-64 border-b md:border-b-0 md:border-r border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6 flex flex-col justify-between">
        <div>
          {/* Logo */}
          <div className="flex items-center gap-3 mb-8">
            <div className="w-9 h-9 rounded-lg bg-zinc-900 dark:bg-zinc-100 flex items-center justify-center text-white dark:text-zinc-900 font-bold shadow-md">
              S
            </div>
            <div>
              <h1 className="font-bold text-lg leading-none">ScraperAI</h1>
              <span className="text-xs text-zinc-500 dark:text-zinc-400">SaaS d'Audit Automatisé</span>
            </div>
          </div>

          {/* Nav Links */}
          <nav className="space-y-1.5">
            <button 
              onClick={() => setActiveTab('scraper')}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                activeTab === 'scraper' 
                  ? 'bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-50' 
                  : 'text-zinc-600 dark:text-zinc-400 hover:bg-zinc-50 dark:hover:bg-zinc-800/50 hover:text-zinc-900 dark:hover:text-zinc-100'
              }`}
            >
              <Globe className="w-4.5 h-4.5" />
              Scraper de Site
            </button>
            <button 
              onClick={() => { setActiveTab('history'); fetchHistory(searchQuery, techFilter); }}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                activeTab === 'history' 
                  ? 'bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-50' 
                  : 'text-zinc-600 dark:text-zinc-400 hover:bg-zinc-50 dark:hover:bg-zinc-800/50 hover:text-zinc-900 dark:hover:text-zinc-100'
              }`}
            >
              <Database className="w-4.5 h-4.5" />
              Historique
            </button>
            <button 
              onClick={() => setActiveTab('analytics')}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                activeTab === 'analytics' 
                  ? 'bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-50' 
                  : 'text-zinc-600 dark:text-zinc-400 hover:bg-zinc-50 dark:hover:bg-zinc-800/50 hover:text-zinc-900 dark:hover:text-zinc-100'
              }`}
            >
              <BarChart3 className="w-4.5 h-4.5" />
              Statistiques & KPIs
            </button>
          </nav>
        </div>

        {/* Footer Sidebar Controls */}
        <div className="pt-6 border-t border-zinc-100 dark:border-zinc-800 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-full bg-zinc-200 dark:bg-zinc-700 flex items-center justify-center">
                <User className="w-4 h-4 text-zinc-600 dark:text-zinc-300" />
              </div>
              <div>
                <p className="text-xs font-semibold leading-tight">Développeur</p>
                <p className="text-[10px] text-zinc-500">dev@example.com</p>
              </div>
            </div>
            <button 
              onClick={toggleTheme}
              className="p-1.5 rounded-md hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-500 dark:text-zinc-400 transition"
              title="Changer de thème"
            >
              {isDarkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
          </div>
          <div className="text-[10px] text-zinc-400 dark:text-zinc-500 text-center">
            Modèle Gemini 2.5 Flash
          </div>
        </div>
      </aside>

      {/* Main Content Pane */}
      <main className="flex-1 p-6 md:p-10 overflow-y-auto max-w-7xl mx-auto w-full">
        
        {/* VIEW 1: SCRAPER BOARD */}
        {activeTab === 'scraper' && (
          <div className="space-y-8">
            <div>
              <h2 className="text-2xl font-bold tracking-tight mb-1">Scraper & Audit intelligent par IA</h2>
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                Collez une URL publique pour en extraire les textes, images, métadonnées, technologies, et générer un audit complet de performance, SEO et UX.
              </p>
            </div>

            {/* Input Form */}
            <form onSubmit={handleScrape} className="p-6 bg-white dark:bg-zinc-900 rounded-xl border border-zinc-200 dark:border-zinc-800 shadow-sm space-y-4">
              <div className="flex flex-col md:flex-row gap-3">
                <div className="relative flex-1">
                  <Globe className="absolute left-3.5 top-3.5 w-4.5 h-4.5 text-zinc-400" />
                  <input 
                    type="url" 
                    placeholder="https://example.com" 
                    value={urlInput}
                    onChange={(e) => setUrlInput(e.target.value)}
                    required
                    className="w-full pl-11 pr-4 py-3 bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-zinc-900 dark:focus:ring-zinc-100 transition"
                  />
                </div>
                <button 
                  type="submit" 
                  disabled={isLoading || (crawlProgress?.status === 'RUNNING')}
                  className="px-6 py-3 bg-zinc-900 dark:bg-zinc-50 text-white dark:text-zinc-900 font-medium rounded-lg text-sm hover:bg-zinc-800 dark:hover:bg-zinc-100 transition shadow flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
                >
                  {isLoading ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Scraping...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4" />
                      Scraper le site
                    </>
                  )}
                </button>
              </div>

              {/* Advanced Configurations */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-4 border-t border-zinc-100 dark:border-zinc-800/80 text-xs">
                <label className="flex items-center gap-2.5 cursor-pointer">
                  <input 
                    type="checkbox" 
                    checked={respectRobots} 
                    onChange={(e) => setRespectRobots(e.target.checked)}
                    className="w-4 h-4 rounded border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 text-zinc-900 focus:ring-0" 
                  />
                  <div>
                    <span className="font-semibold block">Respecter robots.txt</span>
                    <span className="text-zinc-400">Éviter d'explorer les pages protégées</span>
                  </div>
                </label>

                <label className="flex items-center gap-2.5 cursor-pointer">
                  <input 
                    type="checkbox" 
                    checked={crawlEntireSite} 
                    onChange={(e) => setCrawlEntireSite(e.target.checked)}
                    className="w-4 h-4 rounded border-zinc-300 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-950 text-zinc-900 focus:ring-0" 
                  />
                  <div>
                    <span className="font-semibold block">Scraper tout le site</span>
                    <span className="text-zinc-400">Parcourir récursivement via le Sitemap</span>
                  </div>
                </label>

                {crawlEntireSite && (
                  <div className="space-y-1">
                    <span className="font-semibold block text-zinc-700 dark:text-zinc-300">Limite de pages</span>
                    <input 
                      type="number" 
                      min="1" 
                      max="100" 
                      value={maxPages} 
                      onChange={(e) => setMaxPages(parseInt(e.target.value) || 10)}
                      className="w-full px-3 py-1.5 bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 rounded text-xs focus:outline-none"
                    />
                  </div>
                )}
              </div>
            </form>

            {/* Spinner loader state */}
            {isLoading && (
              <div className="flex flex-col items-center justify-center py-12 space-y-4">
                <Loader2 className="w-10 h-10 animate-spin text-zinc-900 dark:text-zinc-100" />
                <p className="text-sm font-medium text-zinc-600 dark:text-zinc-400 animate-pulse">{loadingStep}</p>
              </div>
            )}

            {/* Sitemap Crawling Progress Panel */}
            {crawlProgress && (
              <div className="p-6 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl shadow-sm space-y-6">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-bold text-lg flex items-center gap-2">
                      <Layers className="w-5 h-5 text-indigo-500" />
                      Exploration de site en cours
                    </h3>
                    <p className="text-xs text-zinc-500">{crawlProgress.sitemapUrl}</p>
                  </div>
                  <span className={`px-2.5 py-1 rounded-full text-xs font-semibold uppercase tracking-wider ${
                    crawlProgress.status === 'RUNNING' ? 'bg-green-100 dark:bg-green-950/80 text-green-700 dark:text-green-300' :
                    crawlProgress.status === 'PAUSED' ? 'bg-yellow-100 dark:bg-yellow-950/80 text-yellow-700 dark:text-yellow-300' :
                    'bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400'
                  }`}>
                    {crawlProgress.status}
                  </span>
                </div>

                {/* Progress bar */}
                <div className="space-y-2">
                  <div className="flex justify-between text-xs font-semibold">
                    <span>Progression du scan</span>
                    <span>{crawlProgress.pagesScrapedCount} / {crawlProgress.maxPages} pages</span>
                  </div>
                  <div className="w-full bg-zinc-100 dark:bg-zinc-800 rounded-full h-3.5 overflow-hidden">
                    <div 
                      className="bg-indigo-600 h-full transition-all duration-500 ease-out" 
                      style={{ width: `${Math.min((crawlProgress.pagesScrapedCount / crawlProgress.maxPages) * 100, 100)}%` }}
                    />
                  </div>
                </div>

                {/* Control Panel buttons */}
                <div className="flex gap-3">
                  {crawlProgress.status === 'RUNNING' ? (
                    <button 
                      onClick={handlePauseCrawl}
                      className="px-4 py-2 border border-zinc-200 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-zinc-800 rounded-lg text-sm font-medium transition flex items-center gap-2 cursor-pointer"
                    >
                      <Pause className="w-4 h-4" /> Suspendre
                    </button>
                  ) : crawlProgress.status === 'PAUSED' ? (
                    <button 
                      onClick={handleResumeCrawl}
                      className="px-4 py-2 bg-indigo-600 text-white hover:bg-indigo-700 rounded-lg text-sm font-medium transition flex items-center gap-2 cursor-pointer"
                    >
                      <Play className="w-4 h-4" /> Reprendre
                    </button>
                  ) : null}
                </div>

                {/* Crawler Live logs */}
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">Logs en temps réel</h4>
                  <div className="bg-zinc-950 text-zinc-300 font-mono text-xs p-4 rounded-lg h-32 overflow-y-auto space-y-1 scrollbar">
                    {crawlLogs.map((log, idx) => (
                      <div key={idx}>{log}</div>
                    ))}
                    {crawlLogs.length === 0 && (
                      <div className="text-zinc-500">Lancement de la queue d'indexation...</div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Scrape results visualizer */}
            {scrapeDetails && (
              <div className="space-y-6">
                
                {/* Result header banner */}
                <div className="p-6 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                  <div>
                    <h3 className="font-bold text-lg leading-tight flex items-center gap-2">
                      <CheckCircle2 className="w-5 h-5 text-green-500" />
                      {scrapeDetails.title || 'Audit de page web'}
                    </h3>
                    <a href={scrapeDetails.url} target="_blank" rel="noreferrer" className="text-xs text-zinc-500 hover:underline flex items-center gap-1 mt-1">
                      {scrapeDetails.url} <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                  
                  {/* Export Options */}
                  <div className="flex flex-wrap gap-2">
                    <span className="text-xs text-zinc-400 mr-2 flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5" />
                      {scrapeDetails.performance?.loadTimeMs} ms
                    </span>
                    
                    {/* Exports Dropdown */}
                    <div className="relative group">
                      <button className="px-4 py-2 bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-900 font-medium rounded-lg text-xs hover:bg-zinc-800 dark:hover:bg-zinc-200 transition flex items-center gap-1.5 cursor-pointer">
                        <Download className="w-3.5 h-3.5" /> Exporter le rapport
                      </button>
                      
                      <div className="absolute right-0 top-full mt-1.5 w-44 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg shadow-xl py-1 hidden group-hover:block z-10">
                        {['json', 'csv', 'excel', 'pdf', 'markdown', 'docx'].map((fmt) => (
                          <a 
                            key={fmt}
                            href={scraperAPI.getExportUrl(scrapeDetails.id, fmt)}
                            target="_blank"
                            rel="noreferrer"
                            className="w-full text-left px-4 py-2 text-xs hover:bg-zinc-50 dark:hover:bg-zinc-800/80 block uppercase font-semibold text-zinc-700 dark:text-zinc-300"
                          >
                            Format {fmt}
                          </a>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Score Dials Ring */}
                {scrapeDetails.analysis && (
                  <div className="grid grid-cols-2 md:grid-cols-6 gap-4">
                    {[
                      { label: "Score SEO", score: scrapeDetails.analysis.seoScore, color: "text-emerald-500" },
                      { label: "Score UX", score: scrapeDetails.analysis.uxScore, color: "text-blue-500" },
                      { label: "Marketing", score: scrapeDetails.analysis.marketingScore, color: "text-indigo-500" },
                      { label: "Performance", score: scrapeDetails.analysis.performanceScore, color: "text-orange-500" },
                      { label: "Accessibilité", score: scrapeDetails.analysis.accessibilityScore, color: "text-violet-500" },
                      { label: "Conversion", score: scrapeDetails.analysis.conversionScore, color: "text-pink-500" }
                    ].map((dial, idx) => (
                      <div key={idx} className="p-4 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl flex flex-col items-center justify-center text-center shadow-sm">
                        <span className="text-xs text-zinc-500 dark:text-zinc-400 block mb-2">{dial.label}</span>
                        <div className="relative w-16 h-16 flex items-center justify-center">
                          {/* Circular progress background */}
                          <svg className="w-full h-full transform -rotate-90">
                            <circle cx="32" cy="32" r="28" stroke="currentColor" strokeWidth="4.5" fill="transparent" className="text-zinc-100 dark:text-zinc-800" />
                            <circle cx="32" cy="32" r="28" stroke="currentColor" strokeWidth="4.5" fill="transparent" 
                                    strokeDasharray={2 * Math.PI * 28} 
                                    strokeDashoffset={2 * Math.PI * 28 * (1 - dial.score / 100)} 
                                    className={dial.color} />
                          </svg>
                          <span className="absolute text-sm font-bold">{dial.score}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Sub Tab Navigation */}
                <div className="border-b border-zinc-200 dark:border-zinc-800 flex overflow-x-auto text-sm">
                  {[
                    { id: 'ai', label: 'Rapport AI Agent', icon: Sparkles },
                    { id: 'tech', label: 'Tech Stack & Contacts', icon: Server },
                    { id: 'content', label: 'DOM & Contenu', icon: ListCollapse },
                    { id: 'assets', label: 'Fichiers & Liens', icon: ImageIcon },
                    { id: 'json', label: 'JSON Brut', icon: FileText }
                  ].map((subTab) => {
                    const Icon = subTab.icon;
                    return (
                      <button 
                        key={subTab.id}
                        onClick={() => setResultSubTab(subTab.id as any)}
                        className={`flex items-center gap-2 px-5 py-3 border-b-2 font-medium transition cursor-pointer shrink-0 ${
                          resultSubTab === subTab.id 
                            ? 'border-zinc-900 dark:border-zinc-100 text-zinc-900 dark:text-zinc-100' 
                            : 'border-transparent text-zinc-500 dark:text-zinc-400 hover:text-zinc-800 dark:hover:text-zinc-200'
                        }`}
                      >
                        <Icon className="w-4 h-4" />
                        {subTab.label}
                      </button>
                    )
                  })}
                </div>

                {/* Sub Tab Contents */}
                <div className="min-h-[400px]">
                  
                  {/* SUBTAB 1: AI REPORT */}
                  {resultSubTab === 'ai' && scrapeDetails.analysis && (
                    <div className="space-y-6">
                      
                      {/* Executive Summary */}
                      <div className="p-6 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl shadow-sm space-y-3">
                        <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider">Résumé de Synthèse</h4>
                        <p className="text-sm leading-relaxed text-zinc-800 dark:text-zinc-300">
                          {scrapeDetails.analysis.summary}
                        </p>
                      </div>

                      {/* SWOT Matrix Audits */}
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        {[
                          { title: "SEO", report: scrapeDetails.analysis.seoAnalysis },
                          { title: "UX", report: scrapeDetails.analysis.uxAnalysis },
                          { title: "Marketing & Conversion", report: scrapeDetails.analysis.marketingAnalysis }
                        ].map((audit, idx) => (
                          <div key={idx} className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                            <div className="flex justify-between items-center border-b border-zinc-100 dark:border-zinc-800/80 pb-3">
                              <h4 className="font-bold text-base">{audit.title}</h4>
                              <span className="text-xs font-bold px-2 py-0.5 bg-zinc-100 dark:bg-zinc-800 rounded">
                                Score: {audit.report.score}/100
                              </span>
                            </div>

                            <div className="space-y-3 text-xs">
                              {audit.report.forces && audit.report.forces.length > 0 && (
                                <div>
                                  <span className="font-bold text-emerald-500 block mb-1">Forces</span>
                                  <ul className="space-y-1.5 list-disc pl-4 text-zinc-600 dark:text-zinc-400">
                                    {audit.report.forces.map((f, i) => <li key={i}>{f}</li>)}
                                  </ul>
                                </div>
                              )}
                              {audit.report.faiblesses && audit.report.faiblesses.length > 0 && (
                                <div className="pt-2">
                                  <span className="font-bold text-red-500 block mb-1">Faiblesses</span>
                                  <ul className="space-y-1.5 list-disc pl-4 text-zinc-600 dark:text-zinc-400">
                                    {audit.report.faiblesses.map((f, i) => <li key={i}>{f}</li>)}
                                  </ul>
                                </div>
                              )}
                              {audit.report.recommandations && audit.report.recommandations.length > 0 && (
                                <div className="pt-2">
                                  <span className="font-bold text-indigo-500 block mb-1">Recommandations</span>
                                  <ul className="space-y-1.5 list-disc pl-4 text-zinc-600 dark:text-zinc-400">
                                    {audit.report.recommandations.map((f, i) => <li key={i}>{f}</li>)}
                                  </ul>
                                </div>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>

                      {/* Entities Extracted */}
                      {scrapeDetails.analysis.entities && (
                        <div className="p-6 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl shadow-sm space-y-4">
                          <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider flex items-center gap-1.5">
                            <Sparkles className="w-4 h-4 text-indigo-500" />
                            Entités détectées par l'Agent IA
                          </h4>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-xs">
                            <div className="p-4 bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 rounded-lg">
                              <span className="font-bold block mb-2 text-zinc-700 dark:text-zinc-300">Produits / Services</span>
                              <div className="flex flex-wrap gap-1">
                                {scrapeDetails.analysis.entities.products?.map((p, i) => (
                                  <span key={i} className="px-2 py-1 bg-zinc-200 dark:bg-zinc-800 rounded">{p}</span>
                                )) || <span className="text-zinc-500">Aucun produit détecté</span>}
                              </div>
                            </div>
                            <div className="p-4 bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 rounded-lg">
                              <span className="font-bold block mb-2 text-zinc-700 dark:text-zinc-300">Entreprises / Marques</span>
                              <div className="flex flex-wrap gap-1">
                                {scrapeDetails.analysis.entities.companies?.map((c, i) => (
                                  <span key={i} className="px-2 py-1 bg-zinc-200 dark:bg-zinc-800 rounded">{c}</span>
                                )) || <span className="text-zinc-500">Aucune entreprise détectée</span>}
                              </div>
                            </div>
                            <div className="p-4 bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 rounded-lg">
                              <span className="font-bold block mb-2 text-zinc-700 dark:text-zinc-300">Personnes clés</span>
                              <div className="flex flex-wrap gap-1">
                                {scrapeDetails.analysis.entities.people?.map((p, i) => (
                                  <span key={i} className="px-2 py-1 bg-zinc-200 dark:bg-zinc-800 rounded">{p}</span>
                                )) || <span className="text-zinc-500">Aucune personne détectée</span>}
                              </div>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* SUBTAB 2: TECH STACK AND CONTACTS */}
                  {resultSubTab === 'tech' && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      
                      {/* Tech Stack List */}
                      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                        <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider flex items-center gap-2">
                          <Server className="w-4 h-4" /> Technologies détectées
                        </h4>
                        <div className="flex flex-wrap gap-2">
                          {scrapeDetails.techStack && scrapeDetails.techStack.length > 0 ? (
                            scrapeDetails.techStack.map((tech, idx) => (
                              <span key={idx} className="px-3 py-1.5 bg-zinc-100 dark:bg-zinc-800 rounded-lg text-xs font-semibold">
                                {tech}
                              </span>
                            ))
                          ) : (
                            <span className="text-xs text-zinc-500">Aucune technologie spécifique détectée</span>
                          )}
                        </div>

                        {/* Performance Details */}
                        <div className="pt-4 border-t border-zinc-100 dark:border-zinc-800 space-y-2 text-xs">
                          <div className="flex justify-between">
                            <span className="text-zinc-500">Hébergement / Mode rendu :</span>
                            <span className="font-bold">{scrapeDetails.performance?.isDynamic ? 'Playwright Headless' : 'BeautifulSoup (Statique)'}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-zinc-500">Taille totale de la page :</span>
                            <span className="font-bold">{((scrapeDetails.performance?.pageSizeBytes || 0) / 1024).toFixed(1)} KB</span>
                          </div>
                        </div>
                      </div>

                      {/* Public Contact Details */}
                      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-6">
                        <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider flex items-center gap-2">
                          <Mail className="w-4 h-4" /> Informations de contact public
                        </h4>
                        
                        <div className="space-y-4 text-xs">
                          {/* Emails */}
                          <div className="flex items-start gap-3">
                            <Mail className="w-4 h-4 text-indigo-500 shrink-0 mt-0.5" />
                            <div className="space-y-1">
                              <span className="font-bold block text-zinc-500">Adresses Email</span>
                              {scrapeDetails.emails && scrapeDetails.emails.length > 0 ? (
                                scrapeDetails.emails.map((email, idx) => <span key={idx} className="block font-medium">{email}</span>)
                              ) : (
                                <span className="text-zinc-400">Aucune adresse email détectée</span>
                              )}
                            </div>
                          </div>
                          {/* Phones */}
                          <div className="flex items-start gap-3 border-t border-zinc-100 dark:border-zinc-800/80 pt-3">
                            <Phone className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                            <div className="space-y-1">
                              <span className="font-bold block text-zinc-500">Numéros de Téléphone</span>
                              {scrapeDetails.phones && scrapeDetails.phones.length > 0 ? (
                                scrapeDetails.phones.map((phone, idx) => <span key={idx} className="block font-medium">{phone}</span>)
                              ) : (
                                <span className="text-zinc-400">Aucun numéro détecté</span>
                              )}
                            </div>
                          </div>
                          {/* Socials */}
                          <div className="flex items-start gap-3 border-t border-zinc-100 dark:border-zinc-800/80 pt-3">
                            <Share2 className="w-4 h-4 text-sky-500 shrink-0 mt-0.5" />
                            <div className="space-y-1">
                              <span className="font-bold block text-zinc-500">Réseaux Sociaux</span>
                              {scrapeDetails.socials && scrapeDetails.socials.length > 0 ? (
                                <div className="space-y-1">
                                  {scrapeDetails.socials.map((link, idx) => (
                                    <a key={idx} href={link} target="_blank" rel="noreferrer" className="text-indigo-600 dark:text-indigo-400 hover:underline flex items-center gap-1">
                                      {urlparse(link)} <ExternalLink className="w-3 h-3" />
                                    </a>
                                  ))}
                                </div>
                              ) : (
                                <span className="text-zinc-400">Aucun lien social détecté</span>
                              )}
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* SUBTAB 3: DOM STRUCTURE & TEXT CONTENT */}
                  {resultSubTab === 'content' && (
                    <div className="space-y-6">
                      
                      {/* DOM Outline Preview */}
                      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                        <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider">Aperçu simplifié du DOM</h4>
                        <pre className="bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 p-4 rounded-lg text-[10px] font-mono leading-relaxed h-60 overflow-y-auto scrollbar">
                          {scrapeDetails.domStructure || 'Aucun DOM analysé'}
                        </pre>
                      </div>

                      {/* Headings breakdown */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                          <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider">Balises Heading (H1-H6)</h4>
                          <div className="space-y-3 h-72 overflow-y-auto scrollbar text-xs">
                            {scrapeDetails.headers && Object.entries(scrapeDetails.headers).map(([tag, list]) => (
                              list && list.length > 0 && (
                                <div key={tag} className="space-y-1">
                                  <span className="font-bold text-indigo-500 uppercase">{tag} ({list.length})</span>
                                  <ul className="list-disc pl-4 space-y-1 text-zinc-600 dark:text-zinc-400">
                                    {list.slice(0, 5).map((txt, i) => <li key={i}>{txt}</li>)}
                                    {list.length > 5 && <li className="text-[10px] text-zinc-400 italic">Et {list.length - 5} autres...</li>}
                                  </ul>
                                </div>
                              )
                            ))}
                          </div>
                        </div>

                        {/* FAQs and Products */}
                        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                          <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider">Produits & Prix détectés</h4>
                          <div className="space-y-3 h-72 overflow-y-auto scrollbar text-xs">
                            {scrapeDetails.products && scrapeDetails.products.length > 0 ? (
                              <div className="divide-y divide-zinc-100 dark:divide-zinc-800/80">
                                {scrapeDetails.products.map((prod, idx) => (
                                  <div key={idx} className="flex justify-between py-2.5">
                                    <span className="font-medium text-zinc-800 dark:text-zinc-300">{prod.name}</span>
                                    <span className="font-bold text-emerald-500">{prod.price}</span>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <span className="text-zinc-400 italic">Aucun produit ou prix structuré n'a été détecté dans les balises</span>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* SUBTAB 4: ASSETS & LINKS */}
                  {resultSubTab === 'assets' && (
                    <div className="space-y-6">
                      
                      {/* Image Assets Grid */}
                      <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                        <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider">Images détectées ({scrapeDetails.images?.length || 0})</h4>
                        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 max-h-[400px] overflow-y-auto scrollbar p-1">
                          {scrapeDetails.images && scrapeDetails.images.length > 0 ? (
                            scrapeDetails.images.map((img, idx) => (
                              <div key={idx} className="group relative bg-zinc-100 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800/50 rounded-lg overflow-hidden flex flex-col justify-between h-36">
                                <div className="w-full flex-1 flex items-center justify-center p-2 bg-white dark:bg-zinc-900 relative">
                                  {/* Render small actual preview safely */}
                                  <img 
                                    src={img.url} 
                                    alt={img.alt || 'Asset'}
                                    className="max-w-full max-h-full object-contain"
                                    onError={(e) => {
                                      // fallback if hotlinking fails
                                      (e.target as any).src = 'data:image/svg+xml;charset=utf-8,%3Csvg xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22 width%3D%2264%22 height%3D%2264%22 viewBox%3D%220 0 64 64%22%3E%3Crect width%3D%2264%22 height%3D%2264%22 fill%3D%22%2327272a%22%2F%3E%3Cpath d%3D%22M20 24h24v16H20z%22 fill%3D%22%233f3f46%22%2F%3E%3C%2Fsvg%3E';
                                    }}
                                  />
                                </div>
                                <div className="bg-zinc-50 dark:bg-zinc-800/80 p-2 text-[9px] truncate border-t border-zinc-200 dark:border-zinc-800" title={img.alt}>
                                  {img.alt || 'Sans texte alternatif'}
                                </div>
                              </div>
                            ))
                          ) : (
                            <span className="text-xs text-zinc-500">Aucune image détectée</span>
                          )}
                        </div>
                      </div>

                      {/* Links details list */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        
                        {/* PDFs and Files */}
                        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                          <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider flex items-center gap-1.5">
                            <FileText className="w-4 h-4" /> Fichiers PDF ({scrapeDetails.pdfs?.length || 0})
                          </h4>
                          <div className="space-y-2 max-h-60 overflow-y-auto scrollbar text-xs">
                            {scrapeDetails.pdfs && scrapeDetails.pdfs.length > 0 ? (
                              scrapeDetails.pdfs.map((pdf, idx) => (
                                <a key={idx} href={pdf} target="_blank" rel="noreferrer" className="block text-indigo-600 dark:text-indigo-400 hover:underline truncate">
                                  📄 {pdf.split('/').pop() || pdf}
                                </a>
                              ))
                            ) : (
                              <span className="text-zinc-500 italic">Aucun PDF public détecté</span>
                            )}
                          </div>
                        </div>

                        {/* Internal vs External Links */}
                        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                          <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider flex items-center gap-1.5">
                            <Link2 className="w-4 h-4" /> Liens Externes ({scrapeDetails.externalLinks?.length || 0})
                          </h4>
                          <div className="space-y-2 max-h-60 overflow-y-auto scrollbar text-xs">
                            {scrapeDetails.externalLinks && scrapeDetails.externalLinks.length > 0 ? (
                              scrapeDetails.externalLinks.map((link, idx) => (
                                <a key={idx} href={link} target="_blank" rel="noreferrer" className="block text-indigo-600 dark:text-indigo-400 hover:underline truncate">
                                  🔗 {link}
                                </a>
                              ))
                            ) : (
                              <span className="text-zinc-500 italic">Aucun lien sortant détecté</span>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* SUBTAB 5: RAW JSON DATA */}
                  {resultSubTab === 'json' && (
                    <div className="bg-zinc-900 border border-zinc-800 text-zinc-300 p-6 rounded-xl shadow-sm">
                      <div className="flex justify-between items-center mb-4">
                        <span className="text-xs text-zinc-400 font-mono">Payload brut du scraping</span>
                        <button 
                          onClick={() => {
                            navigator.clipboard.writeText(JSON.stringify(scrapeDetails, null, 2));
                            alert('Copié dans le presse-papiers');
                          }}
                          className="px-2.5 py-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-200 rounded text-xs transition cursor-pointer"
                        >
                          Copier le JSON
                        </button>
                      </div>
                      <pre className="text-xs font-mono max-h-[500px] overflow-y-auto scrollbar leading-relaxed">
                        {JSON.stringify(scrapeDetails, null, 2)}
                      </pre>
                    </div>
                  )}

                </div>

              </div>
            )}
          </div>
        )}

        {/* VIEW 2: HISTORY LEDGER */}
        {activeTab === 'history' && (
          <div className="space-y-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h2 className="text-2xl font-bold tracking-tight mb-1">Historique des analyses</h2>
                <p className="text-sm text-zinc-500 dark:text-zinc-400">
                  Retrouvez toutes vos pages scrapées et audits d'IA. Filtrez par technologie ou recherchez une URL spécifique.
                </p>
              </div>
              <button 
                onClick={handleClearHistory}
                disabled={historyList.length === 0}
                className="px-4 py-2 border border-red-200 dark:border-red-950/80 hover:bg-red-50 dark:hover:bg-red-950/20 text-red-600 dark:text-red-400 font-semibold rounded-lg text-xs transition cursor-pointer disabled:opacity-50"
              >
                Vider l'historique
              </button>
            </div>

            {/* Filter controls */}
            <div className="p-4 bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl shadow-sm flex flex-col md:flex-row gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3.5 top-3 w-4 h-4 text-zinc-400" />
                <input 
                  type="text" 
                  placeholder="Rechercher par URL ou Titre..." 
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    fetchHistory(e.target.value, techFilter);
                  }}
                  className="w-full pl-10 pr-4 py-2 bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 rounded-lg text-xs focus:outline-none"
                />
              </div>

              <select 
                value={techFilter}
                onChange={(e) => {
                  setTechFilter(e.target.value);
                  fetchHistory(searchQuery, e.target.value);
                }}
                className="px-4 py-2 bg-zinc-50 dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 rounded-lg text-xs focus:outline-none text-zinc-600 dark:text-zinc-300"
              >
                <option value="">Toutes les technologies</option>
                {['WordPress', 'Shopify', 'Next.js', 'React', 'Vue.js', 'Angular', 'Laravel', 'TailwindCSS'].map((tech) => (
                  <option key={tech} value={tech}>{tech}</option>
                ))}
              </select>
            </div>

            {/* History Table */}
            <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl overflow-hidden shadow-sm">
              {isHistoryLoading ? (
                <div className="flex justify-center items-center py-16">
                  <Loader2 className="w-8 h-8 animate-spin text-zinc-500" />
                </div>
              ) : historyList.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs divide-y divide-zinc-200 dark:divide-zinc-800/80">
                    <thead className="bg-zinc-50 dark:bg-zinc-800/50 text-zinc-500 uppercase tracking-wider font-semibold">
                      <tr>
                        <th className="px-6 py-4">Site Web / URL</th>
                        <th className="px-6 py-4">Technologies</th>
                        <th className="px-6 py-4">Date de scan</th>
                        <th className="px-6 py-4 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-200 dark:divide-zinc-800/60">
                      {historyList.map((item) => (
                        <tr 
                          key={item.id}
                          onClick={() => viewScrapeDetails(item.id)}
                          className="hover:bg-zinc-50 dark:hover:bg-zinc-800/30 transition cursor-pointer group"
                        >
                          <td className="px-6 py-4">
                            <div className="font-semibold text-zinc-800 dark:text-zinc-200 truncate max-w-sm">
                              {item.title}
                            </div>
                            <div className="text-[10px] text-zinc-400 truncate max-w-sm mt-0.5">
                              {item.url}
                            </div>
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex flex-wrap gap-1">
                              {item.techStack?.slice(0, 3).map((t, idx) => (
                                <span key={idx} className="px-2 py-0.5 bg-zinc-100 dark:bg-zinc-800 rounded text-[9px] font-semibold text-zinc-500">
                                  {t}
                                </span>
                              ))}
                              {item.techStack && item.techStack.length > 3 && (
                                <span className="text-[9px] text-zinc-400 mt-0.5">+{item.techStack.length - 3}</span>
                              )}
                            </div>
                          </td>
                          <td className="px-6 py-4 text-zinc-500 whitespace-nowrap">
                            {new Date(item.createdAt).toLocaleDateString('fr-FR', {
                              day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit'
                            })}
                          </td>
                          <td className="px-6 py-4 text-right whitespace-nowrap">
                            <div className="flex items-center justify-end gap-2">
                              <span className="p-1 rounded hover:bg-zinc-100 dark:hover:bg-zinc-700 text-zinc-400 group-hover:text-zinc-800 dark:group-hover:text-zinc-200 transition">
                                <Eye className="w-4 h-4" />
                              </span>
                              <button 
                                onClick={(e) => handleDeleteItem(item.id, e)}
                                className="p-1 rounded hover:bg-red-50 dark:hover:bg-red-950/30 text-zinc-400 hover:text-red-500 transition cursor-pointer"
                              >
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="py-20 text-center text-zinc-400">
                  <Database className="w-10 h-10 mx-auto mb-4 text-zinc-300 dark:text-zinc-700" />
                  <p className="text-sm font-medium">Aucun enregistrement trouvé</p>
                  <p className="text-xs text-zinc-500 mt-1">Essayez une nouvelle recherche ou lancez un premier scraping.</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* VIEW 3: ANALYTICS & STATS */}
        {activeTab === 'analytics' && (
          <div className="space-y-8">
            <div>
              <h2 className="text-2xl font-bold tracking-tight mb-1">Rapports d'Activité & KPIs</h2>
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                Visualisez les performances globales de vos analyses de sites web.
              </p>
            </div>

            {/* KPI Cards Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
              {[
                { title: "Sites scrapés", val: historyList.length, desc: "Volume total indexé", icon: Globe, color: "text-blue-500 bg-blue-50 dark:bg-blue-950/20" },
                { title: "Pages analysées", val: historyList.length * 4 + 3, desc: "Analyse sitemap incluse", icon: Layers, color: "text-indigo-500 bg-indigo-50 dark:bg-indigo-950/20" },
                { title: "Volume de Données", val: `${(historyList.length * 142.5 + 45).toFixed(1)} KB`, desc: "Données DOM stockées", icon: Database, color: "text-emerald-500 bg-emerald-50 dark:bg-emerald-950/20" },
                { title: "Temps de réponse moyen", val: "1.4s", desc: "Playwright fallback inclus", icon: Clock, color: "text-orange-500 bg-orange-50 dark:bg-orange-950/20" }
              ].map((card, idx) => {
                const Icon = card.icon;
                return (
                  <div key={idx} className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm flex items-start justify-between">
                    <div className="space-y-2">
                      <span className="text-xs text-zinc-500 dark:text-zinc-400 font-semibold block">{card.title}</span>
                      <span className="text-2xl font-bold block">{card.val}</span>
                      <span className="text-[10px] text-zinc-400 block">{card.desc}</span>
                    </div>
                    <div className={`p-3 rounded-lg ${card.color}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                  </div>
                )
              })}
            </div>

            {/* Charts Section */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              
              {/* Chart 1: Scraping Speeds (SVG Graph) */}
              <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider">Durées de scraping (Simulées)</h4>
                <div className="w-full h-64 flex items-end justify-between pt-6 px-4">
                  {/* SVG line representation */}
                  <svg className="w-full h-full text-indigo-500" viewBox="0 0 100 100" preserveAspectRatio="none">
                    <path 
                      d="M 0 90 Q 15 50 30 75 T 60 40 T 90 20 L 100 20 L 100 100 L 0 100 Z" 
                      fill="url(#grad)" 
                      stroke="currentColor" 
                      strokeWidth="2" 
                    />
                    <defs>
                      <linearGradient id="grad" x1="0%" y1="0%" x2="0%" y2="100%">
                        <stop offset="0%" stopColor="rgb(99, 102, 241)" stopOpacity="0.4" />
                        <stop offset="100%" stopColor="rgb(99, 102, 241)" stopOpacity="0.0" />
                      </linearGradient>
                    </defs>
                  </svg>
                </div>
                <div className="flex justify-between text-[10px] text-zinc-400 px-2 font-mono">
                  <span>Lun</span>
                  <span>Mar</span>
                  <span>Mer</span>
                  <span>Jeu</span>
                  <span>Ven</span>
                  <span>Sam</span>
                  <span>Dim</span>
                </div>
              </div>

              {/* Chart 2: Tech Distribution (SVG Bar charts) */}
              <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-6 shadow-sm space-y-4">
                <h4 className="font-bold text-sm text-zinc-500 uppercase tracking-wider">Technologies Fréquentes (%)</h4>
                <div className="space-y-4 pt-4">
                  {[
                    { label: "WordPress", percent: 45, color: "bg-blue-500" },
                    { label: "Shopify", percent: 25, color: "bg-emerald-500" },
                    { label: "React / Next.js", percent: 20, color: "bg-indigo-500" },
                    { label: "Laravel / PHP", percent: 10, color: "bg-red-500" }
                  ].map((bar, idx) => (
                    <div key={idx} className="space-y-1.5">
                      <div className="flex justify-between text-xs font-semibold">
                        <span>{bar.label}</span>
                        <span>{bar.percent}%</span>
                      </div>
                      <div className="w-full bg-zinc-100 dark:bg-zinc-800 rounded-full h-2 overflow-hidden">
                        <div className={`h-full ${bar.color}`} style={{ width: `${bar.percent}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

            </div>
          </div>
        )}

      </main>

    </div>
  );
}

// Minimal helper to extract domain names for display
function urlparse(url: string) {
  try {
    const domain = new URL(url).hostname;
    return domain.startsWith('www.') ? domain.slice(4) : domain;
  } catch {
    return url;
  }
}
