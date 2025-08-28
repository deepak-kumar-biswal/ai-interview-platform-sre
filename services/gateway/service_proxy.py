import os, httpx

AGENTS_URL = os.getenv("AGENTS_URL", "http://agents:8083")

async def call_agents_next(payload: dict) -> dict:
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(f"{AGENTS_URL}/v1/agent/next", json=payload)
        r.raise_for_status()
        return r.json()
