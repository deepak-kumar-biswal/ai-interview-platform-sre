# Secrets Management (AWS External Secrets)

- **External Secrets Operator** recommended for syncing AWS Secrets Manager into K8s secrets.
- Use `infra/k8s/dev/clustersecretstore.yaml` to define AWS as the secret backend (OIDC auth).
- Example `infra/k8s/dev/external-secrets.yaml` fetches DB password from `aiint/dev/db` secret.
- Preferred over `secrets.yaml` checked into git.

## Setup
1. Install [External Secrets Operator](https://external-secrets.io).
2. Apply `clustersecretstore.yaml` to point at AWS Secrets Manager.
3. Add secrets in AWS (e.g., `aiint/dev/db` with key `POSTGRES_PASSWORD`).
4. Apply external secret manifests in each namespace.
