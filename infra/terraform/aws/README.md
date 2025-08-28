# AWS IaC (Terraform)

This is a **working skeleton** that creates:
- VPC (public/private subnets)
- EKS cluster (with OIDC/IAM for SA)
- RDS Postgres (dev-sized)
- ElastiCache Redis
- ECR repositories (gateway/assessment/realtime)

> Use `envs/dev` for a quick start. Review costs before applying.
