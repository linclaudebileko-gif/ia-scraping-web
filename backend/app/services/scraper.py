import re
import time
import urllib.robotparser
from urllib.parse import urlparse, urljoin
import httpx
from bs4 import BeautifulSoup
from typing import Dict, Any, List, Tuple, Optional
import json
import logging
from playwright.async_api import async_playwright

logger = logging.getLogger("scraper_ai")

# Regular expressions
EMAIL_REGEX = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
PHONE_REGEX = re.compile(r'\+?[0-9]{1,4}[-.\s]?\(?[0-9]{1,3}\)?[-.\s]?[0-9]{1,4}[-.\s]?[0-9]{1,4}[-.\s]?[0-9]{1,9}')

SOCIAL_DOMAINS = [
    "facebook.com", "twitter.com", "x.com", "linkedin.com", 
    "instagram.com", "youtube.com", "pinterest.com", "github.com"
]

ANALYTICS_PATTERNS = {
    "Google Tag Manager": r"googletagmanager\.com/gtm\.js",
    "Google Analytics (gtag)": r"googletagmanager\.com/gtag/js",
    "Google Analytics (Legacy)": r"google-analytics\.com/analytics\.js",
    "Facebook Pixel": r"connect\.facebook\.net/[a-zA-Z_]+/fbevents\.js",
    "Hotjar": r"static\.hotjar\.com",
    "Plausible": r"plausible\.io/js",
    "Mixpanel": r"cdn\.mxpnl\.com"
}

def can_fetch_robots(url: str, respect_robots: bool = True) -> bool:
    """Check robots.txt if respect_robots is enabled."""
    if not respect_robots:
        return True
    
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = urllib.robotparser.RobotFileParser()
        # Fetch robots.txt with a timeout using httpx
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(robots_url)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            else:
                return True # If no robots.txt, assume allowed
        return rp.can_fetch("*", url)
    except Exception as e:
        logger.warning(f"Error checking robots.txt for {url}: {str(e)}")
        return True # Default to allowed on error

def detect_technologies(html: str, headers: Dict[str, str]) -> List[str]:
    """Detect technologies used by the site based on response headers and HTML markers."""
    tech = []
    html_lower = html.lower()
    
    # 1. Server headers
    server = headers.get("server", "").lower()
    powered_by = headers.get("x-powered-by", "").lower()
    
    if "wordpress" in powered_by or "wp-content" in html_lower or "wp-includes" in html_lower:
        tech.append("WordPress")
    if "shopify" in html_lower or "cdn.shopify.com" in html_lower:
        tech.append("Shopify")
    if "__next_data__" in html_lower or "_next/static" in html_lower:
        tech.append("Next.js")
    if "laravel" in powered_by or "xsrf-token" in html_lower:
        tech.append("Laravel")
    
    # Generic frontend frameworks
    if "react-dom" in html_lower or "data-reactroot" in html_lower or "react" in html_lower:
        if "Next.js" not in tech:
            tech.append("React")
    if "vue.js" in html_lower or "data-v-" in html_lower or "vue" in html_lower:
        tech.append("Vue.js")
    if "ng-version" in html_lower or "ng-app" in html_lower:
        tech.append("Angular")
    
    # Styles
    if "bootstrap" in html_lower:
        tech.append("Bootstrap")
    if "tailwind" in html_lower or "tailwindcss" in html_lower:
        tech.append("TailwindCSS")
        
    # Backend frameworks
    if "django" in html_lower or "csrftoken" in html_lower:
        tech.append("Django")
    if "express" in powered_by:
        tech.append("Express.js")
    if "php" in powered_by or ".php" in html_lower:
        if "WordPress" not in tech:
            tech.append("PHP")
            
    # Default fallback
    if not tech:
        tech.append("HTML5 / Static")
        
    return tech

