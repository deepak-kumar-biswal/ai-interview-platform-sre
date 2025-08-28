locals {
  name = "${var.project}-core"
}

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.8"

  name = "${var.project}-vpc"
  cidr = var.vpc_cidr

  azs             = var.azs
  private_subnets = [for i, az in var.azs : cidrsubnet(var.vpc_cidr, 4, i)]
  public_subnets  = [for i, az in var.azs : cidrsubnet(var.vpc_cidr, 8, i + 48)]

  enable_dns_hostnames = true
  enable_dns_support   = true
  enable_nat_gateway   = true
  single_nat_gateway   = true
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.24"

  cluster_name                   = "${var.project}-eks"
  cluster_version                = var.eks_version
  cluster_endpoint_private_access = true
  cluster_endpoint_public_access  = false

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {
    default = {
      instance_types = ["m7g.large"]
      desired_size   = 2
      min_size       = 2
      max_size       = 6
    }
  }

  enable_cluster_creator_admin_permissions = true
}

# RDS Postgres (dev size)
module "db" {
  source  = "terraform-aws-modules/rds/aws"
  version = "~> 6.6"

  identifier = "${var.project}-pg"
  engine     = "postgres"
  engine_version = "16.3"
  family     = "postgres16"
  instance_class = "db.t4g.small"
  allocated_storage = 20

  db_name  = "aiint"
  username = var.db_username
  password = var.db_password

  iam_database_authentication_enabled = false

  vpc_security_group_ids = [module.vpc.default_security_group_id]
  subnet_ids             = module.vpc.private_subnets

  publicly_accessible = false
  skip_final_snapshot = true
}

# ElastiCache Redis (dev)
module "redis" {
  source  = "terraform-aws-modules/elasticache/aws"
  version = "~> 1.7"

  cluster_id           = "${var.project}-redis"
  engine               = "redis"
  node_type            = "cache.t4g.small"
  num_cache_nodes      = 1
  subnet_group_name    = null
  vpc_id               = module.vpc.vpc_id
  apply_immediately    = true
}

# ECR repos
module "ecr_gateway" {
  source  = "terraform-aws-modules/ecr/aws"
  version = "~> 2.0"
  repository_name = "${var.project}-gateway"
}

module "ecr_assessment" {
  source  = "terraform-aws-modules/ecr/aws"
  version = "~> 2.0"
  repository_name = "${var.project}-assessment"
}

module "ecr_realtime" {
  source  = "terraform-aws-modules/ecr/aws"
  version = "~> 2.0"
  repository_name = "${var.project}-realtime"
}
