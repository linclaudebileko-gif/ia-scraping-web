from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from fastapi.responses import StreamingResponse, Response
from typing import Dict, Any, List, Optional
import json
import logging
from app.routes.auth import get_current_user
from app.models.schemas import (
    ScrapeRequest, AnalyzeRequest, ScrapedPageResponse, 
    AIAnalysisResponse, ScrapedPageDetailResponse, CrawlProgressResponse
)
from app.services.db import db
from app.services.scraper import scrape_url
from app.services.ai_agent import analyze_scraped_data
from app.services.crawler import discover_sitemap_urls, start_crawl, active_crawls
from app.services.exporter import (
    export_to_json, export_to_csv, export_to_excel, 
    export_to_markdown, export_to_docx, export_to_pdf
)

router = APIRouter(prefix="/scrape", tags=["Scraping"])
logger = logging.getLogger("scraper_ai")

@router.post("/start", response_model=ScrapedPageResponse)
async def start_single_scrape(
    request: ScrapeRequest,
    current_user: dict = Depends(get_current_user)
):
    """Effectue un scraping synchrone d'une URL simple et enregistre le résultat."""
    try:
        data = await scrape_url(request.url, respect_robots=request.respect_robots)
        
        # Save scraped page to database linked to the user
        page = await db.scrapedpage.create(
            data={
                "url": request.url,
                "title": data.get("title"),
                "description": data.get("description"),
                "keywords": data.get("keywords"),
                "headers": json.dumps(data.get("headers", {})),
                "paragraphs": data.get("paragraphs"),
                "images": json.dumps(data.get("images", [])),
                "videos": json.dumps(data.get("videos", [])),
                "internalLinks": json.dumps(data.get("internalLinks", [])),
                "externalLinks": json.dumps(data.get("externalLinks", [])),
                "pdfs": json.dumps(data.get("pdfs", [])),
                "emails": json.dumps(data.get("emails", [])),
                "phones": json.dumps(data.get("phones", [])),
                "socials": json.dumps(data.get("socials", [])),
                "tables": json.dumps(data.get("tables", [])),
                "lists": json.dumps(data.get("lists", [])),
                "products": json.dumps(data.get("products", [])),
                "faqs": json.dumps(data.get("faqs", [])),
                "seoMetadata": json.dumps(data.get("seoMetadata", {})),
                "openGraph": json.dumps(data.get("openGraph", {})),
                "jsonLd": json.dumps(data.get("jsonLd", [])),
                "analytics": json.dumps(data.get("analytics", [])),
                "techStack": json.dumps(data.get("techStack", [])),
                "performance": json.dumps(data.get("performance", {})),
                "domStructure": data.get("domStructure"),
                "userId": current_user["id"]
            }
        )
        
        # Load fields from db response to fit Pydantic schemas (converting Json back to Python structures)
        return ScrapedPageResponse(
            id=page.id,
            url=page.url,
            title=page.title,
            description=page.description,
            keywords=page.keywords,
            headers=json.loads(page.headers) if page.headers else None,
            paragraphs=page.paragraphs,
            images=json.loads(page.images) if page.images else None,
            videos=json.loads(page.videos) if page.videos else None,
            internalLinks=json.loads(page.internalLinks) if page.internalLinks else None,
            externalLinks=json.loads(page.externalLinks) if page.externalLinks else None,
            pdfs=json.loads(page.pdfs) if page.pdfs else None,
            emails=json.loads(page.emails) if page.emails else None,
            phones=json.loads(page.phones) if page.phones else None,
            socials=json.loads(page.socials) if page.socials else None,
            tables=json.loads(page.tables) if page.tables else None,
            lists=json.loads(page.lists) if page.lists else None,
            products=json.loads(page.products) if page.products else None,
            faqs=json.loads(page.faqs) if page.faqs else None,
            seoMetadata=json.loads(page.seoMetadata) if page.seoMetadata else None,
            openGraph=json.loads(page.openGraph) if page.openGraph else None,
            jsonLd=json.loads(page.jsonLd) if page.jsonLd else None,
            analytics=json.loads(page.analytics) if page.analytics else None,
            techStack=json.loads(page.techStack) if page.techStack else None,
            performance=json.loads(page.performance) if page.performance else None,
            domStructure=page.domStructure,
            createdAt=page.createdAt
        )
    except Exception as e:
        logger.error(f"Error in start_single_scrape: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors du scraping de la page: {str(e)}"
        )

