terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }
  }

  # Remote state stored in S3 (create bucket manually before first apply)
  backend "s3" {
    bucket         = "devflow-terraform-state"
    key            = "devflow/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "devflow-terraform-locks"
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = var.common_tags
  }
}
