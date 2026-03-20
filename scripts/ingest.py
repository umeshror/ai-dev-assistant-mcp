import os
import logging
import asyncio
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain.text_splitter import CharacterTextSplitter
from app.core.config import get_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def ingest_policies():
    """Enterprise policy ingestion script."""
    settings = get_settings()
    
    if not settings.openai_api_key:
        logger.error("OPENAI_API_KEY is not set.")
        return

    if not settings.policies_file.exists():
        logger.error("Policy file not found: %s", settings.policies_file)
        return

    logger.info("Reading policies from %s", settings.policies_file)
    with open(settings.policies_file, "r") as f:
        raw_text = f.read()

    text_splitter = CharacterTextSplitter(separator="\n\n", chunk_size=500, chunk_overlap=0)
    docs = text_splitter.split_text(raw_text)
    
    logger.info("Embedding %d policy chunks...", len(docs))
    embeddings = OpenAIEmbeddings(
        openai_api_key=settings.openai_api_key,
        model=settings.embedding_model,
    )
    
    vector_db = FAISS.from_texts(docs, embeddings)
    
    settings.faiss_index_path.parent.mkdir(parents=True, exist_ok=True)
    vector_db.save_local(str(settings.faiss_index_path))
    logger.info("FAISS index saved successfully at %s", settings.faiss_index_path)

if __name__ == "__main__":
    try:
        ingest_policies()
    except Exception:
        logger.exception("Ingestion failed.")
