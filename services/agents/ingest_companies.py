"""Ingest company-style context YAMLs into vector memory namespaces."""
import os, glob, yaml, requests

AGENTS_HOST = os.getenv("AGENTS_HOST", "localhost")
AGENTS_PORT = int(os.getenv("AGENTS_PORT", "8083"))

MAPPINGS = {
  "company-google-sre": "../../content/companies/google_sre.yml",
  "company-aws-sre": "../../content/companies/aws_sre.yml",
  "company-microsoft-sre": "../../content/companies/microsoft_sre.yml",
}

def upsert(ns, items):
  url = f"http://{AGENTS_HOST}:{AGENTS_PORT}/v1/memory/upsert"
  r = requests.post(url, json={"namespace": ns, "items": items}, timeout=60)
  print(ns, r.status_code, r.text[:160])

def main():
  for ns, path in MAPPINGS.items():
    with open(path, "r", encoding="utf-8") as f:
      docs = yaml.safe_load(f) or []
    items = [{"id": f"{ns}-{i}", "text": row.get("text",""), "metadata":{"source": path}} for i, row in enumerate(docs)]
    upsert(ns, items)

if __name__ == "__main__":
  main()
