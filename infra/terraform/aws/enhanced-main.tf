# Enhanced Terraform Configuration for AI Interview Platform
# This configuration provides production-ready infrastructure with security,
# monitoring, and scalability best practices

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.23"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.11"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.1"
    }
  }

  backend "s3" {
    # Configure remote state
    bucket         = var.terraform_state_bucket
    key            = "ai-interview-platform/terraform.tfstate"
    region         = var.aws_region
    encrypt        = true
    dynamodb_table = var.terraform_lock_table
  }
}

# Local values for consistent naming
locals {
  name        = "${var.project}-${var.environment}"
  common_tags = {
    Project     = var.project
    Environment = var.environment
    ManagedBy   = "Terraform"
    Owner       = var.owner
    CostCenter  = var.cost_center
  }
}

# Data sources
data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

# Random password for database
resource "random_password" "db_password" {
  length  = 32
  special = true
}

# KMS key for encryption
resource "aws_kms_key" "main" {
  description             = "KMS key for ${local.name}"
  deletion_window_in_days = var.kms_deletion_window
  enable_key_rotation     = true

  tags = local.common_tags
}

resource "aws_kms_alias" "main" {
  name          = "alias/${local.name}"
  target_key_id = aws_kms_key.main.key_id
}

# Enhanced VPC with additional subnets
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.8"

  name = "${local.name}-vpc"
  cidr = var.vpc_cidr

  azs              = data.aws_availability_zones.available.names[0:3]
  private_subnets  = [for i, az in data.aws_availability_zones.available.names[0:3] : cidrsubnet(var.vpc_cidr, 4, i)]
  public_subnets   = [for i, az in data.aws_availability_zones.available.names[0:3] : cidrsubnet(var.vpc_cidr, 8, i + 48)]
  database_subnets = [for i, az in data.aws_availability_zones.available.names[0:3] : cidrsubnet(var.vpc_cidr, 8, i + 60)]

  enable_dns_hostnames = true
  enable_dns_support   = true
  enable_nat_gateway   = true
  single_nat_gateway   = var.environment == "dev" ? true : false
  enable_vpn_gateway   = false

  # VPC Flow Logs
  enable_flow_log                      = true
  create_flow_log_cloudwatch_log_group = true
  create_flow_log_cloudwatch_iam_role  = true
  flow_log_destination_type            = "cloud-watch-logs"

  # Database subnet group
  create_database_subnet_group = true

  tags = local.common_tags

  public_subnet_tags = {
    Type                     = "public"
    "kubernetes.io/role/elb" = "1"
  }

  private_subnet_tags = {
    Type                              = "private"
    "kubernetes.io/role/internal-elb" = "1"
  }

  database_subnet_tags = {
    Type = "database"
  }
}

# Security Groups
resource "aws_security_group" "eks_additional" {
  name_prefix = "${local.name}-eks-additional"
  vpc_id      = module.vpc.vpc_id
  description = "Additional security group for EKS cluster"

  ingress {
    description = "Allow HTTPS from VPC"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [module.vpc.vpc_cidr_block]
  }

  egress {
    description = "All outbound traffic"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${local.name}-eks-additional-sg"
  })
}