def is_dynamic_site(html: str, tech_stack: List[str]) -> bool:
    """Determine if a website is a heavy Single Page Application (SPA) requiring JS rendering."""
    # If the tech stack is React, Vue, Next.js, or Angular, it's likely dynamic
    spa_frameworks = {"React", "Vue.js", "Angular", "Next.js"}
    if spa_frameworks.intersection(tech_stack):
        # Double check if there's very little HTML content in the raw response
        soup = BeautifulSoup(html, "html.parser")
        body_text = soup.body.get_text(strip=True) if soup.body else ""
        if len(body_text) < 500: # Highly likely an empty root div waiting for React/Vue client render
            return True
            
    # Fallback checks
    if "noscript" in html and ("javascript" in html or "js" in html):
        soup = BeautifulSoup(html, "html.parser")
        paragraphs = soup.find_all("p")
        if len(paragraphs) < 3:
            return True
            
    return False

def clean_text(text: str) -> str:
    """Clean extra spaces and newlines from parsed text."""
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text).strip()

def extract_dom_outline(soup: BeautifulSoup, max_depth: int = 5) -> str:
    """Create a simplified tree outline of the DOM structure."""
    lines = []
    
    def traverse(element, depth: int):
        if depth > max_depth or not element.name:
            return
        
        # Build tag representation with id and class
        tag_rep = element.name
        if element.get("id"):
            tag_rep += f"#{element.get('id')}"
        if element.get("class"):
            classes = ".".join(element.get("class"))
            tag_rep += f".{classes}"
            
        indent = "  " * depth
        lines.append(f"{indent}{tag_rep}")
        
        for child in element.find_all(recursive=False):
            traverse(child, depth + 1)
            
    if soup.body:
        traverse(soup.body, 0)
    else:
        traverse(soup, 0)
        
    return "\n".join(lines[:100]) # Cap DOM structure to top 100 lines for readability

