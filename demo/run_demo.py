"""Simple demo script that exercises the agent loop locally in DEMO_MODE."""
import time, requests, sys

BASE = "http://localhost:8080"

def main():
    print("Checking gateway health...")
    print(requests.get(f"{BASE}/health").json())
    print("Calling agent next (langgraph, demo mode)...")
    payload = {
        "role":"SRE","level":"senior","user_message":"We need 5x traffic scale plan",
        "namespace":"sre-basics","top_k":5,"orchestrator":"langgraph"
    }
    r = requests.post(f"{BASE}/v1/agent/next", json=payload, timeout=30)
    print("Status:", r.status_code)
    print("Response:", r.json())

if __name__ == "__main__":
    main()