# Enhanced EKS cluster
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.24"

  cluster_name                   = "${local.name}-eks"
  cluster_version                = var.eks_version
  cluster_endpoint_private_access = true
  cluster_endpoint_public_access  = var.eks_public_access

  # Enhanced logging
  cluster_enabled_log_types = ["api", "audit", "authenticator", "controllerManager", "scheduler"]

  vpc_id                          = module.vpc.vpc_id
  subnet_ids                      = module.vpc.private_subnets
  cluster_additional_security_group_ids = [aws_security_group.eks_additional.id]

  # OIDC Identity provider
  enable_irsa = true

  # Cluster encryption
  cluster_encryption_config = {
    provider_key_arn = aws_kms_key.main.arn
    resources        = ["secrets"]
  }

  # Node groups with different instance types
  eks_managed_node_groups = {
    # General purpose nodes
    general = {
      name           = "general"
      instance_types = var.node_instance_types
      
      min_size     = var.node_group_min_size
      max_size     = var.node_group_max_size
      desired_size = var.node_group_desired_size

      # Launch template configuration
      create_launch_template = true
      launch_template_name   = "${local.name}-general"
      
      disk_size = 100
      disk_type = "gp3"
      disk_encrypted = true
      disk_kms_key_id = aws_kms_key.main.arn

      # Taints and labels
      k8s_labels = {
        NodeType = "general"
        Environment = var.environment
      }

      update_config = {
        max_unavailable_percentage = 33
      }

      # User data for additional configurations
      pre_bootstrap_user_data = <<-EOD
        #!/bin/bash
        yum update -y
        # Install additional monitoring agents if needed
      EOD
    }

    # System/monitoring nodes (if needed)
    system = {
      name           = "system"
      instance_types = ["t3.medium"]
      
      min_size     = 1
      max_size     = 3
      desired_size = 2

      disk_size = 50
      disk_type = "gp3"
      disk_encrypted = true
      disk_kms_key_id = aws_kms_key.main.arn

      k8s_labels = {
        NodeType = "system"
        Environment = var.environment
      }

      taints = [{
        key    = "CriticalAddonsOnly"
        value  = "true"
        effect = "NO_SCHEDULE"
      }]
    }
  }

  # AWS Load Balancer Controller
  node_security_group_additional_rules = {
    ingress_self_all = {
      description = "Node to node all ports/protocols"
      protocol    = "-1"
      from_port   = 0
      to_port     = 0
      type        = "ingress"
      self        = true
    }
    
    ingress_cluster_to_node_all_traffic = {
      description                   = "Cluster API to Nodegroup all traffic"
      protocol                      = "-1"
      from_port                     = 0
      to_port                       = 0
      type                          = "ingress"
      source_cluster_security_group = true
    }
  }

  enable_cluster_creator_admin_permissions = true

  tags = local.common_tags
}

# Enhanced RDS with Multi-AZ and encryption
module "db" {
  source  = "terraform-aws-modules/rds/aws"
  version = "~> 6.6"

  identifier = "${local.name}-postgres"

  engine               = "postgres"
  engine_version       = var.postgres_version
  family               = "postgres15"
  major_engine_version = "15"
  instance_class       = var.db_instance_class

  allocated_storage     = var.db_allocated_storage
  max_allocated_storage = var.db_max_allocated_storage
  storage_encrypted     = true
  kms_key_id           = aws_kms_key.main.arn

  db_name  = var.db_name
  username = var.db_username
  password = random_password.db_password.result
  port     = 5432

  # High availability
  multi_az               = var.environment != "dev"
  backup_retention_period = var.db_backup_retention
  backup_window          = "03:00-04:00"
  maintenance_window     = "Sun:04:00-Sun:05:00"

  # Enhanced monitoring
  monitoring_interval = 60
  monitoring_role_name = "${local.name}-rds-monitoring-role"
  create_monitoring_role = true
  
  performance_insights_enabled = true
  performance_insights_kms_key_id = aws_kms_key.main.arn

  # Network
  db_subnet_group_name   = module.vpc.database_subnet_group
  vpc_security_group_ids = [aws_security_group.database.id]

  # Deletion protection
  deletion_protection = var.environment == "prod"
  skip_final_snapshot = var.environment == "dev"
  final_snapshot_identifier = var.environment != "dev" ? "${local.name}-final-snapshot-${formatdate("YYYY-MM-DD-hhmm", timestamp())}" : null

  tags = local.common_tags
}

# Database security group
resource "aws_security_group" "database" {
  name        = "${local.name}-database"
  description = "Security group for database"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description     = "PostgreSQL from EKS"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [module.eks.cluster_security_group_id, module.eks.node_security_group_id]
  }

  tags = merge(local.common_tags, {
    Name = "${local.name}-database-sg"
  })
}

