class AssistantError(Exception):
    """Base exception for all domain errors."""
    pass

class LLMError(AssistantError):
    """Error during interaction with the language model."""
    pass

class RAGError(AssistantError):
    """Base for RAG-related errors."""
    pass

class IndexNotFoundError(RAGError):
    """Vector database index is missing."""
    pass

class EmbeddingError(RAGError):
    """Error generating document embeddings."""
    pass

class ToolExecutionError(AssistantError):
    """Error during tool execution loop."""
    pass

class EmptyQueryError(AssistantError):
    """User submitted an empty query."""
    pass
