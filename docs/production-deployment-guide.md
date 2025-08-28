# Production Deployment Guide - AI Interview Platform

## Overview

This guide provides comprehensive instructions for deploying the AI Interview Platform to a production AWS environment with enterprise-grade security, monitoring, and scalability.

## Prerequisites

### Required Tools
- **AWS CLI** v2.x with configured credentials
- **kubectl** v1.28+
- **Helm** v3.12+
- **Terraform** v1.5+
- **Docker** v20.10+

### AWS Account Requirements
- AWS account with appropriate permissions
- Route 53 hosted zone (for custom domains)
- ACM certificate (for HTTPS)
- Cognito User Pool configured

### Required Environment Variables
```bash
# AWS Configuration
export AWS_REGION=us-east-1
export AWS_ACCOUNT_ID=123456789012

# Application Configuration  
export PROJECT_NAME=ai-interview-platform
export ENVIRONMENT=prod
export DOMAIN_NAME=app.aiinterview.com

# Database Configuration
export DB_USERNAME=aiint_user
export DB_NAME=aiint_prod

# Cognito Configuration
export COGNITO_USER_POOL_ID=us-east-1_ABC123DEF
export COGNITO_APP_CLIENT_ID=7example23416
```

## Infrastructure Deployment

### 1. Prepare Terraform Backend

```bash
# Create S3 bucket for Terraform state
aws s3api create-bucket --bucket ${PROJECT_NAME}-terraform-state-${AWS_ACCOUNT_ID}
aws s3api put-bucket-versioning --bucket ${PROJECT_NAME}-terraform-state-${AWS_ACCOUNT_ID} --versioning-configuration Status=Enabled
aws s3api put-bucket-encryption --bucket ${PROJECT_NAME}-terraform-state-${AWS_ACCOUNT_ID} --server-side-encryption-configuration '{
  "Rules": [{
    "ApplyServerSideEncryptionByDefault": {
      "SSEAlgorithm": "AES256"
    }
  }]
}'

# Create DynamoDB table for state locking
aws dynamodb create-table \
  --table-name ${PROJECT_NAME}-terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST
```

### 2. Configure Terraform Variables

Create `terraform/aws/terraform.tfvars`:

```hcl
# Project Configuration
project = "ai-interview-platform"
environment = "prod"
owner = "platform-team"
cost_center = "engineering"

# AWS Configuration
aws_region = "us-east-1"
terraform_state_bucket = "ai-interview-platform-terraform-state-123456789012"
terraform_lock_table = "ai-interview-platform-terraform-locks"

# Network Configuration
vpc_cidr = "10.0.0.0/16"

# EKS Configuration
eks_version = "1.28"
eks_public_access = false
node_instance_types = ["m6i.large", "m6i.xlarge"]
node_group_min_size = 3
node_group_max_size = 20
node_group_desired_size = 5

# Database Configuration
postgres_version = "15.4"
db_instance_class = "db.r6g.large"
db_allocated_storage = 500
db_max_allocated_storage = 2000
db_backup_retention = 7
db_username = "aiint_user"
db_name = "aiint_prod"

# Cache Configuration
redis_node_type = "cache.r6g.large"

# Application Configuration
service_names = ["gateway", "agents", "assessment", "realtime"]
kubernetes_namespace = "aiint"
log_retention_days = 30

# Security Configuration
kms_deletion_window = 30
```

### 3. Deploy Infrastructure

```bash
cd infra/terraform/aws

# Initialize Terraform
terraform init

# Plan deployment
terraform plan -var-file=terraform.tfvars

# Apply infrastructure
terraform apply -var-file=terraform.tfvars

# Get EKS cluster config
aws eks update-kubeconfig --region ${AWS_REGION} --name ai-interview-platform-prod-eks
```

## Application Deployment

### 1. Build and Push Container Images

```bash
# Login to ECR
aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com

# Build and push services
SERVICES=("gateway" "agents" "assessment" "realtime")

for service in "${SERVICES[@]}"; do
    echo "Building and pushing $service..."
    
    # Build image
    docker build -t ${PROJECT_NAME}-${ENVIRONMENT}/${service}:latest ./services/${service}
    
    # Tag for ECR
    docker tag ${PROJECT_NAME}-${ENVIRONMENT}/${service}:latest \
        ${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${PROJECT_NAME}-${ENVIRONMENT}/${service}:latest
    
    # Push to ECR
    docker push ${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${PROJECT_NAME}-${ENVIRONMENT}/${service}:latest
done
```