# ElastiCache Redis cluster
resource "aws_elasticache_subnet_group" "redis" {
  name       = "${local.name}-redis"
  subnet_ids = module.vpc.private_subnets
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id         = "${local.name}-redis"
  description                  = "Redis cluster for ${local.name}"
  
  node_type                    = var.redis_node_type
  port                         = 6379
  parameter_group_name         = "default.redis7"
  
  num_cache_clusters           = var.environment == "dev" ? 1 : 2
  automatic_failover_enabled   = var.environment != "dev"
  multi_az_enabled            = var.environment != "dev"
  
  subnet_group_name           = aws_elasticache_subnet_group.redis.name
  security_group_ids          = [aws_security_group.redis.id]
  
  # Encryption
  at_rest_encryption_enabled  = true
  transit_encryption_enabled  = true
  kms_key_id                 = aws_kms_key.main.arn
  
  # Backup
  snapshot_retention_limit    = var.environment == "dev" ? 1 : 7
  snapshot_window            = "03:00-05:00"
  
  # Maintenance
  maintenance_window         = "sun:05:00-sun:07:00"
  
  tags = local.common_tags
}

# Redis security group
resource "aws_security_group" "redis" {
  name        = "${local.name}-redis"
  description = "Security group for Redis"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description     = "Redis from EKS"
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [module.eks.cluster_security_group_id, module.eks.node_security_group_id]
  }

  tags = merge(local.common_tags, {
    Name = "${local.name}-redis-sg"
  })
}

# OpenSearch Serverless for vector storage
resource "aws_opensearchserverless_encryption_policy" "vector" {
  name = "${local.name}-vector-encryption"
  type = "encryption"
  
  policy = jsonencode({
    Rules = [
      {
        Resource = [
          "collection/${local.name}-vector"
        ],
        ResourceType = "collection"
      }
    ],
    AWSOwnedKey = true
  })
}

resource "aws_opensearchserverless_network_policy" "vector" {
  name = "${local.name}-vector-network"
  type = "network"
  
  policy = jsonencode([
    {
      Rules = [
        {
          ResourceType = "collection",
          Resource = [
            "collection/${local.name}-vector"
          ]
        }
      ],
      AllowFromPublic = false,
      SourceVPCEs = [
        aws_opensearchserverless_vpc_endpoint.vector.id
      ]
    }
  ])
}

resource "aws_opensearchserverless_access_policy" "vector" {
  name = "${local.name}-vector-access"
  type = "data"
  
  policy = jsonencode([
    {
      Rules = [
        {
          ResourceType = "index",
          Resource = [
            "index/${local.name}-vector/*"
          ],
          Permission = [
            "aoss:CreateIndex",
            "aoss:DeleteIndex",
            "aoss:UpdateIndex",
            "aoss:DescribeIndex",
            "aoss:ReadDocument",
            "aoss:WriteDocument"
          ]
        },
        {
          ResourceType = "collection",
          Resource = [
            "collection/${local.name}-vector"
          ],
          Permission = [
            "aoss:CreateCollectionItems"
          ]
        }
      ],
      Principal = [
        data.aws_caller_identity.current.arn,
        module.eks.cluster_arn
      ]
    }
  ])
}

resource "aws_opensearchserverless_vpc_endpoint" "vector" {
  name               = "${local.name}-vector-endpoint"
  vpc_id             = module.vpc.vpc_id
  subnet_ids         = module.vpc.private_subnets
  security_group_ids = [aws_security_group.opensearch.id]
}

resource "aws_opensearchserverless_collection" "vector" {
  name = "${local.name}-vector"
  type = "vectorsearch"

  depends_on = [
    aws_opensearchserverless_encryption_policy.vector,
    aws_opensearchserverless_network_policy.vector,
    aws_opensearchserverless_access_policy.vector
  ]

  tags = local.common_tags
}

# OpenSearch security group
resource "aws_security_group" "opensearch" {
  name        = "${local.name}-opensearch"
  description = "Security group for OpenSearch Serverless"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description     = "HTTPS from EKS"
    from_port       = 443
    to_port         = 443
    protocol        = "tcp"
    security_groups = [module.eks.cluster_security_group_id, module.eks.node_security_group_id]
  }

  egress {
    description = "All outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${local.name}-opensearch-sg"
  })
}

