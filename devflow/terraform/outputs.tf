output "alb_dns_name" {
  description = "Public DNS name of the Application Load Balancer"
  value       = aws_lb.main.dns_name
}

output "user_service_url" {
  description = "Base URL for the User Service API"
  value       = "http://${aws_lb.main.dns_name}/api/v1/users"
}

output "product_service_url" {
  description = "Base URL for the Product Service API"
  value       = "http://${aws_lb.main.dns_name}/api/v1/products"
}

output "ecr_user_service_url" {
  description = "ECR repository URL — User Service"
  value       = aws_ecr_repository.user_service.repository_url
}

output "ecr_product_service_url" {
  description = "ECR repository URL — Product Service"
  value       = aws_ecr_repository.product_service.repository_url
}

output "ecs_cluster_name" {
  description = "ECS cluster name (for aws ecs commands)"
  value       = aws_ecs_cluster.main.name
}

output "rds_endpoint" {
  description = "RDS PostgreSQL connection endpoint"
  value       = aws_db_instance.main.endpoint
  sensitive   = true
}

output "github_deploy_role_arn" {
  description = "IAM Role ARN — set as AWS_DEPLOY_ROLE_ARN in GitHub secrets"
  value       = aws_iam_role.github_deploy.arn
}

output "vpc_id" {
  value = aws_vpc.main.id
}

output "ecr_frontend_url" {
  description = "ECR repository URL — Frontend"
  value       = aws_ecr_repository.frontend.repository_url
}

output "frontend_url" {
  description = "Public URL of the DevFlow web UI (ALB default action)"
  value       = "http://${aws_lb.main.dns_name}/"
}
