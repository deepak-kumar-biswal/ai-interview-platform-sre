# External Secrets (AWS Secrets Manager → K8s)

## Provision operator & IRSA
Terraform in `infra/terraform/aws/external_secrets.tf` installs External Secrets Operator in the `external-secrets` namespace with IRSA allowing access to Secrets Manager.

## Create secrets in AWS Secrets Manager
Example: database password as a JSON secret.
```bash
aws secretsmanager create-secret   --name aiint/dev/postgres   --secret-string '{ "password": "ChangeMe_123!" }'
```

## ClusterSecretStore
Apply once (after Terraform):
```bash
kubectl apply -f infra/k8s/dev/external-secrets-store.yaml
```

## Service charts consume secrets
Each service chart creates an `ExternalSecret` (if enabled) that syncs to a local K8s Secret named `app-secrets`.
Edit `values.yaml` to map additional keys from Secrets Manager as needed.
