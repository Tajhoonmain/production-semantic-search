"""Celery tasks for background indexing."""
import logging
from celery import Celery
from src.config import settings
from src.database import SessionLocal, init_db
from src.models import Document, Chunk
from src.ingestion.document_processor import DocumentProcessor
from src.vector_store import VectorStore

logger = logging.getLogger(__name__)

# Initialize Celery
celery_app = Celery(
    "knowledge_base",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)


@celery_app.task
def index_document(document_id: int, chunking_strategy: str = "recursive"):
    """
    Background task to index a document.
    
    Args:
        document_id: ID of document to index
        chunking_strategy: Chunking strategy to use
    """
    try:
        db = SessionLocal()
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            logger.error(f"Document {document_id} not found")
            return
        
        logger.info(f"Indexing document {document_id}: {document.title}")
        
        # Process document
        processor = DocumentProcessor(chunking_strategy=chunking_strategy)
        
        # Determine file type and process
        source_path = document.source_path
        if source_path.endswith(".pdf"):
            chunks = processor.process_pdf(source_path)
        elif source_path.endswith(".docx"):
            chunks = processor.process_docx(source_path)
        elif source_path.startswith("http"):
            chunks = processor.process_web(source_path)
        else:
            chunks = processor.process_text(document.content or "")
        
        # Save chunks to database
        for idx, chunk_doc in enumerate(chunks):
            chunk = Chunk(
                document_id=document_id,
                content=chunk_doc.page_content,
                chunk_index=idx,
                chunk_size=len(chunk_doc.page_content),
                chunk_overlap=0,  # Could be calculated
                metadata=chunk_doc.metadata
            )
            db.add(chunk)
        
        # Add to vector store
        vector_store = VectorStore()
        vector_store.add_documents(chunks)
        vector_store.save()
        
        # Update document
        document.indexed = True
        db.commit()
        
        logger.info(f"Document {document_id} indexed successfully")
        
    except Exception as e:
        logger.error(f"Error indexing document {document_id}: {e}")
        raise
    finally:
        db.close()

