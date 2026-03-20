import os
import logging
from typing import List, Optional
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from app.core.config import Settings
from app.core.exceptions import IndexNotFoundError, EmbeddingError

logger = logging.getLogger(__name__)

class RAGEngine:
    """Service for policy retrieval using FAISS and OpenAI."""
    def __init__(self, settings: Settings):
        self.settings = settings
        self.embeddings = None
        self.vector_db = None

    def _get_embeddings(self) -> OpenAIEmbeddings:
        if not self.settings.openai_api_key:
            raise EmbeddingError("OPENAI_API_KEY is not configured.")
        
        if self.embeddings is None:
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=self.settings.openai_api_key,
                model=self.settings.embedding_model,
            )
        return self.embeddings

    def load_index(self):
        """Load the FAISS index from disk."""
        if not self.settings.faiss_index_path.exists():
            raise IndexNotFoundError(f"FAISS index not found at {self.settings.faiss_index_path}")
        
        try:
            self.vector_db = FAISS.load_local(
                str(self.settings.faiss_index_path),
                self._get_embeddings(),
                allow_dangerous_deserialization=True,
            )
            logger.info("FAISS index loaded successfully.")
        except Exception as e:
            logger.exception("Failed to load FAISS index.")
            raise IndexNotFoundError(f"Error loading index: {str(e)}")

    def retrieve(self, query: str, k: Optional[int] = None) -> List[str]:
        """Retrieve relevant context chunks."""
        if not self.vector_db:
            logger.warning("Retrieval called but index not loaded.")
            return []
        
        k = k or self.settings.retrieval_k
        try:
            results = self.vector_db.similarity_search(query, k=k)
            return [doc.page_content for doc in results]
        except Exception as e:
            logger.error("Error during RAG retrieval: %s", e)
            return []
