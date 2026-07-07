import asyncio
import logging
from urllib.parse import urlparse, urljoin
import httpx
from bs4 import BeautifulSoup
import json
from typing import List, Dict, Any, Optional
from app.services.db import db
from app.services.scraper import scrape_url, can_fetch_robots

logger = logging.getLogger("scraper_ai")

# Global dict to hold active background crawl tasks so we can check their status
active_crawls = {}

async def discover_sitemap_urls(base_url: str) -> List[str]:
    """Try to discover page URLs from sitemap.xml."""
    parsed = urlparse(base_url)
    domain_url = f"{parsed.scheme}://{parsed.netloc}"
    
    # Common sitemap locations
    sitemap_candidates = [
        f"{domain_url}/sitemap.xml",
        f"{domain_url}/sitemap_index.xml",
        f"{base_url.rstrip('/')}/sitemap.xml"
    ]
    
    # Try parsing robots.txt for Sitemap declaration first
    try:
        robots_url = f"{domain_url}/robots.txt"
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(robots_url)
            if resp.status_code == 200:
                for line in resp.text.splitlines():
                    if line.lower().startswith("sitemap:"):
                        sitemap_url = line.split(":", 1)[1].strip()
                        if sitemap_url not in sitemap_candidates:
                            sitemap_candidates.insert(0, sitemap_url)
    except Exception:
        pass

    for sitemap_url in sitemap_candidates:
        try:
            logger.info(f"Checking sitemap at: {sitemap_url}")
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                resp = await client.get(sitemap_url)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, "xml")
                    urls = [loc.text.strip() for loc in soup.find_all("loc") if loc.text]
                    if urls:
                        logger.info(f"Discovered {len(urls)} URLs in sitemap {sitemap_url}")
                        return list(set(urls))
        except Exception as e:
            logger.warning(f"Failed parsing sitemap {sitemap_url}: {str(e)}")
            
    return []

async def crawl_task(crawl_id: str, user_id: str):
    """Background loop that processes the crawl queue."""
    logger.info(f"Starting background crawl loop for job: {crawl_id}")
    
    while True:
        # Fetch latest job status from database
        try:
            job = await db.sitemapcrawl.find_unique(where={"id": crawl_id})
            if not job:
                logger.error(f"Crawl job {crawl_id} not found in database.")
                break
                
            if job.status != "RUNNING":
                logger.info(f"Crawl job {crawl_id} is in status: {job.status}. Suspending loop.")
                break
                
            # Parse queue and history from json
            queue = json.loads(job.urlsQueue) if job.urlsQueue else []
            scraped = json.loads(job.urlsScraped) if job.urlsScraped else []
            
            if not queue or job.pagesScrapedCount >= job.maxPages:
                # Crawl finished
                await db.sitemapcrawl.update(
                    where={"id": crawl_id},
                    data={"status": "COMPLETED"}
                )
                logger.info(f"Crawl job {crawl_id} completed successfully.")
                break
                
            # Get next URL
            current_url = queue.pop(0)
            scraped.append(current_url)
            
            # Update database status before network call to prevent duplicate processing
            await db.sitemapcrawl.update(
                where={"id": crawl_id},
                data={
                    "urlsQueue": json.dumps(queue),
                    "urlsScraped": json.dumps(scraped)
                }
            )
            
            # Scrape the page
            try:
                # Rate limit spacing (1 second delay)
                await asyncio.sleep(1.0)
                
                logger.info(f"Crawling URL: {current_url} (Crawl ID: {crawl_id})")
                data = await scrape_url(current_url, respect_robots=True)
                
                # Check links for recursive discovery (if no sitemap was found initially)
                parsed_root = urlparse(job.sitemapUrl)
                root_netloc = parsed_root.netloc
                
                # If we are crawling recursively and need to discover new URLs
                # and sitemap was empty, we add new links found on the page
                new_links_count = 0
                if "techStack" in data: # verify successful scrape
                    # Save scraped page and link it to sitemap crawl
                    await db.scrapedpage.create(
                        data={
                            "url": current_url,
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
                            "userId": user_id,
                            "crawlId": crawl_id
                        }
                    )
                    
                    # Discover new URLs dynamically if we have space in the queue
                    # (only for page discovery crawling when we don't have massive sitemaps)
                    # We only parse internal links
                    for link in data.get("internalLinks", []):
                        # Filter query string / fragment
                        cleaned_link = link.split("#")[0].split("?")[0].rstrip("/")
                        if (
                            cleaned_link not in scraped 
                            and cleaned_link not in queue 
                            and len(queue) + len(scraped) < job.maxPages
                        ):
                            # Ensure link netloc matches base site netloc
                            if urlparse(cleaned_link).netloc == root_netloc:
                                # Double check robots.txt
                                if can_fetch_robots(cleaned_link, respect_robots=True):
                                    queue.append(cleaned_link)
                                    new_links_count += 1
                                    
                # Increment scrape count
                await db.sitemapcrawl.update(
                    where={"id": crawl_id},
                    data={
                        "pagesScrapedCount": {"increment": 1},
                        "urlsQueue": json.dumps(queue)
                    }
                )
                logger.info(f"Successfully scraped page {current_url}. Discovered {new_links_count} new links.")
                
            except Exception as page_err:
                logger.error(f"Error scraping crawled page {current_url}: {str(page_err)}")
                # We still continue with the other URLs in the queue
                continue
                
        except Exception as db_err:
            logger.error(f"Database error during crawl loop: {str(db_err)}")
            # Fail gracefully
            await db.sitemapcrawl.update(
                where={"id": crawl_id},
                data={"status": "FAILED"}
            )
            break
            
    # Cleanup task mapping
    active_crawls.pop(crawl_id, None)

def start_crawl(crawl_id: str, user_id: str):
    """Launch the crawl task in the background async loop."""
    task = asyncio.create_task(crawl_task(crawl_id, user_id))
    active_crawls[crawl_id] = task