def parse_html_content(html: str, url: str) -> Dict[str, Any]:
    """Parse HTML content using BeautifulSoup and extract structured information."""
    soup = BeautifulSoup(html, "html.parser")
    parsed_url = urlparse(url)
    base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
    
    # 1. Base Metadata
    title = soup.title.string.strip() if soup.title else ""
    meta_desc = soup.find("meta", attrs={"name": "description"})
    description = meta_desc.get("content", "").strip() if meta_desc else ""
    meta_keys = soup.find("meta", attrs={"name": "keywords"})
    keywords = meta_keys.get("content", "").strip() if meta_keys else ""
    
    # 2. Headings (H1 to H6)
    headers = {}
    for i in range(1, 7):
        tag_name = f"h{i}"
        headers[tag_name] = [clean_text(h.get_text()) for h in soup.find_all(tag_name) if h.get_text()]
        
    # 3. Paragraphs
    paragraphs_list = [clean_text(p.get_text()) for p in soup.find_all("p") if p.get_text()]
    paragraphs = "\n\n".join(paragraphs_list[:30]) # Grab first 30 paragraphs
    
    # 4. Images
    images = []
    for img in soup.find_all("img"):
        src = img.get("src")
        if src:
            alt = img.get("alt", "").strip()
            images.append({
                "url": urljoin(url, src),
                "alt": alt
            })
            
    # 5. Videos
    videos = []
    for video in soup.find_all("video"):
        src = video.get("src")
        if src:
            videos.append(urljoin(url, src))
        for source in video.find_all("source"):
            source_src = source.get("src")
            if source_src:
                videos.append(urljoin(url, source_src))
    for iframe in soup.find_all("iframe"):
        src = iframe.get("src", "")
        if "youtube.com" in src or "vimeo.com" in src:
            videos.append(src)
            
    # 6. Links (Internal, External, PDFs)
    internal_links = set()
    external_links = set()
    pdfs = set()
    
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        
        full_url = urljoin(url, href)
        parsed_href = urlparse(full_url)
        
        if full_url.lower().endswith(".pdf"):
            pdfs.add(full_url)
            
        if parsed_href.netloc == parsed_url.netloc:
            internal_links.add(full_url)
        else:
            external_links.add(full_url)
            
    # 7. Contact info
    emails = set(EMAIL_REGEX.findall(html))
    phones = set(PHONE_REGEX.findall(html))
    socials = set()
    
    # Scan links for socials
    for link in internal_links.union(external_links):
        for domain in SOCIAL_DOMAINS:
            if domain in link:
                socials.add(link)
                
    # 8. Tables
    tables = []
    for table in soup.find_all("table"):
        table_data = {"headers": [], "rows": []}
        # Get headers
        for th in table.find_all("th"):
            table_data["headers"].append(clean_text(th.get_text()))
        # Get rows
        for tr in table.find_all("tr"):
            row = [clean_text(td.get_text()) for td in tr.find_all("td")]
            if row:
                table_data["rows"].append(row)
        if table_data["headers"] or table_data["rows"]:
            tables.append(table_data)
            
    # 9. Lists
    lists = []
    for lst in soup.find_all(["ul", "ol"]):
        items = [clean_text(li.get_text()) for li in lst.find_all("li") if li.get_text()]
        if items:
            lists.append(items)
            
    # 10. SEO Metadata
    seo_metadata = {}
    for meta in soup.find_all("meta"):
        name = meta.get("name") or meta.get("property")
        content = meta.get("content")
        if name and content:
            seo_metadata[name] = content.strip()
            
    # 11. OpenGraph Data
    opengraph = {k: v for k, v in seo_metadata.items() if k.startswith("og:")}
    
    # 12. JSON-LD
    json_ld = []
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            if isinstance(data, list):
                json_ld.extend(data)
            else:
                json_ld.append(data)
        except Exception:
            pass
            
    # 13. Analytics Scripts
    analytics = []
    for name, pattern in ANALYTICS_PATTERNS.items():
        if re.search(pattern, html, re.IGNORECASE):
            analytics.append({"name": name, "type": "script"})
            
    # 14. Products and Prices Detection (via microdata or JSON-LD)
    products = []
    # Try finding in JSON-LD first
    for item in json_ld:
        if isinstance(item, dict) and item.get("@type") == "Product":
            prod_name = item.get("name")
            offers = item.get("offers", {})
            price = ""
            if isinstance(offers, dict):
                price = f"{offers.get('price', '')} {offers.get('priceCurrency', '')}".strip()
            elif isinstance(offers, list) and len(offers) > 0:
                price = f"{offers[0].get('price', '')} {offers[0].get('priceCurrency', '')}".strip()
            if prod_name:
                products.append({"name": prod_name, "price": price})
                
    # If no JSON-LD products, use CSS selector fallbacks
    if not products:
        # Check standard product layouts (divs containing product and price)
        for prod_div in soup.find_all(class_=re.compile(r'product|item|listing', re.IGNORECASE)):
            price_element = prod_div.find(class_=re.compile(r'price|amount|val', re.IGNORECASE))
            title_element = prod_div.find(["h2", "h3", "h4", "span", "a"], class_=re.compile(r'title|name|heading', re.IGNORECASE))
            if title_element and price_element:
                products.append({
                    "name": clean_text(title_element.get_text()),
                    "price": clean_text(price_element.get_text())
                })
                
    # 15. FAQ Detection
    faqs = []
    # Try finding in JSON-LD
    for item in json_ld:
        if isinstance(item, dict) and item.get("@type") == "FAQPage":
            for qa in item.get("mainEntity", []):
                q = qa.get("name")
                a = qa.get("acceptedAnswer", {}).get("text")
                if q and a:
                    faqs.append({"question": q, "answer": clean_text(BeautifulSoup(a, "html.parser").get_text())})
                    
    # Schema-less fallback for FAQs
    if not faqs:
        qa_divs = soup.find_all(class_=re.compile(r'faq|accordion|question-answer', re.IGNORECASE))
        for qa in qa_divs:
            q_elem = qa.find(class_=re.compile(r'question|trigger|header', re.IGNORECASE))
            a_elem = qa.find(class_=re.compile(r'answer|content|panel', re.IGNORECASE))
            if q_elem and a_elem:
                faqs.append({
                    "question": clean_text(q_elem.get_text()),
                    "answer": clean_text(a_elem.get_text())
                })
                
    # DOM Structure
    dom_structure = extract_dom_outline(soup)
    
    return {
        "title": title,
        "description": description,
        "keywords": keywords,
        "headers": headers,
        "paragraphs": paragraphs,
        "images": images[:50], # Limit to 50
        "videos": videos[:20], # Limit to 20
        "internalLinks": list(internal_links)[:100], # Limit to 100
        "externalLinks": list(external_links)[:100], # Limit to 100
        "pdfs": list(pdfs)[:30],
        "emails": list(emails),
        "phones": list(phones),
        "socials": list(socials),
        "tables": tables[:10],
        "lists": lists[:20],
        "products": products[:30],
        "faqs": faqs[:20],
        "seoMetadata": seo_metadata,
        "openGraph": opengraph,
        "jsonLd": json_ld[:10],
        "analytics": analytics,
        "domStructure": dom_structure
    }

