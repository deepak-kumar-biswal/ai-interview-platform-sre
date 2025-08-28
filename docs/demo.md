# Demo Instructions (Agent Mode + UI + Monitoring)

## Local demo (no AWS creds required)
```bash
# 1) Start stack (DEMO_MODE on agents)
docker compose up --build

# 2) Load content
cd services/agents
pip install -r requirements.txt
python ingest_from_yaml.py
python ingest_companies.py

# 3) Try the API
python ../../demo/run_demo.py

# 4) Try the web UI
cd ../../frontend/web
npm install
npm run dev
# Open http://localhost:5173 and click "Ask Agent"
```

## EKS demo
- Deploy via Helmfile, set Cognito + ACM, then browse the ALB hostname.
- Install kube-prometheus-stack to get Grafana and watch metrics for gateway/assessment/realtime/agents.
