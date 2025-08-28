import os, json, time
from typing import List, Dict, Any

VECTOR_BACKEND = os.getenv("VECTOR_BACKEND", "qdrant")  # qdrant | opensearch
OPENSEARCH_HOST = os.getenv("OPENSEARCH_HOST")  # e.g., https://xxxxx.us-east-1.aoss.amazonaws.com

# Qdrant client (lazy import)
def _qdrant_client():
    from qdrant_client import QdrantClient
    host = os.getenv("VECTOR_HOST","vector")
    port = int(os.getenv("VECTOR_PORT","6333"))
    return QdrantClient(host=host, port=port)

def _ensure_qdrant_collection(qc, name, dim):
    from qdrant_client.http import models as qmodels
    try:
        qc.get_collection(name)
    except Exception:
        qc.recreate_collection(collection_name=name, vectors_config=qmodels.VectorParams(size=dim, distance=qmodels.Distance.COSINE))

def qdrant_upsert(collection: str, vecs: List[List[float]], texts: List[str], namespace: str, metadatas: List[Dict[str,Any]]):
    from qdrant_client.http import models as qmodels
    qc = _qdrant_client()
    _ensure_qdrant_collection(qc, collection, len(vecs[0]))
    pts = []
    for i, v in enumerate(vecs):
        pid = f"{int(time.time()*1000)}-{i}"
        payload = dict(metadatas[i])
        payload["text"] = texts[i]
        payload["namespace"] = namespace
        pts.append(qmodels.PointStruct(id=pid, vector=v, payload=payload))
    qc.upsert(collection, points=pts)
    return [p.id for p in pts]

def qdrant_search(collection: str, vec: List[float], namespace: str, k: int):
    from qdrant_client.http import models as qmodels
    qc = _qdrant_client()
    _ensure_qdrant_collection(qc, collection, len(vec))
    flt = qmodels.Filter(must=[qmodels.FieldCondition(key="namespace", match=qmodels.MatchValue(value=namespace))])
    hits = qc.search(collection_name=collection, query_vector=vec, limit=k, query_filter=flt)
    out = []
    for h in hits:
        md = h.payload or {}
        md["_score"] = h.score
        md["_id"] = h.id
        out.append(md)
    return out

# OpenSearch Serverless
def _aoss_client():
    from opensearchpy import OpenSearch, RequestsHttpConnection
    from requests_aws4auth import AWS4Auth
    import boto3
    host = OPENSEARCH_HOST
    if not host:
        raise RuntimeError("OPENSEARCH_HOST not set")
    region = os.getenv("AWS_REGION","us-east-1")
    creds = boto3.Session().get_credentials().get_frozen_credentials()
    awsauth = AWS4Auth(creds.access_key, creds.secret_key, region, "aoss", session_token=creds.token)
    return OpenSearch(
        hosts=[{"host": host.replace("https://",""), "port": 443}],
        http_auth=awsauth,
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection
    )

def _ensure_aoss_index(client, index: str, dim: int):
    if client.indices.exists(index=index):
        return
    body = {
        "settings": {
            "index": {
                "knn": True,
                "knn.space_type": "cosinesimil"
            }
        },
        "mappings": {
            "properties": {
                "vector": {"type": "knn_vector", "dimension": dim},
                "namespace": {"type": "keyword"},
                "text": {"type": "text"},
                "meta": {"type": "object", "enabled": True}
            }
        }
    }
    client.indices.create(index=index, body=body)

def aoss_upsert(index: str, vecs: List[List[float]], texts: List[str], namespace: str, metadatas: List[Dict[str,Any]]):
    client = _aoss_client()
    _ensure_aoss_index(client, index, len(vecs[0]))
    actions = []
    for i, v in enumerate(vecs):
        doc = {"vector": v, "namespace": namespace, "text": texts[i], "meta": metadatas[i]}
        actions.append({"index": {"_index": index}})
        actions.append(doc)
    # bulk
    payload = "\n".join([json.dumps(a) for a in actions]) + "\n"
    resp = client.transport.perform_request("POST", "/_bulk", body=payload, headers={"Content-Type":"application/x-ndjson"})
    return {"result": "ok", "items": len(vecs)}

def aoss_search(index: str, vec: List[float], namespace: str, k: int):
    client = _aoss_client()
    body = {
        "size": k,
        "query": {
            "bool": {
                "filter": [{"term": {"namespace": namespace}}],
                "must": [{
                    "knn": {
                        "vector": {
                            "vector": vec,
                            "k": k
                        }
                    }
                }]
            }
        }
    }
    res = client.search(index=index, body=body)
    out = []
    for hit in res.get("hits",{}).get("hits",[]):
        src = hit.get("_source",{})
        src["_score"] = hit.get("_score")
        src["_id"] = hit.get("_id")
        out.append(src)
    return out

def upsert(collection_or_index: str, vecs: List[List[float]], texts: List[str], namespace: str, metadatas: List[Dict[str,Any]]):
    if VECTOR_BACKEND == "opensearch":
        return aoss_upsert(collection_or_index, vecs, texts, namespace, metadatas)
    return qdrant_upsert(collection_or_index, vecs, texts, namespace, metadatas)

def search(collection_or_index: str, vec: List[float], namespace: str, k: int):
    if VECTOR_BACKEND == "opensearch":
        return aoss_search(collection_or_index, vec, namespace, k)
    return qdrant_search(collection_or_index, vec, namespace, k)