async def scrape_url(url: str, respect_robots: bool = True) -> Dict[str, Any]:
    """Main scraping coordinator. Automatically switches between httpx and Playwright."""
    logger.info(f"Starting scraping process for: {url}")
    
    # 1. Robots.txt check
    if respect_robots and not can_fetch_robots(url, respect_robots=True):
        raise ValueError(f"Access forbidden by robots.txt rules for: {url}")
        
    start_time = time.time()
    
    # Initialize basic headers for HTTP request
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "fr,fr-FR;q=0.8,en-US;q=0.5,en;q=0.3",
    }
    
    html = ""
    response_headers = {}
    load_time_ms = 0
    page_size_bytes = 0
    
    # 2. Try static fetch first (Fast)
    try:
        async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=10.0) as client:
            resp = await client.get(url)
            load_time_ms = int((time.time() - start_time) * 1000)
            
            if resp.status_code != 200:
                raise Exception(f"HTTP request failed with status code {resp.status_code}")
                
            html = resp.text
            response_headers = {k.lower(): v for k, v in resp.headers.items()}
            page_size_bytes = len(resp.content)
    except Exception as e:
        logger.warning(f"Static fetch failed for {url}, trying Playwright fallback. Error: {str(e)}")
        
    # 3. Detect technology and dynamic requirements
    tech_stack = []
    if html:
        tech_stack = detect_technologies(html, response_headers)
        
    is_dynamic = not html or is_dynamic_site(html, tech_stack)
    
    # 4. Use Playwright for dynamic / failed loads
    if is_dynamic:
        logger.info(f"Site is dynamic or client-side rendered (SPA). Launching Playwright for: {url}")
        pw_start_time = time.time()
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                # Create a custom context with desktop user agent and viewport
                context = await browser.new_context(
                    user_agent=headers["User-Agent"],
                    viewport={"width": 1280, "height": 800}
                )
                page = await context.new_page()
                
                # Navigate to the page
                resp = await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                
                # Wait for content to render (networkidle or wait 3s)
                try:
                    await page.wait_for_load_state("networkidle", timeout=5000)
                except Exception:
                    pass # Ignore timeout waiting for network idle
                    
                html = await page.content()
                load_time_ms = int((time.time() - pw_start_time) * 1000)
                
                # Extract headers and size
                if resp:
                    response_headers = {k.lower(): v for k, v in (await resp.all_headers()).items()}
                page_size_bytes = len(html.encode("utf-8"))
                
                # Update tech stack detection on dynamically rendered page
                tech_stack = detect_technologies(html, response_headers)
                
                await browser.close()
        except Exception as e:
            logger.error(f"Playwright rendering failed for {url}: {str(e)}")
            if not html: # If we still have no html, raise error
                raise Exception(f"Failed to scrape site content via Playwright or HTTPX: {str(e)}")
                
    # 5. Parse content
    scraped_data = parse_html_content(html, url)
    
    # Append technology and performance details
    scraped_data["techStack"] = tech_stack
    scraped_data["performance"] = {
        "loadTimeMs": load_time_ms,
        "pageSizeBytes": page_size_bytes,
        "isDynamic": is_dynamic
    }
    
    return scraped_data
