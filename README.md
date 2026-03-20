# AI Developer Security Assistant

Production-style backend for an internal AI-powered developer assistant that combines retrieval-augmented generation with MCP-style tool calling. The system retrieves relevant policies from a FAISS index, lets the LLM dynamically invoke backend tools, and returns a strict JSON analysis covering policy violations, vulnerabilities, reliability risks, and incident correlations.

## Problem Statement

Enterprise development teams need fast security and compliance feedback during design and implementation, but security knowledge is usually split across static policy documents, past incident reports, and separate scanners. This project unifies those sources behind a single FastAPI service so an LLM can retrieve policies with RAG, call analysis tools dynamically, and produce a structured response suitable for automation.

## Architecture Diagram

```mermaid
flowchart LR
    Client["Client / Developer"] --> API["FastAPI API"]
    API --> LLM["OpenAI LLM"]
    LLM --> MCP{"Tool call needed?"}
    MCP -->|Yes| Tools["MCP-style Tools"]
    MCP -->|No| Response["Strict JSON Response"]
    Tools --> Analyze["analyze_code(code)"]
    Tools --> Scan["scan_vulnerabilities(code)"]
    Tools --> Policies["get_policies(query)"]
    Tools --> Incidents["fetch_incidents()"]
    Policies --> RAG["RAG Service"]
    RAG --> FAISS["FAISS Vector DB"]
    FAISS --> PolicyFile["data/policies.txt"]
    Tools --> LLM
```

## End-to-End Flow

1. A client sends a query or code sample to `POST /analyze`.
2. FastAPI logs the request and forwards the prompt to the LLM with tool definitions.
3. The LLM decides which tools to call based on the prompt and user input.
4. The backend executes the requested tools.
5. `get_policies` queries the FAISS-backed RAG service for the most relevant policies.
6. Tool outputs are appended to the conversation and sent back to the LLM.
7. The LLM returns strict JSON with `violations`, `vulnerabilities`, `risks`, `incident_matches`, and `recommendations`.

## How MCP Works

The MCP loop is implemented in [`app/llm.py`](/Users/umeshsaruk/pprojects/ai-dev-assistant-mcp/app/llm.py):

1. First model call is sent with tool definitions and layered prompts.
2. If the model emits `tool_calls`, the backend validates arguments and executes each tool.
3. Tool results are serialized into `tool` messages and appended to the chat history.
4. A second model call is made with `response_format={"type": "json_object"}`.
5. The JSON is validated against the Pydantic response schema before returning it to the client.

## The Engineering Loop

🧩 **STEP 1: Client → API**

```json
POST /analyze
{
  "query": "Check this code: S3 public = true"
}
```

🧩 **STEP 2: API → LLM (FIRST CALL)**

Your backend sends:

```json
{
  "messages": [
    {"role": "system", "content": "You are a security engineer"},
    {"role": "user", "content": "Check this code: S3 public = true"}
  ],
  "tools": [ ...tool definitions... ]
}
```

🧠 **STEP 3: LLM DECIDES TO CALL A TOOL**

Instead of answering directly, LLM responds:

```json
{
  "tool_calls": [
    {
      "name": "analyze_code",
      "arguments": {
        "code": "S3 public = true"
      }
    }
  ]
}
```

> [!IMPORTANT]
> **LLM does NOT execute the tool.** It only asks *you* to execute it.

🧩 **STEP 4: YOUR BACKEND EXECUTES TOOL**

Your code does: `result = analyze_code("S3 public = true")`

Returns:
```json
{
  "issues": ["S3 bucket is public"]
}
```

🧩 **STEP 5: SEND TOOL RESULT BACK TO LLM**

Now your backend sends again:

```json
[
  {"role": "user", "content": "Check this code..."},
  {"role": "assistant", "tool_calls": [...]},
  {
    "role": "tool",
    "tool_name": "analyze_code",
    "content": "{ 'issues': ['S3 bucket is public'] }"
  }
]
```

🧠 **STEP 6: LLM FINAL RESPONSE**

Now LLM responds:

> The code has a security issue:
> - S3 bucket is publicly accessible
>
> **Recommendation:**
> - Set `public = false`

## Repository Layout

```text
app/
  api/
    deps.py
    routes.py
  core/
    config.py
    exceptions.py
    logging.py
  engines/
    llm_client.py
    rag_engine.py
  models/
    analysis.py
  main.py
  tools.py
data/
  policies.txt
scripts/
  ingest.py
Dockerfile
docker-compose.yml
requirements.txt
README.md
```

## Tech Stack

- Python 3.10+
- FastAPI
- OpenAI API
- FAISS
- Pydantic and pydantic-settings
- python-dotenv
- LangChain community integrations for embeddings and FAISS persistence

## Trade-offs

- RAG vs MCP: RAG is best for retrieving policy text that changes over time without code changes. MCP-style tools are better for deterministic checks such as hardcoded secret detection or config anti-patterns.
- Deterministic vs dynamic: Tooling gives predictable findings for known patterns, while the LLM provides flexible synthesis across code, policies, and incidents. The trade-off is added orchestration complexity and dependence on prompt/tool quality.

## Future Improvements

- Add Redis caching for repeated retrievals and repeated analysis prompts.
- Move scanning and embedding work to async workers for higher throughput.
- Integrate with GitHub pull requests and CI pipelines.
- Replace heuristic security tools with Semgrep, Bandit, or provider-specific scanners.
- Add authenticated policy and incident backends instead of local mock data.

## Ready-to-Run

### Local setup

```bash
cp .env.example .env
```

Populate `.env` with a valid `OPENAI_API_KEY`.

Install dependencies:

```bash
pip install -r requirements.txt
```

Ingest policies into FAISS:

```bash
python scripts/ingest.py
```

Run the API:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Docker

Build and ingest:

```bash
docker compose up --build ingest
```

Start the API:

```bash
docker compose up --build api
```

## Sample API Requests

Analyze code:

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "query": "@app.get(\"/admin\")\nasync def admin():\n    return {\"bind\": \"0.0.0.0\", \"password\": \"supersecret123\"}",
    "context": {
      "repository": "payments-service",
      "environment": "production"
    }
  }'
```

Analyze a policy question:

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Can an internal API expose a public endpoint temporarily for testing if auth is added?"
  }'
```