### 2. Configure Kubernetes Secrets

```bash
# Create namespace
kubectl create namespace aiint --dry-run=client -o yaml | kubectl apply -f -

# Create database secret
kubectl create secret generic db-credentials \
  --from-literal=username=${DB_USERNAME} \
  --from-literal=password=$(aws secretsmanager get-secret-value --secret-id ai-interview-platform-prod/db-credentials --query SecretString --output text | jq -r .password) \
  --from-literal=host=$(terraform output -raw db_endpoint) \
  --from-literal=port=5432 \
  --from-literal=database=${DB_NAME} \
  -n aiint

# Create AWS credentials for service accounts (using IRSA)
# This is handled automatically by Terraform for production

# Create application secrets
kubectl create secret generic app-secrets \
  --from-literal=cognito-user-pool-id=${COGNITO_USER_POOL_ID} \
  --from-literal=cognito-app-client-id=${COGNITO_APP_CLIENT_ID} \
  --from-literal=redis-endpoint=$(terraform output -raw redis_endpoint) \
  --from-literal=opensearch-endpoint=$(terraform output -raw opensearch_endpoint) \
  -n aiint
```

### 3. Deploy Using Helm

Update `helmfile.d/prod/helmfile.yaml`:

```yaml
repositories:
  - name: prometheus-community
    url: https://prometheus-community.github.io/helm-charts
  - name: grafana
    url: https://grafana.github.io/helm-charts
  - name: external-secrets
    url: https://charts.external-secrets.io

releases:
  # Core application services
  - name: gateway
    namespace: aiint
    chart: ../../charts/gateway
    values:
      - replicaCount: 3
      - image:
          repository: "{{ env "AWS_ACCOUNT_ID" }}.dkr.ecr.{{ env "AWS_REGION" }}.amazonaws.com/ai-interview-platform-prod/gateway"
          tag: latest
      - resources:
          requests:
            cpu: 500m
            memory: 512Mi
          limits:
            cpu: 1000m
            memory: 1Gi
      - autoscaling:
          enabled: true
          minReplicas: 3
          maxReplicas: 20
          targetCPUUtilizationPercentage: 70

  - name: agents
    namespace: aiint
    chart: ../../charts/agents
    values:
      - replicaCount: 5
      - image:
          repository: "{{ env "AWS_ACCOUNT_ID" }}.dkr.ecr.{{ env "AWS_REGION" }}.amazonaws.com/ai-interview-platform-prod/agents"
          tag: latest
      - resources:
          requests:
            cpu: 1000m
            memory: 1Gi
          limits:
            cpu: 2000m
            memory: 2Gi
      - autoscaling:
          enabled: true
          minReplicas: 5
          maxReplicas: 30

  - name: assessment
    namespace: aiint
    chart: ../../charts/assessment
    values:
      - replicaCount: 3
      - image:
          repository: "{{ env "AWS_ACCOUNT_ID" }}.dkr.ecr.{{ env "AWS_REGION" }}.amazonaws.com/ai-interview-platform-prod/assessment"
          tag: latest

  - name: realtime
    namespace: aiint
    chart: ../../charts/realtime
    values:
      - replicaCount: 3
      - image:
          repository: "{{ env "AWS_ACCOUNT_ID" }}.dkr.ecr.{{ env "AWS_REGION" }}.amazonaws.com/ai-interview-platform-prod/realtime"
          tag: latest

  # Monitoring stack
  - name: prometheus-stack
    namespace: monitoring
    chart: prometheus-community/kube-prometheus-stack
    values:
      - grafana:
          adminPassword: "{{ env "GRAFANA_ADMIN_PASSWORD" }}"
          persistence:
            enabled: true
            size: 20Gi
          service:
            type: LoadBalancer
            annotations:
              service.beta.kubernetes.io/aws-load-balancer-type: nlb
              service.beta.kubernetes.io/aws-load-balancer-internal: "true"
      - prometheus:
          prometheusSpec:
            retention: 30d
            storageSpec:
              volumeClaimTemplate:
                spec:
                  storageClassName: gp3
                  accessModes: ["ReadWriteOnce"]
                  resources:
                    requests:
                      storage: 100Gi

  # External Secrets Operator
  - name: external-secrets
    namespace: external-secrets-system
    chart: external-secrets/external-secrets
```

