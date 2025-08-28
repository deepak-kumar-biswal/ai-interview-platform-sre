# AWS-First Architecture

## Services Mapping
- **Compute**: EKS (services), Fargate profiles for system jobs, Lambda for glue tasks
- **LLM & AI**: Amazon Bedrock (Claude, Llama, etc.), Amazon Transcribe (STT), Amazon Polly (TTS)
- **Data**: RDS Postgres (Aurora optional), ElastiCache Redis, OpenSearch (vector) or Qdrant on EKS
- **Storage**: S3 (artifacts, transcripts, reports), ECR (images)
- **Networking/Security**: VPC + subnets, NAT GW, WAF + CloudFront, ALB/NLB ingress to EKS
- **Identity**: Cognito (AuthN), AWS IAM Identity Center (enterprise), OIDC for GitHub Actions
- **Events**: EventBridge (async orchestration), Kinesis (realtime streams - later), Step Functions (workflows)
- **Observability**: CloudWatch (logs/metrics), X-Ray (traces), GuardDuty/Inspector (sec), CloudTrail (audit)

## Mermaid Diagram
```mermaid
graph LR
  subgraph Client
    Web[React SPA]
    Mobile[React Native]
  end

  subgraph Edge
    CF[CloudFront + WAF]
  end

  subgraph VPC
    EKS[EKS Cluster + Ingress]
    RDS[(RDS Postgres)]
    REDIS[(ElastiCache Redis)]
    OS[(OpenSearch / Qdrant)]
  end

  S3[S3 Buckets]:::store
  ECR[ECR]:::store
  BR[Amazon Bedrock]
  TR[Amazon Transcribe]
  PL[Amazon Polly]
  EVB[EventBridge]
  CW[CloudWatch/X-Ray]

  Web --> CF --> EKS
  Mobile --> CF
  EKS --> RDS
  EKS --> REDIS
  EKS --> OS
  EKS --> BR
  EKS --> TR
  EKS --> PL
  EKS --> EVB
  EKS --> S3
  EKS --> CW
  ECR --> EKS

  classDef store fill:#eef,stroke:#88f,stroke-width:1px;
```
