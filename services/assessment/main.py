from fastapi import FastAPI
from pydantic import BaseModel
from typing import List

app = FastAPI(title="Assessment API", version="0.1.0")

class Utterance(BaseModel):
    text: str
    latency_ms: int | None = None

class AssessmentInput(BaseModel):
    role: str
    company_style: str | None = None
    utterances: List[Utterance] = []

class AssessmentOutput(BaseModel):
    technical: float
    communication: float
    problem_solving: float
    confidence: float

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/v1/assess", response_model=AssessmentOutput)
def assess(payload: AssessmentInput):
    # Stub: trivial scoring to unblock frontend end-to-end
    base = 0.6 if payload.role.lower().startswith("sre") else 0.5
    return {
        "technical": base + 0.1,
        "communication": base,
        "problem_solving": base + 0.05,
        "confidence": base - 0.05
    }


from fastapi import Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

REQ_COUNTER = Counter("app_requests_total", "Total HTTP requests", ["service", "path", "method"])
LATENCY = Histogram("app_request_latency_seconds", "Request latency", ["service", "path"])

@app.middleware("http")
async def metrics_middleware(request, call_next):
    import time
    start = time.time()
    response = await call_next(request)
    REQ_COUNTER.labels(service="assessment", path=request.url.path, method=request.method).inc()
    LATENCY.labels(service="assessment", path=request.url.path).observe(time.time()-start)
    return response

@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
