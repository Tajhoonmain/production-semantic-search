"""Multiple chunking strategies for document processing."""
import logging
from typing import List, Dict, Any
from langchain.text_splitters import (
    RecursiveCharacterTextSplitter,
    TokenTextSplitter
)
from langchain.schema import Document
import tiktoken

logger = logging.getLogger(__name__)


class ChunkingStrategy:
    """Base class for chunking strategies."""
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Chunk text into documents."""
        raise NotImplementedError


class RecursiveCharacterChunker(ChunkingStrategy):
    """Recursive character-based chunking (default)."""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: List[str] = None
    ):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=separators or ["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Chunk using recursive character splitting."""
        docs = self.splitter.create_documents(
            texts=[text],
            metadatas=[metadata or {}]
        )
        for idx, doc in enumerate(docs):
            doc.metadata["chunk_index"] = idx
            doc.metadata["chunking_strategy"] = "recursive_character"
        return docs


class TokenBasedChunker(ChunkingStrategy):
    """Token-based chunking (better for LLM context windows)."""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        encoding_name: str = "cl100k_base"
    ):
        self.splitter = TokenTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            encoding_name=encoding_name
        )
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Chunk using token-based splitting."""
        docs = self.splitter.create_documents(
            texts=[text],
            metadatas=[metadata or {}]
        )
        for idx, doc in enumerate(docs):
            doc.metadata["chunk_index"] = idx
            doc.metadata["chunking_strategy"] = "token_based"
        return docs


class SemanticChunker(ChunkingStrategy):
    """Semantic chunking based on similarity (experimental)."""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        similarity_threshold: float = 0.5
    ):
        self.chunk_size = chunk_size
        self.similarity_threshold = similarity_threshold
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[Document]:
        """Chunk using semantic similarity."""
        # Simplified semantic chunking
        # In production, use sentence embeddings to find natural breaks
        sentences = text.split(". ")
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence)
            if current_length + sentence_length > self.chunk_size and current_chunk:
                chunks.append(". ".join(current_chunk))
                current_chunk = [sentence]
                current_length = sentence_length
            else:
                current_chunk.append(sentence)
                current_length += sentence_length
        
        if current_chunk:
            chunks.append(". ".join(current_chunk))
        
        docs = [
            Document(
                page_content=chunk,
                metadata={
                    **(metadata or {}),
                    "chunk_index": idx,
                    "chunking_strategy": "semantic"
                }
            )
            for idx, chunk in enumerate(chunks)
        ]
        return docs


def get_chunker(strategy: str = "recursive", **kwargs) -> ChunkingStrategy:
    """
    Get chunker by strategy name.
    
    Args:
        strategy: Strategy name (recursive, token, semantic)
        **kwargs: Chunker parameters
        
    Returns:
        ChunkingStrategy instance
    """
    strategies = {
        "recursive": RecursiveCharacterChunker,
        "token": TokenBasedChunker,
        "semantic": SemanticChunker
    }
    
    if strategy not in strategies:
        raise ValueError(f"Unknown strategy: {strategy}. Choose from {list(strategies.keys())}")
    
    return strategies[strategy](**kwargs)