Deploy with Helmfile:

```bash
cd helmfile.d/prod

# Deploy all services
helmfile apply

# Verify deployment
kubectl get pods -n aiint
kubectl get svc -n aiint
```

## Post-Deployment Configuration

### 1. Database Migration

```bash
# Run database migrations
kubectl run db-migrate --rm -i --tty \
  --image=${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${PROJECT_NAME}-${ENVIRONMENT}/gateway:latest \
  --env="DATABASE_URL=postgresql://${DB_USERNAME}:${DB_PASSWORD}@$(terraform output -raw db_endpoint):5432/${DB_NAME}" \
  -- python -m alembic upgrade head
```

### 2. Load Initial Content

```bash
# Load SRE content banks
kubectl run content-loader --rm -i --tty \
  --image=${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${PROJECT_NAME}-${ENVIRONMENT}/agents:latest \
  --env-from=configmap/app-config \
  --env-from=secret/app-secrets \
  -- python load_content.py --namespace=sre-basics --file=/app/content/banks/sre_basics.yml
```

### 3. Configure Load Balancer and DNS

```bash
# Get ALB DNS name
ALB_DNS=$(kubectl get ingress -n aiint gateway-ingress -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')

# Create Route 53 record
aws route53 change-resource-record-sets --hosted-zone-id ${HOSTED_ZONE_ID} --change-batch '{
  "Changes": [{
    "Action": "UPSERT",
    "ResourceRecordSet": {
      "Name": "'${DOMAIN_NAME}'",
      "Type": "CNAME",
      "TTL": 300,
      "ResourceRecords": [{"Value": "'${ALB_DNS}'"}]
    }
  }]
}'
```

## Security Hardening

### 1. Network Policies

```yaml
# Deploy network policies
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: aiint
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-gateway-to-agents
  namespace: aiint
spec:
  podSelector:
    matchLabels:
      app: agents
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: gateway
    ports:
    - protocol: TCP
      port: 8083
```

### 2. Pod Security Standards

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: aiint
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

### 3. RBAC Configuration

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  namespace: aiint
  name: app-role