@router.post("/analyze", response_model=AIAnalysisResponse)
async def analyze_page(
    request: AnalyzeRequest,
    current_user: dict = Depends(get_current_user)
):
    """Déclenche l'audit d'intelligence artificielle Gemini sur une page déjà scrapée."""
    # Find page
    page = await db.scrapedpage.find_first(
        where={
            "id": request.scraped_page_id,
            "userId": current_user["id"]
        }
    )
    if not page:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Page scrapée introuvable ou non autorisée."
        )
        
    # Check if analysis already exists
    existing = await db.aianalysis.find_unique(where={"scrapedPageId": page.id})
    if existing:
        return AIAnalysisResponse(
            id=existing.id,
            scrapedPageId=existing.scrapedPageId,
            summary=existing.summary,
            seoScore=existing.seoScore,
            seoAnalysis=json.loads(existing.seoAnalysis),
            uxScore=existing.uxScore,
            uxAnalysis=json.loads(existing.uxAnalysis),
            marketingScore=existing.marketingScore,
            marketingAnalysis=json.loads(existing.marketingAnalysis),
            conversionScore=existing.conversionScore,
            performanceScore=existing.performanceScore,
            accessibilityScore=existing.accessibilityScore,
            entities=json.loads(existing.entities) if existing.entities else None,
            cleanedData=json.loads(existing.cleanedData) if existing.cleanedData else None,
            createdAt=existing.createdAt
        )
        
    # Build scraped data payload for prompt
    data_payload = {
        "url": page.url,
        "title": page.title,
        "description": page.description,
        "keywords": page.keywords,
        "headers": json.loads(page.headers) if page.headers else {},
        "paragraphs": page.paragraphs,
        "techStack": json.loads(page.techStack) if page.techStack else [],
        "performance": json.loads(page.performance) if page.performance else {},
        "emails": json.loads(page.emails) if page.emails else [],
        "phones": json.loads(page.phones) if page.phones else [],
        "socials": json.loads(page.socials) if page.socials else [],
        "products": json.loads(page.products) if page.products else [],
        "faqs": json.loads(page.faqs) if page.faqs else [],
        "lists": json.loads(page.lists) if page.lists else [],
        "tables": json.loads(page.tables) if page.tables else []
    }
    
    try:
        # Run AI audit
        ai_data = await analyze_scraped_data(data_payload)
        
        # Save to database
        analysis = await db.aianalysis.create(
            data={
                "scrapedPageId": page.id,
                "summary": ai_data.get("summary", ""),
                "seoScore": ai_data.get("seoScore", 0),
                "seoAnalysis": json.dumps(ai_data.get("seoAnalysis", {})),
                "uxScore": ai_data.get("uxScore", 0),
                "uxAnalysis": json.dumps(ai_data.get("uxAnalysis", {})),
                "marketingScore": ai_data.get("marketingScore", 0),
                "marketingAnalysis": json.dumps(ai_data.get("marketingAnalysis", {})),
                "conversionScore": ai_data.get("conversionScore", 0),
                "performanceScore": ai_data.get("performanceScore", 0),
                "accessibilityScore": ai_data.get("accessibilityScore", 0),
                "entities": json.dumps(ai_data.get("entities", {})),
                "cleanedData": json.dumps({"cleanedSummary": ai_data.get("cleanedDataSummary", "")})
            }
        )
        
        return AIAnalysisResponse(
            id=analysis.id,
            scrapedPageId=analysis.scrapedPageId,
            summary=analysis.summary,
            seoScore=analysis.seoScore,
            seoAnalysis=ai_data.get("seoAnalysis", {}),
            uxScore=analysis.uxScore,
            uxAnalysis=ai_data.get("uxAnalysis", {}),
            marketingScore=analysis.marketingScore,
            marketingAnalysis=ai_data.get("marketingAnalysis", {}),
            conversionScore=analysis.conversionScore,
            performanceScore=analysis.performanceScore,
            accessibilityScore=analysis.accessibilityScore,
            entities=ai_data.get("entities", {}),
            cleanedData={"cleanedSummary": ai_data.get("cleanedDataSummary", "")},
            createdAt=analysis.createdAt
        )
    except Exception as e:
        logger.error(f"Error executing AI Analysis: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur d'analyse IA: {str(e)}"
        )

