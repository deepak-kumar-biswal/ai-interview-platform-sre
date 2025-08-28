"""Load YAML question banks into vector memory namespaces via the Agents service."""
import os, glob, yaml, requests

VECTOR_HOST = os.getenv("VECTOR_HOST", "localhost")
AGENTS_PORT = int(os.getenv("AGENTS_PORT", "8083"))
NAMESPACE = os.getenv("NAMESPACE", "sre-basics")

def main():
    items = []
    for path in glob.glob("../../content/banks/*.yml"):
        with open(path, "r", encoding="utf-8") as f:
            docs = yaml.safe_load(f)
            for i, row in enumerate(docs):
                items.append({
                    "id": f"{os.path.basename(path)}-{i}",
                    "text": row.get("text",""),
                    "metadata": {"source": os.path.basename(path)}
                })
    payload = {"namespace": NAMESPACE, "items": items}
    r = requests.post(f"http://{VECTOR_HOST}:{AGENTS_PORT}/v1/memory/upsert", json=payload)
    print(r.status_code, r.text)

if __name__ == "__main__":
    main()
