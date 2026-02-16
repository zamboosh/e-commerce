# E-Commerce Data Pipeline - Terraform IaC
# AWS Infrastructure for Data Processing Pipeline

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" {
  region = var.aws_region
}

locals {
  prefix = var.resource_prefix
  tags   = var.common_tags
}

# ============================================================================
# VPC NETWORKING MODULE
# ============================================================================

module "vpc" {
  source = "./modules/vpc"

  environment = var.environment
  prefix      = local.prefix
  vpc_cidr    = var.vpc_cidr

  availability_zones    = ["us-east-1a", "us-east-1b", "us-east-1c"]
  public_subnet_cidrs   = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  private_subnet_cidrs  = ["10.0.10.0/24", "10.0.11.0/24", "10.0.12.0/24"]
  database_subnet_cidrs = ["10.0.20.0/24", "10.0.21.0/24", "10.0.22.0/24"]

  tags = local.tags
}

# ============================================================================
# S3 BUCKETS - Data Storage Layer
# ============================================================================

module "s3" {
  source = "./modules/s3"

  environment = var.environment
  prefix      = local.prefix
  tags        = local.tags
}

# ============================================================================
# RDS POSTGRESQL MODULE
# ============================================================================

module "rds" {
  source = "./modules/rds"

  environment            = var.environment
  prefix                 = local.prefix
  db_subnet_group_name   = module.vpc.db_subnet_group_name
  vpc_security_group_ids = [module.vpc.default_security_group_id]
  db_instance_class      = "db.r6g.large"
  db_name                = "ecommerce"
  db_username            = var.db_username
  db_password            = var.db_password
  multi_az               = var.environment == "prod"
  backup_retention_days  = 30
  deletion_protection    = var.environment == "prod"

  tags = local.tags
}

# ============================================================================
# ELASTICACHE REDIS MODULE
# ============================================================================

module "elasticache" {
  source = "./modules/elasticache"

  environment     = var.environment
  prefix          = local.prefix
  vpc_id          = module.vpc.vpc_id
  subnet_ids      = module.vpc.private_subnet_ids
  node_type       = "cache.r6g.large"
  num_cache_nodes = 2

  tags = local.tags
}

# ============================================================================
# ALB MODULE
# ============================================================================

module "alb" {
  source = "./modules/alb"

  environment                = var.environment
  prefix                     = local.prefix
  vpc_id                     = module.vpc.vpc_id
  public_subnet_ids          = module.vpc.public_subnet_ids
  certificate_arn            = var.acm_certificate_arn
  enable_deletion_protection = var.environment == "prod"

  tags = local.tags
}

# ============================================================================
# ECS FARGATE MODULE
# ============================================================================

module "ecs" {
  source = "./modules/ecs"

  environment           = var.environment
  prefix                = local.prefix
  vpc_id                = module.vpc.vpc_id
  private_subnet_ids    = module.vpc.private_subnet_ids
  public_subnet_ids     = module.vpc.public_subnet_ids
  alb_security_group_id = module.alb.alb_security_group_id
  container_image       = var.container_image
  container_port        = 8501
  cpu                   = 2048
  memory                = 4096
  desired_count         = var.environment == "prod" ? 2 : 1
  min_count             = 1
  max_count             = 4
  rds_endpoint          = module.rds.rds_endpoint
  redis_endpoint        = module.elasticache.redis_endpoint

  tags = local.tags
}

# ============================================================================
# DYNAMODB - State Management
# ============================================================================

resource "aws_dynamodb_table" "pipeline_state" {
  name         = "${local.prefix}-pipeline-state-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"

  attribute {
    name = "id"
    type = "S"
  }

  tags = { Name = "${local.prefix}-pipeline-state" }
}

resource "aws_dynamodb_table" "fraud_results" {
  name         = "${local.prefix}-fraud-results-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "transaction_id"

  attribute {
    name = "transaction_id"
    type = "S"
  }

  ttl {
    attribute_name = "expiry_time"
    enabled        = true
  }

  tags = { Name = "${local.prefix}-fraud-results" }
}

# ============================================================================
# LAMBDA FUNCTIONS - Data Processing
# ============================================================================

