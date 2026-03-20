from typing import Annotated
from fastapi import Request, Depends
from app.core.config import Settings
from app.engines.rag_engine import RAGEngine
from app.engines.llm_client import LLMClient

def get_settings(request: Request) -> Settings:
    return request.app.state.settings

def get_rag_engine(request: Request) -> RAGEngine:
    return request.app.state.rag_engine

def get_llm_client(request: Request) -> LLMClient:
    return request.app.state.llm_client

SettingsDep = Annotated[Settings, Depends(get_settings)]
RAGDep = Annotated[RAGEngine, Depends(get_rag_engine)]
LLMDep = Annotated[LLMClient, Depends(get_llm_client)]