@router.get("/details/{scrape_id}", response_model=ScrapedPageDetailResponse)
async def get_scrape_details(
    scrape_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Récupère les détails complets d'une page scrapée incluant son rapport IA s'il existe."""
    page = await db.scrapedpage.find_first(
        where={
            "id": scrape_id,
            "userId": current_user["id"]
        },
        include={"analysis": True}
    )
    if not page:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scraping introuvable."
        )
        
    analysis_res = None
    if page.analysis:
        analysis_res = AIAnalysisResponse(
            id=page.analysis.id,
            scrapedPageId=page.analysis.scrapedPageId,
            summary=page.analysis.summary,
            seoScore=page.analysis.seoScore,
            seoAnalysis=json.loads(page.analysis.seoAnalysis),
            uxScore=page.analysis.uxScore,
            uxAnalysis=json.loads(page.analysis.uxAnalysis),
            marketingScore=page.analysis.marketingScore,
            marketingAnalysis=json.loads(page.analysis.marketingAnalysis),
            conversionScore=page.analysis.conversionScore,
            performanceScore=page.analysis.performanceScore,
            accessibilityScore=page.analysis.accessibilityScore,
            entities=json.loads(page.analysis.entities) if page.analysis.entities else None,
            cleanedData=json.loads(page.analysis.cleanedData) if page.analysis.cleanedData else None,
            createdAt=page.analysis.createdAt
        )
        
    return ScrapedPageDetailResponse(
        id=page.id,
        url=page.url,
        title=page.title,
        description=page.description,
        keywords=page.keywords,
        headers=json.loads(page.headers) if page.headers else None,
        paragraphs=page.paragraphs,
        images=json.loads(page.images) if page.images else None,
        videos=json.loads(page.videos) if page.videos else None,
        internalLinks=json.loads(page.internalLinks) if page.internalLinks else None,
        externalLinks=json.loads(page.externalLinks) if page.externalLinks else None,
        pdfs=json.loads(page.pdfs) if page.pdfs else None,
        emails=json.loads(page.emails) if page.emails else None,
        phones=json.loads(page.phones) if page.phones else None,
        socials=json.loads(page.socials) if page.socials else None,
        tables=json.loads(page.tables) if page.tables else None,
        lists=json.loads(page.lists) if page.lists else None,
        products=json.loads(page.products) if page.products else None,
        faqs=json.loads(page.faqs) if page.faqs else None,
        seoMetadata=json.loads(page.seoMetadata) if page.seoMetadata else None,
        openGraph=json.loads(page.openGraph) if page.openGraph else None,
        jsonLd=json.loads(page.jsonLd) if page.jsonLd else None,
        analytics=json.loads(page.analytics) if page.analytics else None,
        techStack=json.loads(page.techStack) if page.techStack else None,
        performance=json.loads(page.performance) if page.performance else None,
        domStructure=page.domStructure,
        createdAt=page.createdAt,
        analysis=analysis_res
    )

# Sitemap and Bulk Crawling Operations
@router.post("/crawl/start", response_model=CrawlProgressResponse)
async def start_sitemap_crawling(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Initie une exploration récursive sitemap/liens en tâche d'arrière-plan."""
    url = request.url
    max_pages = request.max_pages
    
    # 1. Discover Sitemap URLs
    sitemap_urls = await discover_sitemap_urls(url)
    
    queue = []
    if sitemap_urls:
        queue = sitemap_urls[:max_pages]
    else:
        # Fallback to base page URL to kickstart recursive crawling
        queue = [url]
        
    # 2. Create SitemapCrawl entry
    crawl_job = await db.sitemapcrawl.create(
        data={
            "sitemapUrl": url,
            "status": "RUNNING",
            "maxPages": max_pages,
            "urlsQueue": json.dumps(queue),
            "urlsScraped": json.dumps([]),
            "userId": current_user["id"]
        }
    )
    
    # 3. Start Background task
    background_tasks.add_task(start_crawl, crawl_job.id, current_user["id"])
    
    return CrawlProgressResponse(
        id=crawl_job.id,
        sitemapUrl=crawl_job.sitemapUrl,
        status="RUNNING",
        maxPages=crawl_job.maxPages,
        pagesScrapedCount=0,
        createdAt=crawl_job.createdAt,
        updatedAt=crawl_job.updatedAt,
        urlsQueue=queue,
        urlsScraped=[]
    )

@router.post("/crawl/{crawl_id}/pause")
async def pause_sitemap_crawling(
    crawl_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Met en pause l'exploration en cours."""
    job = await db.sitemapcrawl.find_first(
        where={
            "id": crawl_id,
            "userId": current_user["id"]
        }
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job de crawling introuvable.")
        
    await db.sitemapcrawl.update(
        where={"id": crawl_id},
        data={"status": "PAUSED"}
    )
    
    # Cancel the active task in memory if exists
    task = active_crawls.pop(crawl_id, None)
    if task:
        task.cancel()
        
    return {"message": "Exploration mise en pause."}

@router.post("/crawl/{crawl_id}/resume")
async def resume_sitemap_crawling(
    crawl_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Reprend l'exploration en pause."""
    job = await db.sitemapcrawl.find_first(
        where={
            "id": crawl_id,
            "userId": current_user["id"]
        }
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job de crawling introuvable.")
        
    if job.status != "PAUSED":
        raise HTTPException(status_code=400, detail=f"Impossible de reprendre un job en statut: {job.status}")
        
    # Update status to RUNNING
    await db.sitemapcrawl.update(
        where={"id": crawl_id},
        data={"status": "RUNNING"}
    )
    
    # Launch back
    background_tasks.add_task(start_crawl, job.id, current_user["id"])
    
    return {"message": "Exploration reprise."}

@router.get("/crawl/{crawl_id}/progress", response_model=CrawlProgressResponse)
async def get_crawling_progress(
    crawl_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Renvoie la progression en temps réel d'un job de crawling sitemap."""
    job = await db.sitemapcrawl.find_first(
        where={
            "id": crawl_id,
            "userId": current_user["id"]
        }
    )
    if not job:
        raise HTTPException(status_code=404, detail="Job introuvable.")
        
    return CrawlProgressResponse(
        id=job.id,
        sitemapUrl=job.sitemapUrl,
        status=job.status,
        maxPages=job.maxPages,
        pagesScrapedCount=job.pagesScrapedCount,
        createdAt=job.createdAt,
        updatedAt=job.updatedAt,
        urlsQueue=json.loads(job.urlsQueue) if job.urlsQueue else [],
        urlsScraped=json.loads(job.urlsScraped) if job.urlsScraped else []
    )

# File Exporters
@router.get("/details/{scrape_id}/export")
async def export_scrape(
    scrape_id: str,
    format: str = Query("json", description="Format: json, csv, excel, pdf, markdown, docx"),
    current_user: dict = Depends(get_current_user)
):
    """Exporte les données et l'analyse sous le format demandé."""
    page = await db.scrapedpage.find_first(
        where={
            "id": scrape_id,
            "userId": current_user["id"]
        },
        include={"analysis": True}
    )
    if not page:
        raise HTTPException(status_code=404, detail="Scraping introuvable.")
        
    # Unpack DB fields
    page_data = {
        "url": page.url,
        "title": page.title,
        "description": page.description,
        "keywords": page.keywords,
        "headers": json.loads(page.headers) if page.headers else {},
        "paragraphs": page.paragraphs,
        "images": json.loads(page.images) if page.images else [],
        "videos": json.loads(page.videos) if page.videos else [],
        "internalLinks": json.loads(page.internalLinks) if page.internalLinks else [],
        "externalLinks": json.loads(page.externalLinks) if page.externalLinks else [],
        "pdfs": json.loads(page.pdfs) if page.pdfs else [],
        "emails": json.loads(page.emails) if page.emails else [],
        "phones": json.loads(page.phones) if page.phones else [],
        "socials": json.loads(page.socials) if page.socials else [],
        "tables": json.loads(page.tables) if page.tables else [],
        "lists": json.loads(page.lists) if page.lists else [],
        "products": json.loads(page.products) if page.products else [],
        "faqs": json.loads(page.faqs) if page.faqs else [],
        "seoMetadata": json.loads(page.seoMetadata) if page.seoMetadata else {},
        "openGraph": json.loads(page.openGraph) if page.openGraph else {},
        "jsonLd": json.loads(page.jsonLd) if page.jsonLd else [],
        "analytics": json.loads(page.analytics) if page.analytics else [],
        "techStack": json.loads(page.techStack) if page.techStack else [],
        "performance": json.loads(page.performance) if page.performance else {},
        "domStructure": page.domStructure
    }
    
    analysis_data = None
    if page.analysis:
        analysis_data = {
            "summary": page.analysis.summary,
            "seoScore": page.analysis.seoScore,
            "seoAnalysis": json.loads(page.analysis.seoAnalysis),
            "uxScore": page.analysis.uxScore,
            "uxAnalysis": json.loads(page.analysis.uxAnalysis),
            "marketingScore": page.analysis.marketingScore,
            "marketingAnalysis": json.loads(page.analysis.marketingAnalysis),
            "conversionScore": page.analysis.conversionScore,
            "performanceScore": page.analysis.performanceScore,
            "accessibilityScore": page.analysis.accessibilityScore,
            "entities": json.loads(page.analysis.entities) if page.analysis.entities else {},
            "cleanedData": json.loads(page.analysis.cleanedData) if page.analysis.cleanedData else {}
        }
        
    filename_base = f"audit_{urlparse(page.url).netloc}"
    
    # Switch format
    format_lower = format.lower()
    if format_lower == "json":
        file_bytes = export_to_json(page_data, analysis_data)
        return Response(
            content=file_bytes,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.json"}
        )
    elif format_lower == "csv":
        file_bytes = export_to_csv(page_data, analysis_data)
        return Response(
            content=file_bytes,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.csv"}
        )
    elif format_lower == "excel":
        file_bytes = export_to_excel(page_data, analysis_data)
        return Response(
            content=file_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.xlsx"}
        )
    elif format_lower == "markdown":
        file_bytes = export_to_markdown(page_data, analysis_data)
        return Response(
            content=file_bytes,
            media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.md"}
        )
    elif format_lower == "docx":
        file_bytes = export_to_docx(page_data, analysis_data)
        return Response(
            content=file_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.docx"}
        )
    elif format_lower == "pdf":
        file_bytes = export_to_pdf(page_data, analysis_data)
        return Response(
            content=file_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename_base}.pdf"}
        )
    else:
        raise HTTPException(status_code=400, detail=f"Format d'export non supporté: {format}")
