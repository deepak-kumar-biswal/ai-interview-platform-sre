# Dev K8s Manifests (AWS/EKS + ALB + Cognito)

## Prereqs
- EKS cluster and OIDC enabled (Terraform in `infra/terraform/aws`)
- AWS Load Balancer Controller installed (Terraform target creates it)
- ACM cert in region for the hostname (e.g., `api.dev.example.com`)
- Cognito User Pool + App Client + Domain (replace placeholders in `ingress.yaml`)

## Apply
```bash
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f secrets.example.yaml   # or wire to AWS Secrets Manager/External Secrets
kubectl apply -f gateway.yaml
kubectl apply -f assessment.yaml
kubectl apply -f realtime.yaml
kubectl apply -f ingress.yaml
```

Update images in the Deployment files to your ECR URLs (CI pushes them on merge to main).
