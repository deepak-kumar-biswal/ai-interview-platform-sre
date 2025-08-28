output "cluster_name" { value = module.eks.cluster_name }
output "cluster_endpoint" { value = module.eks.cluster_endpoint }
output "vpc_id" { value = module.vpc.vpc_id }
output "db_endpoint" { value = module.db.db_instance_endpoint }
output "ecr_repos" { value = {
  gateway = module.ecr_gateway.repository_url
  assessment = module.ecr_assessment.repository_url
  realtime = module.ecr_realtime.repository_url
} }
