import os, json
from typing import List, Optional, Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import boto3
from vector_backends import upsert as vec_upsert, search as vec_search
from orchestrators.langgraph_orchestrator import OrchestratorLG

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
BEDROCK_MODEL = os.getenv("BEDROCK_MODEL", "anthropic.claude-3-5-sonnet-20240620-v1:0")
EMBED_MODEL = os.getenv("EMBED_MODEL", "amazon.titan-embed-text-v2:0")
COLLECTION = os.getenv("VECTOR_COLLECTION", "aiint-default")

DEMO_MODE = os.getenv("DEMO_MODE", "0") == "1"
app = FastAPI(title="Agents Service", version="0.3.0")

bedrock_rt = None if DEMO_MODE else boto3.client("bedrock-runtime", region_name=AWS_REGION)

class MemoryItem(BaseModel):
    id: Optional[str] = None
    text: str
    metadata: dict = Field(default_factory=dict)

class UpsertRequest(BaseModel):
    namespace: str = "global"
    items: List[MemoryItem]

class SearchRequest(BaseModel):
    namespace: str = "global"
    query: str
    top_k: int = 5

class AgentNextRequest(BaseModel):
    role: str
    level: str
    user_message: str
    company_style: Optional[str] = None
    namespace: str = "global"
    top_k: int = 6
    orchestrator: str = "single"  # single | langgraph

class AgentResponse(BaseModel):
    question: str
    rationale: str
    used_context: List[dict]


def embed_texts(texts: List[str]) -> List[List[float]]:
    if DEMO_MODE:
        # Deterministic pseudo-embeddings
        out = []
        for t in texts:
            import hashlib, math
            h = hashlib.sha256(t.encode()).digest()
            vec = [ (h[i] / 255.0) for i in range(128) ]  # fixed 128-d
            out.append(vec)
        return out
    
    body = json.dumps({"inputText": texts if len(texts) > 1 else texts[0]})
    res = bedrock_rt.invoke_model(modelId=EMBED_MODEL, body=body)
    payload = json.loads(res["body"].read())
    if isinstance(payload.get("embedding"), list) and isinstance(payload["embedding"][0], float):
        return [payload["embedding"]]
    if "embeddings" in payload:
        return [e["embedding"] for e in payload["embeddings"]]
    if "results" in payload:
        return [r["embedding"] for r in payload["results"]]
    raise RuntimeError(f"Unexpected embedding payload: keys={list(payload.keys())}")


def bedrock_chat(messages: List[dict]) -> str:
    if DEMO_MODE:
        # Return strict JSON with question/rationale derived from last user message
        last = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                last = m.get("content","")
                break
        return json.dumps({"question": "How would you design rate limiting for a multi-tenant API?", "rationale": "Tests scaling, isolation, and SRE fundamentals."})
    
    body = json.dumps({"anthropic_version":"bedrock-2023-05-31","max_tokens":512,"temperature":0.2,"messages":messages})
    res = bedrock_rt.invoke_model(modelId=BEDROCK_MODEL, body=body)
    data = json.loads(res["body"].read())
    if "content" in data and data["content"] and "text" in data["content"][0]:
        return data["content"][0]["text"]
    if "output" in data:
        return data["output"]
    return json.dumps(data)

def ensure_and_embed(texts: List[str]) -> List[List[float]]:
    return embed_texts(texts)

@app.post("/v1/memory/upsert")
def api_upsert(req: UpsertRequest):
    texts = [it.text for it in req.items]
    vecs = ensure_and_embed(texts)
    metas = [it.metadata for it in req.items]
    ids = vec_upsert(COLLECTION, vecs, texts, req.namespace, metas)
    return {"upserted": ids}

@app.post("/v1/memory/search")
def api_search(req: SearchRequest):
    vec = embed_texts([req.query])[0]
    return {"results": vec_search(COLLECTION, vec, req.namespace, req.top_k)}

@app.post("/v1/agent/next", response_model=AgentResponse)
def api_agent_next(req: AgentNextRequest):
    def retrieve_ctx(ns, q, k):
        vec = embed_texts([q])[0]
        return vec_search(COLLECTION, vec, ns, k)
    if req.orchestrator == "langgraph":
        lg = OrchestratorLG(bedrock_chat, retrieve_ctx)
        result = lg.run(req.role, req.level, req.user_message, req.company_style, req.namespace, req.top_k)
        return result
    # single-step
    ctx = retrieve_ctx(req.namespace, req.user_message, req.top_k)
    ctx_texts = [f"- {c.get('text','')}" for c in ctx]
    system = f"You are a senior interviewer for {req.role} ({req.level})."
    if req.company_style:
        system += f" Adopt {req.company_style} interview style."
    user = f"Context (top {req.top_k}):\n\n" + "\n".join(ctx_texts) + f"\n\nCandidate said: {req.user_message}\nRespond with 'question:' and 'rationale:'."
    text = bedrock_chat([{"role":"system","content":system},{"role":"user","content":user}])
    try:
        data = json.loads(text)
        q = data.get("question", q)
        r = data.get("rationale", r)
    except Exception:
        pass
    lower = text.lower()
    q, r = text, "Adaptive follow-up."
    if "question:" in lower:
        q = text[lower.find("question:")+len("question:"):].splitlines()[0].strip()
    if "rationale:" in lower:
        r = text[lower.find("rationale:")+len("rationale:"):].splitlines()[0].strip()
    return {"question": q, "rationale": r, "used_context": ctx}


from fastapi import Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

REQ_COUNTER = Counter("app_requests_total", "Total HTTP requests", ["service", "path", "method"])
LATENCY = Histogram("app_request_latency_seconds", "Request latency", ["service", "path"])

@app.middleware("http")
async def metrics_middleware(request, call_next):
    import time
    start = time.time()
    response = await call_next(request)
    REQ_COUNTER.labels(service="agents", path=request.url.path, method=request.method).inc()
    LATENCY.labels(service="agents", path=request.url.path).observe(time.time()-start)
    return response

@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
