variable "project" {
  description = "Project name — used as prefix for all AWS resources"
  type        = string
  default     = "devflow"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "production"
  validation {
    condition     = contains(["production", "staging", "development"], var.environment)
    error_message = "Must be production, staging, or development."
  }
}

variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "aws_account_id" {
  description = "AWS Account ID (used for OIDC trust policy)"
  type        = string
  sensitive   = true
}

variable "github_org_repo" {
  description = "GitHub org/repo for OIDC trust (e.g. myorg/devflow)"
  type        = string
  default     = "YOUR_GITHUB_ORG/devflow"
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "availability_zones" {
  description = "AZs to deploy subnets into"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
}

variable "db_instance_class" {
  description = "RDS instance type"
  type        = string
  default     = "db.t3.micro"
}

variable "db_name" {
  description = "PostgreSQL database name"
  type        = string
  default     = "devflow"
}

variable "db_username" {
  description = "PostgreSQL master username"
  type        = string
  default     = "devflow_admin"
  sensitive   = true
}

variable "common_tags" {
  description = "Tags applied to every resource"
  type        = map(string)
  default = {
    Project     = "devflow"
    ManagedBy   = "terraform"
    Environment = "production"
    Owner       = "platform-team"
  }
}
