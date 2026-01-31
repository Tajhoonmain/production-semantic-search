# Production Semantic Search Knowledge Base

A production-ready semantic search system with document ingestion, background indexing, multiple chunking strategies, metadata filtering, role-based access control, and a beautiful Next.js frontend.

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Document Ingestion                        │
│  (PDF, DOCX, Web, Text) → Chunking Strategies              │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
            ┌──────────────────────┐
            │   Background Queue    │  ← Celery Tasks
            │    (Redis Broker)    │
            └──────────┬───────────┘
                       │
                       ▼
            ┌──────────────────────┐
            │   Vector Store        │  ← FAISS + Redis Cache
            │   (Embeddings)        │
            └──────────┬───────────┘
                       │
                       ▼
            ┌──────────────────────┐
            │   Search API          │  ← FastAPI
            │   (Metadata Filters) │
            └──────────┬───────────┘
                       │
                       ▼
            ┌──────────────────────┐
            │   Frontend UI         │  ← Next.js
            │   (Beautiful Search)  │
            └──────────────────────┘
```

## 🚀 Why This System is Advanced

### 1. **Multiple Chunking Strategies**
- **Recursive Character**: Default, works well for most documents
- **Token-Based**: Better for LLM context windows, respects token boundaries
- **Semantic**: Experimental chunking based on semantic similarity
- Easy to compare and benchmark different strategies

### 2. **Background Indexing Pipeline**
- Celery-based async processing
- Non-blocking document ingestion
- Scalable queue system with Redis
- Automatic retry on failures

### 3. **Production Optimizations**
- **Redis Caching**: Embedding cache for faster repeated queries
- **Latency Optimization**: Efficient vector search with FAISS
- **Metadata Filtering**: Filter results by source type, date, etc.
- **Query Analytics**: Track search patterns and performance

### 4. **Role-Based Access Control**
- Simple but extensible RBAC system
- Admin, Editor, Viewer roles
- Ready for JWT token integration

### 5. **Beautiful Frontend**
- Modern Next.js 14 with TypeScript
- Tailwind CSS for styling
- Real-time search with loading states
- Responsive design

## 🛠️ Tech Stack

**Backend:**
- FastAPI (async API)
- Celery (background tasks)
- Redis (caching + message broker)
- FAISS (vector search)
- SQLAlchemy (database)
- OpenAI Embeddings

**Frontend:**
- Next.js 14 (React framework)
- TypeScript
- Tailwind CSS
- Axios (HTTP client)

## ⚡ Quick Setup (Under 2 Minutes)

### 1. Backend Setup

```bash
cd production-semantic-search
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env and add OPENAI_API_KEY

# Initialize database
python -c "from src.database import init_db; init_db()"

# Start Redis (required for Celery)
redis-server

# Start Celery worker (in separate terminal)
celery -A src.tasks.celery_app worker --loglevel=info

# Start API server
python -m api.main
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 3. Test the System

```bash
# Upload a document
curl -X POST "http://localhost:8000/upload" \
  -F "file=@document.pdf" \
  -F "chunking_strategy=recursive"

# Search
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the main topic?", "k": 5}'
```

## 📊 Chunking Strategy Comparison

The system supports multiple chunking strategies. Compare them:

```python
# Recursive Character (default)
processor = DocumentProcessor(chunking_strategy="recursive")

# Token-Based
processor = DocumentProcessor(chunking_strategy="token")

# Semantic
processor = DocumentProcessor(chunking_strategy="semantic")
```

**When to use each:**
- **Recursive**: General purpose, good for most documents
- **Token**: When you need precise token counts for LLM context
- **Semantic**: For documents with natural semantic breaks

## 🎯 Key Features

### Document Ingestion
- Support for PDF, DOCX, Web pages, Plain text
- Automatic file type detection
- Metadata preservation
- Batch processing support

### Semantic Search
- Vector similarity search
- Metadata filtering
- Configurable result count
- Response time tracking

### Background Processing
- Async document indexing
- Queue management
- Error handling and retries
- Progress tracking

### Caching Layer
- Redis-based embedding cache
- Reduces API costs
- Faster repeated queries
- Configurable TTL

## 📁 Project Structure

```
production-semantic-search/
├── src/
│   ├── ingestion/
│   │   ├── chunking_strategies.py    # Multiple chunking strategies
│   │   └── document_processor.py     # Document processing
│   ├── models.py                      # Database models
│   ├── database.py                    # DB connection
│   ├── vector_store.py                # FAISS + Redis cache
│   ├── search.py                      # Search engine
│   ├── tasks.py                       # Celery tasks
│   └── auth.py                        # RBAC
├── api/
│   └── main.py                        # FastAPI app
├── frontend/
│   ├── app/
│   │   ├── page.tsx                   # Main search UI
│   │   └── layout.tsx
│   └── package.json
├── requirements.txt
└── README.md
```

## 🔬 Performance Metrics

The system tracks:
- **Response Time**: Average search latency
- **Result Quality**: Relevance scores
- **Cache Hit Rate**: Embedding cache effectiveness
- **Indexing Speed**: Documents processed per minute

## 🔮 Future Improvements

- [ ] Advanced chunking strategies (sentence transformers, sliding windows)
- [ ] Multi-vector search (multiple embeddings per document)
- [ ] Query expansion and reformulation
- [ ] A/B testing framework for chunking strategies
- [ ] Real-time index updates
- [ ] Distributed vector store (Weaviate, Pinecone)
- [ ] Advanced analytics dashboard
- [ ] JWT-based authentication
- [ ] Document versioning
- [ ] Full-text search hybrid (Elasticsearch integration)

## 📝 License

MIT License - Production-ready code for your portfolio.

---

**Built to demonstrate deployable AI systems with production-grade architecture**

