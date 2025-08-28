# OpenSearch Serverless vector collection
resource "aws_opensearchserverless_security_policy" "encryption" {
  name = "${var.project}-aoss-encryption"
  type = "encryption"
  policy = jsonencode({
    Rules = [{
      Resource = ["collection/${var.project}-vectors"]
      ResourceType = "collection"
    }]
    AWSOwnedKey = true
  })
}

resource "aws_opensearchserverless_security_policy" "network" {
  name = "${var.project}-aoss-network"
  type = "network"
  policy = jsonencode({
    Rules = [{
      Resource = ["collection/${var.project}-vectors"]
      ResourceType = "collection"
    }]
    AllowFromPublic = true
  })
}

resource "aws_opensearchserverless_access_policy" "access" {
  name = "${var.project}-aoss-access"
  type = "data"
  policy = jsonencode([{
    Rules = [{
      Resource = ["collection/${var.project}-vectors", "index/${var.project}-vectors/*"]
      Permission = ["aoss:*"]
    }]
    Principal = ["*"]
  }])
}

resource "aws_opensearchserverless_collection" "vectors" {
  name       = "${var.project}-vectors"
  type       = "VECTORSEARCH"
  depends_on = [
    aws_opensearchserverless_security_policy.encryption,
    aws_opensearchserverless_security_policy.network,
    aws_opensearchserverless_access_policy.access
  ]
}

output "aoss_collection_id" { value = aws_opensearchserverless_collection.vectors.id }
output "aoss_collection_endpoint" { value = aws_opensearchserverless_collection.vectors.collection_endpoint }
output "aoss_dashboards_endpoint" { value = aws_opensearchserverless_collection.vectors.dashboard_endpoint }
