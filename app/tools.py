import re
import logging
import asyncio
import inspect
import time
from typing import Any, Callable, Dict, List, Optional, Type
from functools import wraps
from pydantic import BaseModel, Field
from app.engines.rag_engine import RAGEngine

logger = logging.getLogger(__name__)

# ── Middleware ────────────────────────────────────────────────────────────────

def log_execution(func: Callable[..., Any]):
    """Middleware to log tool execution time and status."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        name = func.__name__
        logger.info("Starting tool execution: %s", name)
        try:
            result = await func(*args, **kwargs)
            duration = (time.perf_counter() - start_time) * 1000
            logger.info("Completed tool execution: %s | Duration: %.2fms", name, duration)
            return result
        except Exception as e:
            duration = (time.perf_counter() - start_time) * 1000
            logger.error("Failed tool execution: %s | Duration: %.2fms | Error: %s", name, duration, e)
            raise
    return wrapper

# ── Tool Registry ──────────────────────────────────────────────────────────────

class ToolRegistry:
    """Enterprise Tool Registry with Pydantic validation and introspection."""
    def __init__(self):
        self._tools: Dict[str, Callable[..., Any]] = {}
        self._models: Dict[str, Type[BaseModel]] = {}
        self._definitions: List[Dict[str, Any]] = []

    def register(self, name: str, description: str, model: Optional[Type[BaseModel]] = None):
        """
        Register a tool. If a Pydantic model is provided, it will be used for 
        OpenAI definition generation and runtime validation.
        """
        def decorator(func: Callable[..., Any]):
            wrapped_func = log_execution(func)
            self._tools[name] = wrapped_func
            
            if model:
                self._models[name] = model
                schema = model.model_json_schema()
                # Remove titles and extra metadata for cleaner OpenAI prompts
                properties = {k: {v2: k2 for v2, k2 in v.items() if v2 != "title"} 
                            for k, v in schema.get("properties", {}).items()}
                
                self._definitions.append({
                    "type": "function",
                    "function": {
                        "name": name,
                        "description": description,
                        "parameters": {
                            "type": "object",
                            "properties": properties,
                            "required": schema.get("required", [])
                        }
                    }
                })
            else:
                # Fallback to introspection for simple tools
                sig = inspect.signature(func)
                props = {}
                req = []
                for p_name, p in sig.parameters.items():
                    if p_name in ["rag_engine", "context"]: continue
                    props[p_name] = {"type": "string", "description": f"Parameter {p_name}"}
                    if p.default == inspect.Parameter.empty: req.append(p_name)
                
                self._definitions.append({
                    "type": "function",
                    "function": {
                        "name": name,
                        "description": description,
                        "parameters": {"type": "object", "properties": props, "required": req}
                    }
                })
            return wrapped_func
        return decorator

    @property
    def tools(self) -> Dict[str, Callable[..., Any]]: return self._tools

    @property
    def models(self) -> Dict[str, Type[BaseModel]]: return self._models

    @property
    def definitions(self) -> List[Dict[str, Any]]: return self._definitions

registry = ToolRegistry()

# ── Tool Models ───────────────────────────────────────────────────────────────

class CodeAnalysisArgs(BaseModel):
    code: str = Field(..., description="The source code or configuration string to analyze.")

class PolicyRetrievalArgs(BaseModel):
    query: str = Field("", description="The topic or area of policy to retrieve (e.g., 'auth', 'secrets').")

# ── Tools ────────────────────────────────────────────────────────────────────

POLICY_BASELINES = [
    "Authentication is required (POLICY-SEC-001).",
    "Public internet exposure (0.0.0.0/0) is restricted (POLICY-SEC-002).",
    "Hardcoded secrets are prohibited (POLICY-SEC-003).",
]

@registry.register("analyze_code", "Analyze code for policy violations like hardcoded secrets.", model=CodeAnalysisArgs)
async def analyze_code(code: str) -> List[str]:
    findings = []
    if re.search(r"(?i)api_key|password|secret|token", code):
        findings.append("Hardcoded secret pattern detected (Policy SEC-003 violation).")
    if "0.0.0.0" in code:
        findings.append("Public host binding (0.0.0.0) detected (Policy SEC-002 violation).")
    return findings or ["No immediate policy violations detected in code snippet."]

@registry.register("scan_vulnerabilities", "Scan code for common vulnerabilities like SQL injection.", model=CodeAnalysisArgs)
async def scan_vulnerabilities(code: str) -> List[str]:
    vulnerabilities = []
    if re.search(r"f[\"']SELECT.*WHERE", code, re.IGNORECASE):
        vulnerabilities.append("Critical SQL Injection risk: raw f-string used for query (Policy SEC-005 violation).")
    if re.search(r"debug\s*=\s*True", code, re.IGNORECASE):
        vulnerabilities.append("Insecure debug mode enabled in production code (Policy REL-001 violation).")
    return vulnerabilities or ["No standard high-risk vulnerabilities detected."]

@registry.register("get_policies", "Retrieve specific enterprise security/reliability policies.", model=PolicyRetrievalArgs)
async def get_policies(query: str = "", rag_engine: Optional[RAGEngine] = None) -> List[str]:
    if not rag_engine:
        return POLICY_BASELINES
    return rag_engine.retrieve(query) or POLICY_BASELINES

@registry.register("fetch_incidents", "Fetch historical security incidents to correlate with current issue.")
async def fetch_incidents() -> List[str]:
    # Mock incident database
    return [
        "INC-2024-081: Production outage caused by unhandled timeout in Payment Service.",
        "INC-2024-092: Information leak due to lack of PII masking in legacy logs."
    ]