# ECR repositories for container images
resource "aws_ecr_repository" "services" {
  for_each = toset(var.service_names)
  
  name                 = "${local.name}/${each.value}"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = aws_kms_key.main.arn
  }

  lifecycle_policy {
    policy = jsonencode({
      rules = [
        {
          rulePriority = 1
          description  = "Keep last 30 images"
          selection = {
            tagStatus     = "tagged"
            tagPrefixList = ["v"]
            countType     = "imageCountMoreThan"
            countNumber   = 30
          }
          action = {
            type = "expire"
          }
        }
      ]
    })
  }

  tags = local.common_tags
}

# S3 bucket for application data
resource "aws_s3_bucket" "app_data" {
  bucket = "${local.name}-app-data-${random_id.bucket_suffix.hex}"

  tags = local.common_tags
}

resource "random_id" "bucket_suffix" {
  byte_length = 4
}

resource "aws_s3_bucket_versioning" "app_data" {
  bucket = aws_s3_bucket.app_data.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "app_data" {
  bucket = aws_s3_bucket.app_data.id

  rule {
    apply_server_side_encryption_by_default {
      kms_master_key_id = aws_kms_key.main.arn
      sse_algorithm     = "aws:kms"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "app_data" {
  bucket = aws_s3_bucket.app_data.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# CloudWatch Log Groups
resource "aws_cloudwatch_log_group" "application_logs" {
  for_each = toset(var.service_names)
  
  name              = "/aws/kubernetes/${local.name}/${each.value}"
  retention_in_days = var.log_retention_days
  kms_key_id        = aws_kms_key.main.arn

  tags = local.common_tags
}

# Secrets Manager for application secrets
resource "aws_secretsmanager_secret" "db_credentials" {
  name        = "${local.name}/db-credentials"
  description = "Database credentials for ${local.name}"
  
  kms_key_id = aws_kms_key.main.arn

  tags = local.common_tags
}

resource "aws_secretsmanager_secret_version" "db_credentials" {
  secret_id = aws_secretsmanager_secret.db_credentials.id
  secret_string = jsonencode({
    username = var.db_username
    password = random_password.db_password.result
    endpoint = module.db.db_instance_endpoint
    port     = 5432
    dbname   = var.db_name
  })
}

# IAM roles for service accounts
resource "aws_iam_role" "service_accounts" {
  for_each = toset(var.service_names)
  
  name = "${local.name}-${each.value}-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRoleWithWebIdentity"
        Effect = "Allow"
        Principal = {
          Federated = module.eks.oidc_provider_arn
        }
        Condition = {
          StringEquals = {
            "${replace(module.eks.cluster_oidc_issuer_url, "https://", "")}:sub" = "system:serviceaccount:${var.kubernetes_namespace}:${each.value}"
            "${replace(module.eks.cluster_oidc_issuer_url, "https://", "")}:aud" = "sts.amazonaws.com"
          }
        }
      }
    ]
  })

  tags = local.common_tags
}

# IAM policies for services
resource "aws_iam_role_policy" "service_policies" {
  for_each = toset(var.service_names)
  
  name = "${local.name}-${each.value}-policy"
  role = aws_iam_role.service_accounts[each.value].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat([
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = aws_secretsmanager_secret.db_credentials.arn
      },
      {
        Effect = "Allow"
        Action = [
          "kms:Decrypt"
        ]
        Resource = aws_kms_key.main.arn
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ],
    # Service-specific permissions
    each.value == "agents" ? [
      {
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream"
        ]
        Resource = "arn:aws:bedrock:*::foundation-model/*"
      },
      {
        Effect = "Allow"
        Action = [
          "aoss:APIAccessAll"
        ]
        Resource = aws_opensearchserverless_collection.vector.arn
      }
    ] : [],
    each.value == "gateway" ? [
      {
        Effect = "Allow"
        Action = [
          "cognito-idp:GetUser",
          "cognito-idp:AdminGetUser"
        ]
        Resource = "*"
      }
    ] : []
    )
  })
}

# Application Load Balancer for external access
resource "aws_lb" "main" {
  name               = "${local.name}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets           = module.vpc.public_subnets

  enable_deletion_protection = var.environment == "prod"

  tags = local.common_tags
}

resource "aws_security_group" "alb" {
  name        = "${local.name}-alb"
  description = "Security group for ALB"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "All outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${local.name}-alb-sg"
  })
}
