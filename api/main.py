"""FastAPI application for production semantic search."""
import logging
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import os
from pathlib import Path

from src.database import init_db, get_db, SessionLocal
from src.models import Document, User
from src.search import SemanticSearchEngine
from src.tasks import index_document
from src.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Production Semantic Search Knowledge Base",
    description="Enterprise-grade semantic search with document ingestion, background indexing, and role-based access",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
init_db()

# Initialize search engine
search_engine = SemanticSearchEngine()

# Upload directory
UPLOAD_DIR = Path("./uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


# Request/Response models
class SearchRequest(BaseModel):
    query: str
    k: int = 10
    filter_metadata: Optional[Dict[str, Any]] = None


class DocumentCreate(BaseModel):
    title: str
    content: Optional[str] = None
    source_path: Optional[str] = None
    source_type: str = "text"
    metadata: Optional[Dict[str, Any]] = None


def get_current_user(authorization: Optional[str] = Header(None)) -> Optional[str]:
    """Extract user from authorization header (simplified)."""
    # In production, decode JWT token
    if authorization:
        return authorization.replace("Bearer ", "")
    return "anonymous"


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Production Semantic Search Knowledge Base API",
        "version": "1.0.0",
        "endpoints": {
            "search": "/search",
            "documents": "/documents",
            "upload": "/upload",
            "health": "/health"
        }
    }


@app.get("/health")
async def health():
    """Health check."""
    return {"status": "healthy"}


@app.post("/search")
async def search(
    request: SearchRequest,
    authorization: Optional[str] = Header(None)
):
    """Perform semantic search."""
    try:
        user_id = None  # Extract from token in production
        results = search_engine.search(
            query=request.query,
            k=request.k,
            filter_metadata=request.filter_metadata,
            user_id=user_id
        )
        return results
    except Exception as e:
        logger.error(f"Error in search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents")
async def create_document(
    document: DocumentCreate,
    db: SessionLocal = Depends(get_db)
):
    """Create a new document."""
    try:
        db_document = Document(
            title=document.title,
            content=document.content,
            source_path=document.source_path,
            source_type=document.source_type,
            metadata=document.metadata or {}
        )
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        
        # Trigger background indexing
        index_document.delay(db_document.id)
        
        return {
            "id": db_document.id,
            "title": db_document.title,
            "status": "created",
            "indexing": "queued"
        }
    except Exception as e:
        logger.error(f"Error creating document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    chunking_strategy: str = "recursive"
):
    """Upload and index a document file."""
    try:
        # Save file
        file_path = UPLOAD_DIR / file.filename
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Determine file type
        ext = Path(file.filename).suffix.lower()
        source_type = {
            ".pdf": "pdf",
            ".docx": "docx",
            ".txt": "text"
        }.get(ext, "unknown")
        
        # Create document record
        db = SessionLocal()
        document = Document(
            title=file.filename,
            source_path=str(file_path),
            source_type=source_type,
            metadata={"filename": file.filename}
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Trigger background indexing
        index_document.delay(document.id, chunking_strategy)
        
        return {
            "id": document.id,
            "filename": file.filename,
            "status": "uploaded",
            "indexing": "queued"
        }
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents")
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    db: SessionLocal = Depends(get_db)
):
    """List all documents."""
    documents = db.query(Document).offset(skip).limit(limit).all()
    return [
        {
            "id": doc.id,
            "title": doc.title,
            "source_type": doc.source_type,
            "indexed": doc.indexed,
            "created_at": doc.created_at.isoformat()
        }
        for doc in documents
    ]


@app.get("/documents/{document_id}")
async def get_document(
    document_id: int,
    db: SessionLocal = Depends(get_db)
):
    """Get document by ID."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "id": document.id,
        "title": document.title,
        "content": document.content,
        "source_path": document.source_path,
        "source_type": document.source_type,
        "metadata": document.metadata,
        "indexed": document.indexed,
        "created_at": document.created_at.isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )

