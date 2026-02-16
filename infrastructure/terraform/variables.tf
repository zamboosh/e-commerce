variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "resource_prefix" {
  description = "Prefix for resource names"
  type        = string
  default     = "ecommerce"
}

variable "common_tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default     = {}
}

variable "create_vpc" {
  description = "Whether to create VPC resources"
  type        = bool
  default     = false
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "processing_schedule" {
  description = "EventBridge schedule expression for pipeline processing"
  type        = string
  default     = "rate(1 day)"
}

variable "processing_trigger_events" {
  description = "S3 events that trigger Lambda processing"
  type        = list(string)
  default     = ["s3:ObjectCreated:*"]
}

variable "processing_trigger_prefix" {
  description = "S3 key prefix for triggering processing"
  type        = string
  default     = "incoming"
}

variable "alarms_email" {
  description = "Email for CloudWatch alarms"
  type        = string
  default     = ""
}

variable "lambda_memory_size" {
  description = "Lambda function memory size in MB"
  type        = number
  default     = 1024
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 300
}

variable "s3_lifecycle_rules" {
  description = "S3 lifecycle rules configuration"
  type = object({
    archive_after_days    = number
    delete_after_days     = number
    transition_to_glacier = optional(number, 90)
  })
  default = {
    archive_after_days    = 30
    delete_after_days     = 365
    transition_to_glacier = 90
  }
}

variable "enable_dynamodb_deletion_protection" {
  description = "Enable deletion protection on DynamoDB tables"
  type        = bool
  default     = true
}

variable "cloudwatch_retention_days" {
  description = "CloudWatch logs retention in days"
  type        = number
  default     = 30
}

variable "db_username" {
  description = "RDS PostgreSQL master username"
  type        = string
  default     = "admin"
}

variable "db_password" {
  description = "RDS PostgreSQL master password"
  type        = string
  sensitive   = true
  default     = ""
}

variable "acm_certificate_arn" {
  description = "ACM certificate ARN for ALB HTTPS"
  type        = string
  default     = ""
}

variable "container_image" {
  description = "ECS container image for Streamlit app"
  type        = string
  default     = "amazon/amazon-ecs-sample:latest"
}

variable "enable_lambda" {
  description = "Enable Lambda function deployment"
  type        = bool
  default     = true
}
