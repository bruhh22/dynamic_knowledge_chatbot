# Document Processor for Dynamic Knowledge Base
import os
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import mimetypes

# Document processing libraries
try:
    from PyPDF2 import PdfReader
except ImportError:
    PdfReader = None

try:
    from docx import Document
except ImportError:
    Document = None

import pandas as pd
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document as LangchainDocument
from loguru import logger

from config import config

class DocumentProcessor:
    """Handles document processing for the dynamic knowledge base"""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        self.processed_files = set()
        self._load_processed_files_cache()
    
    def _load_processed_files_cache(self):
        """Load cache of previously processed files"""
        cache_file = config.CACHE_DIR / 'processed_files.txt'
        if cache_file.exists():
            with open(cache_file, 'r') as f:
                self.processed_files = set(line.strip() for line in f)
    
    def _save_processed_files_cache(self):
        """Save cache of processed files"""
        cache_file = config.CACHE_DIR / 'processed_files.txt'
        with open(cache_file, 'w') as f:
            for file_hash in self.processed_files:
                f.write(f"{file_hash}\n")
    
    def _get_file_hash(self, file_path: Union[str, Path]) -> str:
        """Generate hash for file to track changes"""
        file_path = Path(file_path)
        
        # Include file path, size, and modification time in hash
        stat = file_path.stat()
        hash_input = f"{file_path}_{stat.st_size}_{stat.st_mtime}"
        
        return hashlib.md5(hash_input.encode()).hexdigest()
    
    def is_file_processed(self, file_path: Union[str, Path]) -> bool:
        """Check if file has been processed before"""
        file_hash = self._get_file_hash(file_path)
        return file_hash in self.processed_files
    
    def mark_file_processed(self, file_path: Union[str, Path]):
        """Mark file as processed"""
        file_hash = self._get_file_hash(file_path)
        self.processed_files.add(file_hash)
        self._save_processed_files_cache()
    
    def extract_text_from_file(self, file_path: Union[str, Path]) -> Optional[str]:
        """Extract text from various file formats"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return None
        
        # Check file size
        if file_path.stat().st_size > config.MAX_FILE_SIZE_MB * 1024 * 1024:
            logger.warning(f"File too large: {file_path}")
            return None
        
        extension = file_path.suffix.lower()
        
        try:
            if extension == '.txt':
                return self._extract_from_txt(file_path)
            elif extension == '.pdf':
                return self._extract_from_pdf(file_path)
            elif extension == '.docx':
                return self._extract_from_docx(file_path)
            elif extension == '.md':
                return self._extract_from_markdown(file_path)
            elif extension == '.html':
                return self._extract_from_html(file_path)
            elif extension == '.csv':
                return self._extract_from_csv(file_path)
            else:
                logger.warning(f"Unsupported file type: {extension}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            return None
    
    def _extract_from_txt(self, file_path: Path) -> str:
        """Extract text from .txt files"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    
    def _extract_from_pdf(self, file_path: Path) -> Optional[str]:
        """Extract text from .pdf files"""
        if PdfReader is None:
            logger.error("PyPDF2 not installed, cannot process PDF files")
            return None
        
        try:
            reader = PdfReader(str(file_path))
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
            return None
    
    def _extract_from_docx(self, file_path: Path) -> Optional[str]:
        """Extract text from .docx files"""
        if Document is None:
            logger.error("python-docx not installed, cannot process DOCX files")
            return None
        
        try:
            doc = Document(str(file_path))
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {e}")
            return None
    
    def _extract_from_markdown(self, file_path: Path) -> str:
        """Extract text from .md files"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    
    def _extract_from_html(self, file_path: Path) -> str:
        """Extract text from .html files"""
        from bs4 import BeautifulSoup
        
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            html_content = f.read()
        
        soup = BeautifulSoup(html_content, 'html.parser')
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        return soup.get_text()
    
    def _extract_from_csv(self, file_path: Path) -> str:
        """Extract text from .csv files"""
        try:
            df = pd.read_csv(file_path)
            # Convert DataFrame to text representation
            return df.to_string()
        except Exception as e:
            logger.error(f"Error reading CSV {file_path}: {e}")
            return ""
    
    def chunk_text(self, text: str, metadata: Dict[str, Any] = None) -> List[LangchainDocument]:
        """Split text into chunks suitable for embedding"""
        if not text or not text.strip():
            return []
        
        try:
            chunks = self.text_splitter.split_text(text)
            
            documents = []
            for i, chunk in enumerate(chunks):
                doc_metadata = metadata.copy() if metadata else {}
                doc_metadata.update({
                    'chunk_id': i,
                    'chunk_count': len(chunks),
                    'processed_at': datetime.now().isoformat()
                })
                
                documents.append(LangchainDocument(
                    page_content=chunk,
                    metadata=doc_metadata
                ))
            
            return documents
            
        except Exception as e:
            logger.error(f"Error chunking text: {e}")
            return []
    
    def process_file(self, file_path: Union[str, Path]) -> List[LangchainDocument]:
        """Process a single file and return chunked documents"""
        file_path = Path(file_path)
        
        if self.is_file_processed(file_path):
            logger.info(f"File already processed: {file_path}")
            return []
        
        logger.info(f"Processing file: {file_path}")
        
        # Extract text
        text = self.extract_text_from_file(file_path)
        if not text:
            return []
        
        # Create metadata
        metadata = {
            'source': str(file_path),
            'filename': file_path.name,
            'file_type': file_path.suffix.lower(),
            'file_size': file_path.stat().st_size,
            'created_at': datetime.fromtimestamp(file_path.stat().st_ctime).isoformat(),
            'modified_at': datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(),
        }
        
        # Chunk text
        documents = self.chunk_text(text, metadata)
        
        if documents:
            self.mark_file_processed(file_path)
            logger.info(f"Successfully processed {file_path}: {len(documents)} chunks")
        
        return documents
    
    def process_directory(self, directory_path: Union[str, Path], recursive: bool = True) -> List[LangchainDocument]:
        """Process all supported files in a directory"""
        directory_path = Path(directory_path)
        
        if not directory_path.exists() or not directory_path.is_dir():
            logger.error(f"Directory not found: {directory_path}")
            return []
        
        all_documents = []
        
        # Get file pattern
        pattern = "**/*" if recursive else "*"
        
        for file_path in directory_path.glob(pattern):
            if file_path.is_file() and file_path.suffix.lower() in config.SUPPORTED_EXTENSIONS:
                documents = self.process_file(file_path)
                all_documents.extend(documents)
        
        logger.info(f"Processed {len(all_documents)} documents from {directory_path}")
        return all_documents
    
    def process_text_content(self, text: str, source: str = "unknown") -> List[LangchainDocument]:
        """Process raw text content (e.g., from web scraping)"""
        if not text or not text.strip():
            return []
        
        metadata = {
            'source': source,
            'content_type': 'text',
            'processed_at': datetime.now().isoformat(),
        }
        
        return self.chunk_text(text, metadata)
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get statistics about processed files"""
        return {
            'total_processed_files': len(self.processed_files),
            'cache_location': str(config.CACHE_DIR / 'processed_files.txt'),
            'supported_extensions': config.SUPPORTED_EXTENSIONS,
            'chunk_size': config.CHUNK_SIZE,
            'chunk_overlap': config.CHUNK_OVERLAP
        }

# Create global instance
document_processor = DocumentProcessor()