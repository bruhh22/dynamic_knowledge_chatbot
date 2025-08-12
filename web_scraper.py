# Web Scraper for Dynamic Knowledge Base
import requests
import feedparser
import time
from typing import List, Dict, Any, Optional, Set
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlparse
from pathlib import Path
import hashlib
import json

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from loguru import logger

from config import config
from doc_processor import document_processor

class WebScraper:
    """Handles web scraping for the dynamic knowledge base"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': config.USER_AGENT})
        
        # Set up Selenium WebDriver (for JavaScript-heavy pages)
        self.driver = None
        if config.IS_COLAB:
            self._setup_selenium_colab()
        else:
            self._setup_selenium_local()
        
        # Track processed URLs
        self.processed_urls = set()
        self._load_processed_urls_cache()
    
    def _setup_selenium_colab(self):
        """Set up Selenium for Google Colab"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("Selenium WebDriver initialized for Colab")
            
        except Exception as e:
            logger.warning(f"Could not initialize Selenium: {e}")
            self.driver = None
    
    def _setup_selenium_local(self):
        """Set up Selenium for local development"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # Run in background
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("Selenium WebDriver initialized for local development")
            
        except Exception as e:
            logger.warning(f"Could not initialize Selenium: {e}")
            self.driver = None
    
    def _load_processed_urls_cache(self):
        """Load cache of previously processed URLs"""
        cache_file = config.CACHE_DIR / 'processed_urls.json'
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    url_data = json.load(f)
                    self.processed_urls = set(url_data.get('urls', []))
            except Exception as e:
                logger.error(f"Error loading URL cache: {e}")
                self.processed_urls = set()
    
    def _save_processed_urls_cache(self):
        """Save cache of processed URLs"""
        cache_file = config.CACHE_DIR / 'processed_urls.json'
        try:
            url_data = {
                'urls': list(self.processed_urls),
                'last_updated': datetime.now().isoformat()
            }
            with open(cache_file, 'w') as f:
                json.dump(url_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving URL cache: {e}")
    
    def _get_url_hash(self, url: str) -> str:
        """Generate hash for URL to track changes"""
        return hashlib.md5(url.encode()).hexdigest()
    
    def is_url_processed(self, url: str) -> bool:
        """Check if URL has been processed before"""
        return url in self.processed_urls
    
    def mark_url_processed(self, url: str):
        """Mark URL as processed"""
        self.processed_urls.add(url)
        self._save_processed_urls_cache()
    
    def scrape_webpage(self, url: str, use_selenium: bool = False) -> Optional[Dict[str, Any]]:
        """Scrape content from a single webpage"""
        if self.is_url_processed(url):
            logger.info(f"URL already processed: {url}")
            return None
        
        try:
            logger.info(f"Scraping webpage: {url}")
            
            if use_selenium and self.driver:
                return self._scrape_with_selenium(url)
            else:
                return self._scrape_with_requests(url)
                
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return None
    
    def _scrape_with_requests(self, url: str) -> Dict[str, Any]:
        """Scrape webpage using requests and BeautifulSoup"""
        response = self.session.get(url, timeout=config.TIMEOUT)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            element.decompose()
        
        # Extract content
        title = soup.find('title')
        title = title.get_text().strip() if title else urlparse(url).netloc
        
        # Try to find main content
        main_content = None
        for selector in ['main', 'article', '[role="main"]', '.content', '#content']:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        if not main_content:
            main_content = soup.find('body')
        
        text_content = main_content.get_text(separator='\n', strip=True) if main_content else ""
        
        # Clean up text
        lines = text_content.split('\n')
        lines = [line.strip() for line in lines if line.strip()]
        cleaned_text = '\n'.join(lines)
        
        result = {
            'url': url,
            'title': title,
            'content': cleaned_text,
            'scraped_at': datetime.now().isoformat(),
            'method': 'requests'
        }
        
        self.mark_url_processed(url)
        return result
    
    def _scrape_with_selenium(self, url: str) -> Dict[str, Any]:
        """Scrape webpage using Selenium (for JavaScript-heavy pages)"""
        self.driver.get(url)
        time.sleep(3)  # Wait for JavaScript to load
        
        title = self.driver.title
        content = self.driver.find_element("tag name", "body").text
        
        result = {
            'url': url,
            'title': title,
            'content': content,
            'scraped_at': datetime.now().isoformat(),
            'method': 'selenium'
        }
        
        self.mark_url_processed(url)
        return result
    
    def scrape_multiple_urls(self, urls: List[str], use_selenium: bool = False) -> List[Dict[str, Any]]:
        """Scrape multiple URLs"""
        results = []
        
        for url in urls:
            try:
                result = self.scrape_webpage(url, use_selenium)
                if result:
                    results.append(result)
                
                # Add delay between requests to be respectful
                time.sleep(config.REQUEST_DELAY)
                
            except Exception as e:
                logger.error(f"Error scraping {url}: {e}")
                continue
        
        return results
    
    def scrape_rss_feed(self, feed_url: str) -> List[Dict[str, Any]]:
        """Scrape content from RSS feed"""
        try:
            logger.info(f"Scraping RSS feed: {feed_url}")
            
            feed = feedparser.parse(feed_url)
            
            if feed.bozo:
                logger.warning(f"RSS feed may have issues: {feed_url}")
            
            results = []
            for entry in feed.entries[:config.MAX_DOCUMENTS_PER_UPDATE]:
                
                # Check if we've already processed this entry
                entry_url = entry.get('link', '')
                if self.is_url_processed(entry_url):
                    continue
                
                # Extract content
                content = ""
                if hasattr(entry, 'content') and entry.content:
                    content = entry.content[0].value
                elif hasattr(entry, 'summary'):
                    content = entry.summary
                elif hasattr(entry, 'description'):
                    content = entry.description
                
                # Clean HTML from content
                if content:
                    soup = BeautifulSoup(content, 'html.parser')
                    content = soup.get_text()
                
                result = {
                    'url': entry_url,
                    'title': entry.get('title', ''),
                    'content': content,
                    'published': entry.get('published', ''),
                    'author': entry.get('author', ''),
                    'scraped_at': datetime.now().isoformat(),
                    'source_feed': feed_url,
                    'method': 'rss'
                }
                
                results.append(result)
                self.mark_url_processed(entry_url)
            
            logger.info(f"Scraped {len(results)} articles from RSS feed: {feed_url}")
            return results
            
        except Exception as e:
            logger.error(f"Error scraping RSS feed {feed_url}: {e}")
            return []
    
    def scrape_all_rss_feeds(self) -> List[Dict[str, Any]]:
        """Scrape all configured RSS feeds"""
        all_results = []
        
        for feed_url in config.RSS_FEEDS:
            results = self.scrape_rss_feed(feed_url)
            all_results.extend(results)
            
            # Add delay between feeds
            time.sleep(config.REQUEST_DELAY)
        
        return all_results
    
    def discover_links(self, url: str, same_domain_only: bool = True) -> List[str]:
        """Discover additional links from a webpage"""
        try:
            response = self.session.get(url, timeout=config.TIMEOUT)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            links = []
            base_domain = urlparse(url).netloc
            
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(url, href)
                
                # Parse the URL
                parsed = urlparse(full_url)
                
                # Filter links
                if same_domain_only and parsed.netloc != base_domain:
                    continue
                
                if parsed.scheme in ['http', 'https']:
                    links.append(full_url)
            
            # Remove duplicates and already processed URLs
            unique_links = list(set(links) - self.processed_urls)
            
            logger.info(f"Discovered {len(unique_links)} new links from {url}")
            return unique_links
            
        except Exception as e:
            logger.error(f"Error discovering links from {url}: {e}")
            return []
    
    def get_scraping_stats(self) -> Dict[str, Any]:
        """Get statistics about scraping activities"""
        return {
            'total_processed_urls': len(self.processed_urls),
            'cache_location': str(config.CACHE_DIR / 'processed_urls.json'),
            'selenium_available': self.driver is not None,
            'rss_feeds_count': len(config.RSS_FEEDS),
            'request_delay': config.REQUEST_DELAY,
            'timeout': config.TIMEOUT
        }
    
    def save_scraped_content(self, results: List[Dict[str, Any]]) -> List[str]:
        """Save scraped content to files and return file paths"""
        saved_files = []
        
        web_content_dir = config.DATA_DIR / 'web_content'
        web_content_dir.mkdir(exist_ok=True)
        
        for result in results:
            try:
                # Create filename from URL
                parsed_url = urlparse(result['url'])
                filename = f"{parsed_url.netloc}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                filename = filename.replace('/', '_').replace(':', '_')
                
                file_path = web_content_dir / filename
                
                # Write content to file
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"Title: {result['title']}\n")
                    f.write(f"URL: {result['url']}\n")
                    f.write(f"Scraped At: {result['scraped_at']}\n")
                    f.write(f"Method: {result['method']}\n\n")
                    f.write(result['content'])
                
                saved_files.append(str(file_path))
                
            except Exception as e:
                logger.error(f"Error saving scraped content: {e}")
                continue
        
        return saved_files
    
    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
            self.driver = None
        
        if self.session:
            self.session.close()

# Create global instance
web_scraper = WebScraper()