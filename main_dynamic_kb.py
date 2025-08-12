# Dynamic Knowledge Base Expansion - Main Implementation
# Compatible with both Google Colab and VS Code/Local environments

import os
import sys
import time
import schedule
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path
import json



IS_COLAB = False  # Colab support removed for local-only usage

# Set up logging
from loguru import logger
import sys

logger.remove()  # Remove default handler
if IS_COLAB:
    logger.add(sys.stderr, level="INFO", 
              format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | {message}")
else:
    logger.add(sys.stderr, level="INFO", 
              format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | {message}")
    logger.add("logs/dynamic_kb.log", level="DEBUG", rotation="1 MB")

# Import our custom modules
from config import config
from doc_processor import document_processor
from vector_store import vector_store
from web_scraper import web_scraper

class DynamicKnowledgeBase:
    """Main class for Dynamic Knowledge Base Expansion system"""
    
    def __init__(self):
        self.config = config
        self.document_processor = document_processor
        self.vector_store = vector_store
        self.web_scraper = web_scraper
        
        self.stats = {
            'total_documents_processed': 0,
            'total_updates': 0,
            'last_update': None,
            'errors': []
        }
        
        logger.info("Dynamic Knowledge Base initialized")
        self._log_system_info()
    
    def _log_system_info(self):
        """Log system information"""
        logger.info(f"Running in {'Google Colab' if IS_COLAB else 'Local Environment'}")
        logger.info(f"Base directory: {config.BASE_DIR}")
        logger.info(f"Vector database: {config.CHROMA_DB_PATH}")
        logger.info(f"Embedding model: {config.EMBEDDING_MODEL}")
    
    def initialize_system(self):
        """Initialize the knowledge base system"""
        try:
            logger.info("Initializing Dynamic Knowledge Base system...")
            
            # Create necessary directories
            config.create_directories()
            logger.info("Created necessary directories")
            
            # Initialize vector database
            stats = self.vector_store.get_collection_stats()
            logger.info(f"Vector database initialized - Total documents: {stats.get('total_documents', 0)}")
            
            # Process initial documents if any exist
            initial_docs = self.process_initial_documents()
            if initial_docs > 0:
                logger.info(f"Processed {initial_docs} initial documents")
            
            logger.info("System initialization complete!")
            return True
            
        except Exception as e:
            logger.error(f"Error during system initialization: {e}")
            return False
    
    def process_initial_documents(self) -> int:
        """Process any documents in the data directory"""
        data_dir = config.DATA_DIR / 'documents'
        
        if not data_dir.exists():
            return 0
        
        # Process all files in the documents directory
        documents = self.document_processor.process_directory(data_dir, recursive=True)
        
        if documents:
            # Add to vector database
            success = self.vector_store.add_documents(documents)
            if success:
                self.stats['total_documents_processed'] += len(documents)
                logger.info(f"Added {len(documents)} initial documents to vector database")
                return len(documents)
        
        return 0
    
    def update_knowledge_base(self) -> Dict[str, Any]:
        """Perform a complete update of the knowledge base"""
        logger.info("Starting knowledge base update...")
        
        update_results = {
            'timestamp': datetime.now().isoformat(),
            'new_documents': 0,
            'updated_documents': 0,
            'web_content': 0,
            'rss_articles': 0,
            'errors': []
        }
        
        try:
            # 1. Check for new local files
            new_docs = self._process_new_local_files()
            update_results['new_documents'] = len(new_docs)
            
            # 2. Scrape web content if enabled
            if config.WEB_SCRAPING_ENABLED:
                web_results = self._scrape_web_content()
                update_results['web_content'] = len(web_results)
            
            # 3. Process RSS feeds
            rss_results = self._process_rss_feeds()
            update_results['rss_articles'] = len(rss_results)
            
            # 4. Update statistics
            self.stats['total_updates'] += 1
            self.stats['last_update'] = datetime.now().isoformat()
            
            # 5. Backup database if configured
            if config.ENABLE_BACKUP:
                self._backup_database()
            
            total_new = (update_results['new_documents'] + 
                        update_results['web_content'] + 
                        update_results['rss_articles'])
            
            logger.info(f"Knowledge base update complete - Added {total_new} new items")
            
            return update_results
            
        except Exception as e:
            error_msg = f"Error during knowledge base update: {e}"
            logger.error(error_msg)
            update_results['errors'].append(error_msg)
            self.stats['errors'].append(error_msg)
            return update_results
    
    def _process_new_local_files(self) -> List[Any]:
        """Process any new local files"""
        documents_dir = config.DATA_DIR / 'documents'
        
        if not documents_dir.exists():
            return []
        
        # Process new files
        new_documents = self.document_processor.process_directory(documents_dir)
        
        if new_documents:
            success = self.vector_store.add_documents(new_documents)
            if success:
                self.stats['total_documents_processed'] += len(new_documents)
                logger.info(f"Processed {len(new_documents)} new local files")
        
        return new_documents
    
    def _scrape_web_content(self) -> List[Any]:
        """Scrape web content and add to knowledge base"""
        try:
            data_sources = config.get_data_sources()
            web_pages = data_sources.get('web_pages', {})
            
            if not web_pages.get('enabled', False):
                return []
            
            urls = web_pages.get('urls', [])
            
            # Scrape web pages
            scraped_results = self.web_scraper.scrape_multiple_urls(urls)
            
            if not scraped_results:
                return []
            
            # Convert scraped content to documents
            documents = []
            for result in scraped_results:
                if result['content']:
                    docs = self.document_processor.process_text_content(
                        result['content'], 
                        source=result['url']
                    )
                    documents.extend(docs)
            
            # Add to vector database
            if documents:
                success = self.vector_store.add_documents(documents)
                if success:
                    logger.info(f"Added {len(documents)} web content documents")
            
            return documents
            
        except Exception as e:
            logger.error(f"Error scraping web content: {e}")
            return []
    
    def _process_rss_feeds(self) -> List[Any]:
        """Process RSS feeds and add to knowledge base"""
        try:
            # Scrape RSS feeds
            rss_results = self.web_scraper.scrape_all_rss_feeds()
            
            if not rss_results:
                return []
            
            # Convert RSS content to documents
            documents = []
            for result in rss_results:
                if result['content']:
                    docs = self.document_processor.process_text_content(
                        f"Title: {result['title']}\n\n{result['content']}", 
                        source=result['url']
                    )
                    
                    # Add RSS-specific metadata
                    for doc in docs:
                        doc.metadata.update({
                            'title': result['title'],
                            'author': result.get('author', ''),
                            'published': result.get('published', ''),
                            'source_feed': result.get('source_feed', ''),
                            'content_type': 'rss_article'
                        })
                    
                    documents.extend(docs)
            
            # Add to vector database
            if documents:
                success = self.vector_store.add_documents(documents)
                if success:
                    logger.info(f"Added {len(documents)} RSS article documents")
            
            return documents
            
        except Exception as e:
            logger.error(f"Error processing RSS feeds: {e}")
            return []
    
    def _backup_database(self):
        """Backup the vector database"""
        try:
            backup_success = self.vector_store.backup_database()
            if backup_success:
                logger.info("Database backup completed successfully")
            else:
                logger.warning("Database backup failed")
        except Exception as e:
            logger.error(f"Error during database backup: {e}")
    
    def search_knowledge_base(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """Search the knowledge base"""
        try:
            results = self.vector_store.search_similar(query, n_results)
            logger.info(f"Search query: '{query}' returned {len(results)} results")
            return results
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []
    
    def add_document_from_text(self, text: str, source: str = "manual_input") -> bool:
        """Add a document from raw text"""
        try:
            documents = self.document_processor.process_text_content(text, source)
            
            if documents:
                success = self.vector_store.add_documents(documents)
                if success:
                    self.stats['total_documents_processed'] += len(documents)
                    logger.info(f"Added document from text: {len(documents)} chunks")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error adding document from text: {e}")
            return False
    
    def add_document_from_url(self, url: str) -> bool:
        """Add a document by scraping a URL"""
        try:
            result = self.web_scraper.scrape_webpage(url)
            
            if result and result['content']:
                documents = self.document_processor.process_text_content(
                    result['content'], 
                    source=url
                )
                
                if documents:
                    success = self.vector_store.add_documents(documents)
                    if success:
                        self.stats['total_documents_processed'] += len(documents)
                        logger.info(f"Added document from URL {url}: {len(documents)} chunks")
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error adding document from URL {url}: {e}")
            return False
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        try:
            vector_stats = self.vector_store.get_collection_stats()
            processing_stats = self.document_processor.get_processing_stats()
            scraping_stats = self.web_scraper.get_scraping_stats()
            
            return {
                'system': {
                    'environment': 'Google Colab' if IS_COLAB else 'Local',
                    'base_directory': str(config.BASE_DIR),
                    'last_update': self.stats.get('last_update'),
                    'total_updates': self.stats.get('total_updates'),
                },
                'vector_database': vector_stats,
                'document_processing': processing_stats,
                'web_scraping': scraping_stats,
                'processing_stats': self.stats
            }
        except Exception as e:
            logger.error(f"Error getting system stats: {e}")
            return {}
    
    def start_automatic_updates(self):
        """Start automatic periodic updates"""
        if not config.ENABLE_AUTOMATIC_UPDATES:
            logger.info("Automatic updates are disabled")
            return
        
        # Schedule updates
        schedule.every(config.UPDATE_INTERVAL_MINUTES).minutes.do(self.update_knowledge_base)
        
        # Schedule backups if enabled
        if config.ENABLE_BACKUP:
            schedule.every(config.BACKUP_INTERVAL_HOURS).hours.do(self._backup_database)
        
        logger.info(f"Automatic updates scheduled every {config.UPDATE_INTERVAL_MINUTES} minutes")
        
        # Run scheduler
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            logger.info("Automatic updates stopped by user")
        except Exception as e:
            logger.error(f"Error in automatic updates: {e}")
    
    def refresh_knowledge_base(self) -> Dict[str, Any]:
        """Manual refresh/update trigger - useful for UI buttons"""
        logger.info("Manual knowledge base refresh triggered")
        return self.update_knowledge_base()
    
    def export_knowledge_base(self, export_path: Optional[str] = None) -> str:
        """Export the entire knowledge base"""
        try:
            if export_path is None:
                export_path = config.BASE_DIR / f"kb_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            # Get all documents from vector database
            stats = self.get_system_stats()
            
            export_data = {
                'export_timestamp': datetime.now().isoformat(),
                'system_stats': stats,
                'config': {
                    'embedding_model': config.EMBEDDING_MODEL,
                    'chunk_size': config.CHUNK_SIZE,
                    'chunk_overlap': config.CHUNK_OVERLAP
                }
            }
            
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Knowledge base exported to: {export_path}")
            return str(export_path)
            
        except Exception as e:
            logger.error(f"Error exporting knowledge base: {e}")
            return ""
    
    def cleanup(self):
        """Clean up resources"""
        try:
            self.web_scraper.cleanup()
            logger.info("Resources cleaned up successfully")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

# Main execution functions
def demo_knowledge_base():
    """Demonstration of the Dynamic Knowledge Base system"""
    print("=== Dynamic Knowledge Base Expansion Demo ===")
    
    # Initialize system
    kb = DynamicKnowledgeBase()
    
    if not kb.initialize_system():
        print("Failed to initialize system")
        return
    
    # Show initial stats
    stats = kb.get_system_stats()
    print(f"Initial documents in database: {stats['vector_database'].get('total_documents', 0)}")
    
    # Add some sample content
    sample_text = """
    Artificial Intelligence (AI) is a branch of computer science that aims to create 
    intelligent machines that work and react like humans. Some of the activities 
    computers with artificial intelligence are designed for include speech recognition, 
    learning, planning, and problem solving.
    """
    
    print("\nAdding sample document...")
    kb.add_document_from_text(sample_text, "demo_sample")
    
    # Perform knowledge base update
    print("\nPerforming knowledge base update...")
    update_results = kb.update_knowledge_base()
    print(f"Update results: {update_results}")
    
    # Search the knowledge base
    print("\nSearching knowledge base...")
    search_results = kb.search_knowledge_base("What is artificial intelligence?", 3)
    for i, result in enumerate(search_results, 1):
        print(f"Result {i} (similarity: {result['similarity_score']:.3f}): {result['content'][:100]}...")
    
    # Show final stats
    final_stats = kb.get_system_stats()
    print(f"\nFinal documents in database: {final_stats['vector_database'].get('total_documents', 0)}")
    
    # Export knowledge base
    export_path = kb.export_knowledge_base()
    print(f"Knowledge base exported to: {export_path}")
    
    # Cleanup
    kb.cleanup()
    print("\nDemo completed!")

def run_continuous_updates():
    """Run the system with continuous automatic updates"""
    print("=== Starting Dynamic Knowledge Base with Continuous Updates ===")
    
    kb = DynamicKnowledgeBase()
    
    if not kb.initialize_system():
        print("Failed to initialize system")
        return
    
    try:
        print(f"Starting automatic updates every {config.UPDATE_INTERVAL_MINUTES} minutes...")
        print("Press Ctrl+C to stop")
        kb.start_automatic_updates()
    except KeyboardInterrupt:
        print("\nStopping automatic updates...")
    finally:
        kb.cleanup()

if __name__ == "__main__":
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "continuous":
        run_continuous_updates()
    else:
        demo_knowledge_base()