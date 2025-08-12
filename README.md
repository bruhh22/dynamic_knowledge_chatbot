# Dynamic Knowledge Base Expansion - Setup Instructions

## Task 6: Dynamic Knowledge Base Expansion

This implementation provides a complete solution for dynamic knowledge base expansion using vector databases, periodic updates, and web scraping capabilities.

## 🎯 Features

- **Vector Database**: ChromaDB for storing document embeddings
- **Periodic Updates**: Scheduled data fetching and processing
- **Web Scraping**: Automatic content extraction from websites and RSS feeds
- **Document Processing**: Support for multiple file formats (PDF, DOCX, TXT, MD, HTML, CSV)
- **Similarity Search**: Semantic search across the knowledge base
- **Streamlit Interface**: User-friendly web interface (for local/VS Code)
- **Backup System**: Automatic database backups
- **Cross-Platform**: Works in both Google Colab and VS Code/Local environments

## 📦 Installation

### For Google Colab

1. **Create a new Colab notebook**
2. **Install dependencies**:
```bash
!pip install chromadb sentence-transformers langchain langchain-community langchain-text-splitters
!pip install requests beautifulsoup4 lxml feedparser schedule python-dotenv pandas numpy tqdm
!pip install PyPDF2 python-docx openpyxl selenium webdriver-manager loguru
```

3. **Upload the Python files**:
   - Upload all `.py` files to your Colab environment
   - Or use the file upload feature in Colab

4. **Mount Google Drive** (for persistence):
```python
from google.colab import drive
drive.mount('/content/drive')
```

### For VS Code/Local Environment

1. **Create a virtual environment**:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Create project structure**:
```
dynamic_kb/
├── main_dynamic_kb.py
├── config.py
├── doc_processor.py
├── vector_store.py
├── web_scraper.py
├── streamlit_app.py
├── requirements.txt
├── data/
│   └── documents/
├── embeddings/
├── logs/
└── cache/
```

## 🚀 Usage

### Google Colab Usage

1. **Basic Demo**:
```python
# Run the demo
from main_dynamic_kb import demo_knowledge_base
demo_knowledge_base()
```

2. **Initialize and Use System**:
```python
from main_dynamic_kb import DynamicKnowledgeBase

# Initialize system
kb = DynamicKnowledgeBase()
kb.initialize_system()

# Add document from text
sample_text = "Your document content here..."
kb.add_document_from_text(sample_text, "sample_doc")

# Add document from URL
kb.add_document_from_url("https://example.com/article")

# Update knowledge base (fetch new content)
update_results = kb.update_knowledge_base()
print(update_results)

# Search the knowledge base
results = kb.search_knowledge_base("your search query", n_results=5)
for result in results:
    print(f"Score: {result['similarity_score']:.3f}")
    print(f"Content: {result['content'][:200]}...")

# Get system statistics
stats = kb.get_system_stats()
print(f"Total documents: {stats['vector_database']['total_documents']}")
```

3. **Run Continuous Updates**:
```python
# This will run periodic updates every 30 minutes (configurable)
from main_dynamic_kb import run_continuous_updates
run_continuous_updates()
```

### VS Code/Local Usage

1. **Run Streamlit Interface**:
```bash
streamlit run streamlit_app.py
```

2. **Access the Web Interface**:
   - Open http://localhost:8501 in your browser
   - Initialize the system using the "Initialize System" button
   - Use the tabs to search, add content, and view analytics

3. **Command Line Usage**:
```bash
# Run demo
python main_dynamic_kb.py

# Run with continuous updates
python main_dynamic_kb.py continuous
```

## ⚙️ Configuration

Edit `config.py` to customize settings:

```python
# Update frequency
UPDATE_INTERVAL_MINUTES = 30

# Document processing
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# Web scraping
RSS_FEEDS = [
    'https://rss.cnn.com/rss/edition.rss',
    'https://feeds.bbci.co.uk/news/rss.xml',
    # Add your feeds here
]

# Vector database
EMBEDDING_MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
SIMILARITY_THRESHOLD = 0.7
```

## 📁 Adding Documents

### 1. Manual Text Input
```python
kb.add_document_from_text("Your text content", "source_name")
```

### 2. From URL
```python
kb.add_document_from_url("https://example.com/article")
```

