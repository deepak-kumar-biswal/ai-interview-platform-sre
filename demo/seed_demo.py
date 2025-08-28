#!/usr/bin/env python3
"""Seed-Round Demo Runner

Usage:
  python seed_demo.py --base-url http://localhost:8080 --role SRE --level senior --namespace sre-basics --steps 3
  python seed_demo.py --dry-run --steps 3

Description:
- Drives a short interview loop via the Gateway `/v1/agent/next` (proxied to the Agents service).
- Collects Q&A context and produces an HTML + JSON report for investors.
- Works with the local Docker demo (Agents in DEMO_MODE=1) or in `--dry-run` mode with mock outputs.
"""
import argparse, json, time, os, sys, random, datetime
from pathlib import Path

try:
    import requests
except Exception:
    print("Please `pip install requests`")
    sys.exit(1)

USER_MESSAGES = [
    "We need a 5x traffic scale plan while keeping p95 under 200ms.",
    "I would shard by tenant and introduce regional failover.",
    "We should implement retries with jitter and circuit breakers at the edge.",
    "For observability, I'd standardize traces and RED metrics across services."
]

def call_agent(base, payload, dry_run=False):
    if dry_run:
        q = "How would you design rate limiting for a multi-tenant API?"
        r = "Tests scaling, isolation, and SRE fundamentals."
        used = [
            {"text": "SLO first; use error budgets to guide release decisions.", "_score": 0.88},
            {"text": "Multi-AZ baseline; multi-Region for critical workloads.", "_score": 0.84}
        ]
        return {"question": q, "rationale": r, "used_context": used}

    url = f"{base}/v1/agent/next"
    resp = requests.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()

def generate_report(sessions, params, out_html, out_json):
    now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"generated_at": now, "params": params, "sessions": sessions}, f, indent=2)

    css = (
        "body{font-family:Inter,Arial,sans-serif;margin:24px;color:#111}"
        ".hdr{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px}"
        "h1{margin:0;font-size:20px}"
        ".meta{opacity:.7;font-size:12px}"
        ".card{border:1px solid #e5e7eb;border-radius:12px;padding:16px;margin:12px 0;box-shadow:0 1px 3px rgba(0,0,0,.05)}"
        ".q{font-weight:600;margin-bottom:6px}"
        ".r{opacity:.85}"
        ".ctx{background:#f9fafb;border-radius:8px;padding:8px;margin-top:8px}"
        ".pill{display:inline-block;background:#eef2ff;color:#3730a3;padding:2px 8px;border-radius:999px;font-size:12px;margin-right:6px}"
    )
    html = [f"<html><head><meta charset='utf-8'><title>Seed Demo Report</title><style>{css}</style></head><body>"]
    html.append("<div class='hdr'><h1>AI Interview Platform — Seed Demo</h1>")
    html.append(f"<div class='meta'>Generated {now}</div></div>")
    html.append("<div class='card'>")
    html.append("<div class='q'>Demo Parameters</div>")
    html.append("<div class='r'>")
    for k,v in params.items():
        html.append(f"<span class='pill'>{k}: {v}</span>")
    html.append("</div></div>")

    for i, s in enumerate(sessions, 1):
        html.append("<div class='card'>")
        html.append(f"<div class='q'>Turn {i}</div>")
        html.append(f"<div class='r'><strong>Candidate:</strong> {s['user_message']}</div>")
        html.append(f"<div class='r'><strong>Agent Question:</strong> {s['question']}</div>")
        html.append(f"<div class='r'><strong>Rationale:</strong> {s['rationale']}</div>")
        if s.get('used_context'):
            html.append("<div class='ctx'><strong>Used Context</strong><ul>")
            for c in s['used_context']:
                html.append(f"<li>{c.get('text','')} <span class='meta'>(score={c.get('_score','')})</span></li>")
            html.append("</ul></div>")
        html.append("</div>")

    html.append("</body></html>")
    Path(out_html).write_text("\n".join(html), encoding="utf-8")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost:8080")
    ap.add_argument("--role", default="SRE")
    ap.add_argument("--level", default="senior")
    ap.add_argument("--namespace", default="sre-basics")
    ap.add_argument("--company-style", default="Google SRE")
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--steps", type=int, default=3)
    ap.add_argument("--orchestrator", default="langgraph", choices=["langgraph","single"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out-dir", default="./out")
    args = ap.parse_args()

    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    params = {
        "role": args.role, "level": args.level, "namespace": args.namespace,
        "company_style": args.company_style, "top_k": args.top_k,
        "orchestrator": args.orchestrator, "base_url": args.base_url, "dry_run": args.dry_run
    }

    sessions = []
    for i in range(args.steps):
        user_message = USER_MESSAGES[i % len(USER_MESSAGES)]
        payload = {
            "role": args.role,
            "level": args.level,
            "user_message": user_message,
            "company_style": args.company_style,
            "namespace": args.namespace,
            "top_k": args.top_k,
            "orchestrator": args.orchestrator
        }
        res = call_agent(args.base_url, payload, args.dry_run)
        sessions.append({
            "user_message": user_message,
            "question": res.get("question",""),
            "rationale": res.get("rationale",""),
            "used_context": res.get("used_context", [])
        })
        time.sleep(0.2)

    ts = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    out_html = Path(args.out_dir)/f"seed-demo-report-{ts}.html"
    out_json = Path(args.out_dir)/f"seed-demo-report-{ts}.json"
    generate_report(sessions, params, str(out_html), str(out_json))
    print("Wrote:", out_html)
    print("Wrote:", out_json)

if __name__ == "__main__":
    main()