resource "aws_iam_role" "lambda_role" {
  name = "${local.prefix}-lambda-role-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "${local.prefix}-lambda-policy-${var.environment}"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          module.s3.raw_data_bucket,
          "${module.s3.raw_data_bucket}/*",
          module.s3.processed_data_bucket,
          "${module.s3.processed_data_bucket}/*"
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:Query"]
        Resource = [aws_dynamodb_table.pipeline_state.arn, aws_dynamodb_table.fraud_results.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

resource "aws_lambda_function" "processor" {
  count         = var.enable_lambda ? 1 : 0
  filename      = "lambda-payload.zip"
  function_name = "${local.prefix}-processor-${var.environment}"
  role          = aws_iam_role.lambda_role.arn
  handler       = "processor.handler"
  runtime       = "python3.11"
  timeout       = var.lambda_timeout
  memory_size   = var.lambda_memory_size

  environment {
    variables = {
      RAW_BUCKET       = module.s3.raw_data_bucket
      PROCESSED_BUCKET = module.s3.processed_data_bucket
      STATE_TABLE      = aws_dynamodb_table.pipeline_state.name
      FRAUD_TABLE      = aws_dynamodb_table.fraud_results.name
      RDS_ENDPOINT     = module.rds.rds_endpoint
      REDIS_ENDPOINT   = module.elasticache.redis_endpoint
    }
  }

  depends_on = [aws_iam_role_policy.lambda_policy]
}

resource "aws_lambda_function" "validator" {
  count         = var.enable_lambda ? 1 : 0
  filename      = "lambda-validator.zip"
  function_name = "${local.prefix}-validator-${var.environment}"
  role          = aws_iam_role.lambda_role.arn
  handler       = "validator.handler"
  runtime       = "python3.11"
  timeout       = 60
  memory_size   = 512
}

resource "aws_lambda_function" "fraud_detector" {
  count         = var.enable_lambda ? 1 : 0
  filename      = "lambda-fraud.zip"
  function_name = "${local.prefix}-fraud-detector-${var.environment}"
  role          = aws_iam_role.lambda_role.arn
  handler       = "fraud_detector.handler"
  runtime       = "python3.11"
  timeout       = 180
  memory_size   = 2048
}

# ============================================================================
# EVENTBRIDGE - Scheduling
# ============================================================================

resource "aws_cloudwatch_event_rule" "daily_processing" {
  count               = var.enable_lambda ? 1 : 0
  name                = "${local.prefix}-daily-processing-${var.environment}"
  description         = "Triggers data pipeline daily"
  schedule_expression = var.processing_schedule
}

resource "aws_cloudwatch_event_target" "daily_processing" {
  count     = var.enable_lambda ? 1 : 0
  rule      = aws_cloudwatch_event_rule.daily_processing[0].name
  target_id = "${local.prefix}-processor"
  arn       = aws_lambda_function.processor[0].arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  count         = var.enable_lambda ? 1 : 0
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.processor[0].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily_processing[0].arn
}

resource "aws_s3_bucket_notification" "lambda_trigger" {
  count  = var.enable_lambda ? 1 : 0
  bucket = module.s3.raw_data_bucket

  lambda_function {
    lambda_function_arn = aws_lambda_function.processor[0].arn
    events              = ["s3:ObjectCreated:*"]
  }
}

# ============================================================================
# CLOUDWATCH - Monitoring & Alarms
# ============================================================================

resource "aws_cloudwatch_log_group" "lambda_logs" {
  count             = var.enable_lambda ? 1 : 0
  name              = "/aws/lambda/${local.prefix}-processor-${var.environment}"
  retention_in_days = var.cloudwatch_retention_days

  tags = { Name = "${local.prefix}-lambda-logs" }
}

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  count               = var.enable_lambda ? 1 : 0
  alarm_name          = "${local.prefix}-lambda-errors-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 300
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "This metric monitors lambda errors"

  dimensions = {
    FunctionName = aws_lambda_function.processor[0].function_name
  }

  alarm_actions = var.alarms_email != "" ? [] : []
}

resource "aws_cloudwatch_metric_alarm" "rds_cpu" {
  alarm_name          = "${local.prefix}-rds-cpu-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/RDS"
  period              = 300
  statistic           = "Average"
  threshold           = 80

  dimensions = {
    DBInstanceIdentifier = module.rds.rds_instance_id
  }
}

resource "aws_cloudwatch_metric_alarm" "rds_storage" {
  alarm_name          = "${local.prefix}-rds-storage-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "StorageUtilization"
  namespace           = "AWS/RDS"
  period              = 300
  statistic           = "Average"
  threshold           = 85

  dimensions = {
    DBInstanceIdentifier = module.rds.rds_instance_id
  }
}

resource "aws_cloudwatch_metric_alarm" "ecs_cpu" {
  alarm_name          = "${local.prefix}-ecs-cpu-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/ECS"
  period              = 300
  statistic           = "Average"
  threshold           = 80

  dimensions = {
    ClusterName = module.ecs.ecs_cluster_name
    ServiceName = module.ecs.ecs_service_name
  }
}

# ============================================================================
# COST OPTIMIZATION - Lifecycle Policies
# ============================================================================

resource "aws_s3_bucket_intelligent_tiering_configuration" "processed_data_tiering" {
  bucket = module.s3.processed_data_bucket
  name   = "tiering-configuration"

  tiering {
    access_tier    = "INTELLIGENT_TIERING"
    days_threshold = 30
  }

  tiering {
    access_tier    = "GLACIER_ACCESS_TIER"
    days_threshold = 90
  }
}

# ============================================================================
# OUTPUTS
# ============================================================================

output "vpc_id" {
  value = module.vpc.vpc_id
}

output "vpc_cidr" {
  value = module.vpc.vpc_cidr
}

output "public_subnet_ids" {
  value = module.vpc.public_subnet_ids
}

output "private_subnet_ids" {
  value = module.vpc.private_subnet_ids
}

output "s3_raw_bucket" {
  value = module.s3.raw_data_bucket
}

output "s3_processed_bucket" {
  value = module.s3.processed_data_bucket
}

output "rds_endpoint" {
  value     = module.rds.rds_endpoint
  sensitive = true
}

output "redis_endpoint" {
  value = module.elasticache.redis_endpoint
}

output "alb_dns_name" {
  value = module.alb.alb_dns_name
}

output "ecs_cluster_name" {
  value = module.ecs.ecs_cluster_name
}

output "ecs_service_name" {
  value = module.ecs.ecs_service_name
}

output "dynamodb_state_table" {
  value = aws_dynamodb_table.pipeline_state.name
}

output "lambda_processor_arn" {
  value = var.enable_lambda ? aws_lambda_function.processor[0].arn : ""
}