rules:
- apiGroups: [""]
  resources: ["secrets", "configmaps"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: app-rolebinding
  namespace: aiint
subjects:
- kind: ServiceAccount
  name: default
  namespace: aiint
roleRef:
  kind: Role
  name: app-role
  apiGroup: rbac.authorization.k8s.io
```

## Monitoring and Observability

### 1. CloudWatch Integration

```bash
# Deploy AWS Load Balancer Controller
helm repo add eks https://aws.github.io/eks-charts
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system \
  --set clusterName=ai-interview-platform-prod-eks \
  --set serviceAccount.create=false \
  --set serviceAccount.name=aws-load-balancer-controller

# Deploy CloudWatch Container Insights
curl -O https://raw.githubusercontent.com/aws-samples/amazon-cloudwatch-container-insights/latest/k8s-deployment-manifest-templates/deployment-mode/daemonset/container-insights-monitoring/quickstart/cwagent-fluentd-quickstart.yaml
sed -i 's/{{cluster_name}}/ai-interview-platform-prod-eks/g' cwagent-fluentd-quickstart.yaml
kubectl apply -f cwagent-fluentd-quickstart.yaml
```

### 2. Application Performance Monitoring

```yaml
# Deploy X-Ray DaemonSet
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: xray-daemon
  namespace: aiint
spec:
  selector:
    matchLabels:
      app: xray-daemon
  template:
    metadata:
      labels:
        app: xray-daemon
    spec:
      serviceAccountName: xray-daemon
      containers:
      - name: xray-daemon
        image: amazon/aws-xray-daemon:3.3.5
        command: ["/usr/bin/xray", "-o", "-b", "0.0.0.0:2000"]
        resources:
          limits:
            memory: 256Mi
          requests:
            cpu: 100m
            memory: 256Mi
        ports:
        - containerPort: 2000
          protocol: UDP
```

### 3. Custom Dashboards

Create Grafana dashboards for:
- Application metrics (response times, error rates)
- Infrastructure metrics (CPU, memory, network)
- Business metrics (interview sessions, user activity)
- SLI/SLO tracking

## Performance Optimization

### 1. Resource Limits and Requests

Ensure all pods have appropriate resource limits:

```yaml
resources:
  requests:
    cpu: 500m
    memory: 512Mi
  limits:
    cpu: 1000m
    memory: 1Gi
```

### 2. Horizontal Pod Autoscaling

Configure HPA for all services:

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: gateway-hpa
  namespace: aiint
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: gateway
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### 3. Database Connection Pooling

Configure connection pooling in application:

```yaml
env:
  - name: DATABASE_POOL_SIZE
    value: "20"
  - name: DATABASE_MAX_OVERFLOW
    value: "30"
  - name: DATABASE_POOL_TIMEOUT
    value: "30"
```

## Disaster Recovery

### 1. Database Backups

RDS automatic backups are configured via Terraform. For additional protection:

```bash
# Manual snapshot
aws rds create-db-snapshot \
  --db-instance-identifier ai-interview-platform-prod-postgres \
  --db-snapshot-identifier manual-snapshot-$(date +%Y%m%d-%H%M%S)

# Cross-region backup (for DR)
aws rds copy-db-snapshot \
  --source-db-snapshot-identifier arn:aws:rds:us-east-1:123456789012:snapshot:automated-snapshot \
  --target-db-snapshot-identifier dr-snapshot-$(date +%Y%m%d-%H%M%S) \
  --source-region us-east-1 \
  --region us-west-2
```

### 2. Application Data Backup

```bash
# Backup vector database
kubectl run vector-backup --rm -i --tty \
  --image=amazon/aws-cli:2.13.25 \
  --env-from=secret/app-secrets \
  -- aws s3 sync /vector-data s3://ai-interview-platform-backups/vector/$(date +%Y%m%d)
```

## Maintenance Procedures

### 1. Rolling Updates

```bash
# Update application image
helm upgrade gateway ./charts/gateway \
  --set image.tag=v1.2.0 \
  --namespace aiint

# Monitor rollout
kubectl rollout status deployment/gateway -n aiint
```

### 2. Database Maintenance

```bash
# Schedule maintenance window
aws rds modify-db-instance \
  --db-instance-identifier ai-interview-platform-prod-postgres \
  --preferred-maintenance-window sun:03:00-sun:04:00 \
  --apply-immediately
```

### 3. Security Updates

```bash
# Update EKS cluster
aws eks update-cluster-version \
  --name ai-interview-platform-prod-eks \
  --version 1.29

# Update node groups
aws eks update-nodegroup-version \
  --cluster-name ai-interview-platform-prod-eks \
  --nodegroup-name general
```

## Cost Optimization

### 1. Resource Right-sizing

- Monitor actual resource usage via CloudWatch
- Adjust HPA settings based on traffic patterns
- Use Spot instances for non-critical workloads

### 2. Storage Optimization

- Use gp3 volumes with appropriate IOPS
- Implement S3 lifecycle policies for logs
- Regular cleanup of old Docker images in ECR

### 3. Reserved Instances

For predictable workloads:
- Purchase RDS Reserved Instances
- Use EC2 Reserved Instances for EKS nodes
- Consider Savings Plans for broader coverage

## Troubleshooting

### Common Issues and Solutions

1. **Pod startup failures**
   ```bash
   kubectl describe pod <pod-name> -n aiint
   kubectl logs <pod-name> -n aiint
   ```

2. **Database connection issues**
   ```bash
   kubectl exec -it <pod-name> -n aiint -- nc -zv <db-host> 5432
   ```

3. **Load balancer issues**
   ```bash
   kubectl describe ingress -n aiint
   aws elbv2 describe-load-balancers
   ```

4. **Performance issues**
   ```bash
   kubectl top pods -n aiint
   kubectl top nodes
   ```

## Support and Maintenance

- Monitor CloudWatch alarms and Grafana dashboards
- Set up PagerDuty or similar for critical alerts
- Schedule regular security patching windows
- Review and update backup procedures monthly
- Conduct disaster recovery tests quarterly
