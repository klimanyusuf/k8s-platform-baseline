output "cluster_name" {
  value = aws_eks_cluster.main.name
}

output "cluster_endpoint" {
  value     = aws_eks_cluster.main.endpoint
  sensitive = false
}

output "private_subnet_ids" {
  value = aws_subnet.private[*].id
}
