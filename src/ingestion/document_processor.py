"""Document processor for multiple file types."""
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from pypdf import PdfReader
from docx import Document as DocxDocument
from bs4 import BeautifulSoup
import requests
from langchain.schema import Document

from src.ingestion.chunking_strategies import get_chunker, ChunkingStrategy

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Processes documents of various types."""
    
    def __init__(
        self,
        chunking_strategy: str = "recursive",
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        """
        Initialize document processor.
        
        Args:
            chunking_strategy: Chunking strategy to use
            chunk_size: Size of chunks
            chunk_overlap: Overlap between chunks
        """
        self.chunker: ChunkingStrategy = get_chunker(
            strategy=chunking_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
    
    def process_pdf(self, file_path: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Process PDF file."""
        try:
            logger.info(f"Processing PDF: {file_path}")
            reader = PdfReader(file_path)
            
            full_text = ""
            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text()
                full_text += f"\n\n--- Page {page_num} ---\n\n{page_text}"
            
            base_metadata = {
                "source": str(file_path),
                "source_type": "pdf",
                "total_pages": len(reader.pages),
                **(metadata or {})
            }
            
            return self.chunker.chunk(full_text, base_metadata)
            
        except Exception as e:
            logger.error(f"Error processing PDF {file_path}: {e}")
            raise
    
    def process_docx(self, file_path: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Process DOCX file."""
        try:
            logger.info(f"Processing DOCX: {file_path}")
            doc = DocxDocument(file_path)
            
            full_text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            
            base_metadata = {
                "source": str(file_path),
                "source_type": "docx",
                **(metadata or {})
            }
            
            return self.chunker.chunk(full_text, base_metadata)
            
        except Exception as e:
            logger.error(f"Error processing DOCX {file_path}: {e}")
            raise
    
    def process_web(self, url: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Process web page."""
        try:
            logger.info(f"Processing web page: {url}")
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, "html.parser")
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            text = soup.get_text(separator="\n", strip=True)
            lines = [line.strip() for line in text.split("\n") if line.strip()]
            clean_text = "\n".join(lines)
            
            from urllib.parse import urlparse
            parsed_url = urlparse(url)
            
            base_metadata = {
                "source": url,
                "source_type": "web",
                "domain": parsed_url.netloc,
                "path": parsed_url.path,
                **(metadata or {})
            }
            
            return self.chunker.chunk(clean_text, base_metadata)
            
        except Exception as e:
            logger.error(f"Error processing web page {url}: {e}")
            raise
    
    def process_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Process plain text."""
        return self.chunker.chunk(text, metadata or {})

