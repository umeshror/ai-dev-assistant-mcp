import asyncio
import json
import logging
import time
from typing import Any, Dict, List, Optional
from dataclasses import dataclass

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.engines.llm_client import LLMClient
from app.engines.rag_engine import RAGEngine
from app.models.analysis import AnalysisResponse

# Setup enterprise logging for the demo
setup_logging("INFO")
logger = logging.getLogger("demo")

@dataclass
class MockFunction:
    name: str
    arguments: str

@dataclass
class MockToolCall:
    id: str
    function: MockFunction

class MockedLLMClient(LLMClient):
    """A version of LLMClient that mocks OpenAI calls but runs real tool logic."""
    async def analyze(self, query: str, context: Optional[Dict[str, Any]] = None) -> AnalysisResponse:
        logger.info("DEMO: Initiating analysis for query: %s", query)
        
        # 1. Simulate the first LLM call deciding to call tools
        logger.info("DEMO: Mocking LLM decision to call 'analyze_code' and 'scan_vulnerabilities'...")
        mock_tool_calls = [
            MockToolCall(id="call_1", function=MockFunction(name="analyze_code", arguments=json.dumps({"code": query}))),
            MockToolCall(id="call_2", function=MockFunction(name="scan_vulnerabilities", arguments=json.dumps({"code": query}))),
            MockToolCall(id="call_3", function=MockFunction(name="fetch_incidents", arguments="{}")),
        ]
        
        # 2. Run REAL tool execution (with Pydantic validation and logging middleware!)
        tool_results = await asyncio.gather(*[
            self._execute_tool(tc) for tc in mock_tool_calls
        ])
        
        # 3. Simulate the final synthesis into the strict JSON format
        logger.info("DEMO: Mocking final synthesis...")
        mock_final_json = {
            "violations": ["Hardcoded secret pattern detected (Policy SEC-003 violation)."],
            "vulnerabilities": ["Critical SQL Injection risk: raw f-string used for query (Policy SEC-005 violation)."],
            "risks": ["Potential exposure of production database via SQLi."],
            "incident_matches": ["INC-2024-092: Information leak due to lack of PII masking in legacy logs."],
            "recommendations": [
                "Remove hardcoded secrets and use AWS Secrets Manager.",
                "Use parameterized queries instead of f-strings for SQL.",
                "Enable PII masking in logging middleware."
            ]
        }
        
        return AnalysisResponse(**mock_final_json)

async def run_demo():
    settings = get_settings()
    rag_engine = RAGEngine(settings=settings)
    client = MockedLLMClient(settings=settings, rag_engine=rag_engine)
    
    vulnerable_code = "db.execute(f'SELECT * FROM users WHERE token = {token}')"
    
    print("\n" + "="*65)
    print("🚀 AI DEVELOPER SECURITY ASSISTANT - ENTERPRISE DEMO")
    print("="*65)
    
    # This will trigger the logging and timing middleware!
    result = await client.analyze(vulnerable_code)
    
    print("\n" + "="*65)
    print("📝 FINAL STRUCTURED RESPONSE (JSON)")
    print("="*65)
    print(result.model_dump_json(indent=2))
    print("="*65 + "\n")

if __name__ == "__main__":
    asyncio.run(run_demo())
