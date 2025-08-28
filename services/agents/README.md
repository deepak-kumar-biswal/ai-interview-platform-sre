# Agents Service (Bedrock + Vector Memory)

Endpoints:
- POST /v1/memory/upsert  - upsert texts into Qdrant with Titan embeddings
- POST /v1/memory/search  - similarity search
- POST /v1/agent/next     - retrieve-augmented prompt to Bedrock (Claude 3.5 Sonnet)

Env:
- AWS_REGION (default us-east-1)
- BEDROCK_MODEL (default Sonnet v3.5)
- EMBED_MODEL (default Titan Text Embeddings v2)
- VECTOR_HOST, VECTOR_PORT, VECTOR_COLLECTION

Dev ingestion:
```
pip install -r requirements.txt
python ingest_from_yaml.py
# loads content/banks/*.yml into namespace NAMESPACE (default 'sre-basics')
```