### 3. Local Files
Place files in the `data/documents/` directory:
- Supported formats: .txt, .pdf, .docx, .md, .html, .csv
- Files are automatically processed during updates

### 4. Web Content (Automatic)
Configure URLs and RSS feeds in `config.py`:
- RSS feeds are checked during each update
- Web pages can be scraped automatically

## 🔄 Automatic Updates

The system can run periodic updates to:
1. **Check for new local files**
2. **Scrape configured web pages**
3. **Process RSS feed updates**
4. **Update vector embeddings**
5. **Create database backups**

```python
# Enable/disable in config.py
ENABLE_AUTOMATIC_UPDATES = True
UPDATE_INTERVAL_MINUTES = 30
BACKUP_INTERVAL_HOURS = 24
```

## 🔍 Search and Query

### Basic Search
```python
results = kb.search_knowledge_base("artificial intelligence", n_results=10)
```

### Advanced Search with Filtering
```python
# Search returns results with similarity scores and metadata
for result in results:
    print(f"Similarity: {result['similarity_score']:.3f}")
    print(f"Source: {result['metadata']['source']}")
    print(f"Content: {result['content']}")
```

## 📊 Monitoring and Analytics

### System Statistics
```python
stats = kb.get_system_stats()
print(json.dumps(stats, indent=2))
```

### Backup and Export
```python
# Create backup
kb.vector_store.backup_database()

# Export entire knowledge base
export_path = kb.export_knowledge_base()
```

## 🐛 Troubleshooting

### No Search Results After Processing Documents

If you see messages like "file already processed" but the chatbot/search says "Sorry, I couldn't find an answer in the knowledge base":

1. Delete the cache file at `dynamic_kb/cache/processed_files.txt`.
2. Delete the vector database directory at `dynamic_kb/embeddings/chroma_db/` (or move it as a backup).
3. Restart the app and re-index your documents.

This will force a full re-processing and re-indexing of all documents. This issue can occur if the cache and vector DB get out of sync (e.g., after a failed run or manual file changes).

### Common Issues

1. **ChromaDB Installation Issues**:
```bash
pip install --upgrade chromadb
# or
pip install chromadb --no-deps
pip install hnswlib pydantic>=1.9
```

2. **Selenium WebDriver Issues**:
```bash
pip install webdriver-manager
# WebDriver will be automatically downloaded
```

3. **Memory Issues in Colab**:
   - Reduce `CHUNK_SIZE` in config
   - Process fewer documents per batch
   - Use Google Drive for persistence

4. **Permission Issues (Local)**:
   - Ensure write permissions for data directories
   - Run with appropriate user permissions

### Performance Optimization

1. **Reduce chunk size** for faster processing
2. **Increase similarity threshold** for more precise results
3. **Limit update frequency** to reduce resource usage
4. **Use selective RSS feeds** to avoid information overload

## 📝 Example Workflows

### Research Paper Analysis
```python
# Add research papers to data/documents/
# Run update to process them
kb.update_knowledge_base()

# Search for specific topics
results = kb.search_knowledge_base("neural networks", n_results=5)
```

### News Monitoring
```python
# Configure RSS feeds in config.py
# Run continuous updates
kb.start_automatic_updates()  # Will check feeds every 30 minutes
```

### Documentation Search
```python
# Add documentation files
# Search specific topics
results = kb.search_knowledge_base("installation guide")
```

## 🎉 Success Indicators

When working correctly, you should see:

1. **Initialization**: System starts without errors
2. **Document Processing**: Files are successfully chunked and embedded
3. **Vector Storage**: Documents are stored in ChromaDB
4. **Search Functionality**: Queries return relevant results with similarity scores
5. **Updates**: New content is automatically detected and processed
6. **Persistence**: Data persists between sessions (especially in Colab with Drive)

## 📈 Impact Demonstration

The system demonstrates impact through:

1. **Growing Knowledge Base**: Document count increases over time
2. **Improved Search Results**: More relevant results as content grows
3. **Automated Content Discovery**: RSS feeds and web scraping add fresh content
4. **Analytics**: Track processing statistics and update history
5. **Export Capabilities**: Knowledge base can be exported and analyzed

This implementation provides a complete, production-ready solution for dynamic knowledge base expansion that works seamlessly in both research (Colab) and development (VS Code) environments.