# Configuration file for Dynamic Knowledge Base Expansion
import os
from pathlib import Path
from typing import List, Dict, Any

class Config:
    """Configuration settings for the Dynamic Knowledge Base system"""
    
    # Environment detection
    # Environment detection
    try:
       from IPython import get_ipython
       IS_COLAB = 'google.colab' in str(get_ipython())
    except (NameError, ImportError):
       IS_COLAB = False

    
    # Base directories
    if IS_COLAB:
        BASE_DIR = Path('/content/dynamic_kb')
        DRIVE_MOUNT = Path('/content/drive/My Drive/dynamic_kb')
    else:
        BASE_DIR = Path.cwd() / 'dynamic_kb'
        DRIVE_MOUNT = None
    
    # Data directories
    DATA_DIR = BASE_DIR / 'data'
    EMBEDDINGS_DIR = BASE_DIR / 'embeddings'
    LOGS_DIR = BASE_DIR / 'logs'
    CACHE_DIR = BASE_DIR / 'cache'
    
    # Vector Database settings
    CHROMA_DB_PATH = str(EMBEDDINGS_DIR / 'chroma_db')
    COLLECTION_NAME = 'dynamic_knowledge_base'
    
    # Embedding settings
    EMBEDDING_MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    MAX_TOKENS_PER_CHUNK = 500
    
    # Document processing
    SUPPORTED_EXTENSIONS = ['.txt', '.pdf', '.docx', '.md', '.html', '.csv']
    MAX_FILE_SIZE_MB = 50
    
    # Web scraping settings
    WEB_SCRAPING_ENABLED = True
    REQUEST_DELAY = 1  # seconds between requests
    TIMEOUT = 30
    USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    
    # RSS Feed sources
    RSS_FEEDS = [
        'https://rss.cnn.com/rss/edition.rss',
        'https://feeds.bbci.co.uk/news/rss.xml',
        'https://arxiv.org/rss/cs.AI',
        'https://arxiv.org/rss/cs.LG',
    ]
    
    # Update schedule settings
    UPDATE_INTERVAL_MINUTES = 30  # How often to check for updates
    MAX_DOCUMENTS_PER_UPDATE = 50
    ENABLE_AUTOMATIC_UPDATES = True
    
    # Similarity search settings
    SIMILARITY_THRESHOLD = 0.7
    MAX_SEARCH_RESULTS = 10
    
    # Logging settings
    LOG_LEVEL = 'INFO'
    LOG_FORMAT = '{time:YYYY-MM-DD HH:mm:ss} | {level} | {name} | {message}'
    
    # API Keys (set as environment variables)
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    
    # Streamlit settings (for local version)
    STREAMLIT_PORT = 8501
    STREAMLIT_HOST = 'localhost'
    
    # Database backup settings
    ENABLE_BACKUP = True
    BACKUP_INTERVAL_HOURS = 24
    MAX_BACKUPS = 7
    
    @classmethod
    def create_directories(cls):
        """Create necessary directories if they don't exist"""
        directories = [
            cls.DATA_DIR,
            cls.EMBEDDINGS_DIR,
            cls.LOGS_DIR,
            cls.CACHE_DIR
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            
        # Create subdirectories
        (cls.DATA_DIR / 'documents').mkdir(exist_ok=True)
        (cls.DATA_DIR / 'web_content').mkdir(exist_ok=True)
        (cls.DATA_DIR / 'rss_feeds').mkdir(exist_ok=True)
        
        if cls.DRIVE_MOUNT and cls.IS_COLAB:
            cls.DRIVE_MOUNT.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def get_data_sources(cls) -> Dict[str, Any]:
        """Get configuration for different data sources"""
        return {
            'web_pages': {
                'enabled': cls.WEB_SCRAPING_ENABLED,
                'urls': [
                    'https://en.wikipedia.org/wiki/Artificial_intelligence',
                    'https://en.wikipedia.org/wiki/Machine_learning',
                    'https://en.wikipedia.org/wiki/Natural_language_processing'
                ]
            },
            'rss_feeds': {
                'enabled': True,
                'feeds': cls.RSS_FEEDS
            },
            'local_files': {
                'enabled': True,
                'watch_directories': [str(cls.DATA_DIR / 'documents')]
            }
        }
    
    @classmethod
    def validate_config(cls):
        """Validate configuration settings"""
        errors = []
        
        if cls.CHUNK_SIZE <= 0:
            errors.append("CHUNK_SIZE must be positive")
            
        if cls.CHUNK_OVERLAP >= cls.CHUNK_SIZE:
            errors.append("CHUNK_OVERLAP must be less than CHUNK_SIZE")
            
        if cls.UPDATE_INTERVAL_MINUTES < 1:
            errors.append("UPDATE_INTERVAL_MINUTES must be at least 1")
            
        if errors:
            raise ValueError("Configuration errors: " + "; ".join(errors))
        
        return True

# Initialize configuration
config = Config()
config.validate_config()
config.create_directories()