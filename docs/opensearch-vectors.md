# OpenSearch Serverless Vectors (AOSS)

Terraform: `infra/terraform/aws/opensearch_serverless.tf` creates:
- Encryption and network policies
- Data access policy (wide open by default for dev - tighten for prod)
- Vector collection named `<project>-vectors`

After `terraform apply`, set:
- Agents chart values: `env.VECTOR_BACKEND=opensearch`
- `env.OPENSEARCH_HOST` to the `aoss_collection_endpoint` output

Agents will auto-create an index named by `VECTOR_COLLECTION` (default `aiint-default`) with knn_vector mapping.
