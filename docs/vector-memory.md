# Vector Memory + Agent Loop (AWS + Qdrant + Bedrock)

Embeddings: Amazon Titan Text Embeddings v2 (Bedrock)  
Vector DB: Qdrant on EKS (via Helm)  
Chat model: Claude 3.5 Sonnet (Bedrock)

Flow:
1. Ingest role/company content into namespaces (`/v1/memory/upsert`).
2. On candidate message, embed and search top-K context (`/v1/agent/next`).
3. Build a prompt with context + role/level/company style and ask the model for the next question.
4. Return `question`, `rationale`, and the context snippets used.

Note: Adjust `EMBED_MODEL` if your account exposes a different Titan embeddings model ID.
