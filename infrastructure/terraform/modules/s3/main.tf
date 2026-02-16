variable "environment" {
  type = string
}

variable "prefix" {
  type = string
}

variable "tags" {
  type = map(string)
}

# Raw data bucket - for incoming transactions
resource "aws_s3_bucket" "raw_data" {
  bucket = "${var.prefix}-raw-data-${var.environment}"

  tags = var.tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "raw_data" {
  bucket = aws_s3_bucket.raw_data.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Processed data bucket
resource "aws_s3_bucket" "processed_data" {
  bucket = "${var.prefix}-processed-data-${var.environment}"

  tags = var.tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "processed_data" {
  bucket = aws_s3_bucket.processed_data.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Archive bucket for long-term storage
resource "aws_s3_bucket" "archive" {
  bucket = "${var.prefix}-archive-${var.environment}"

  tags = var.tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "archive" {
  bucket = aws_s3_bucket.archive.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "archive" {
  bucket = aws_s3_bucket.archive.id

  rule {
    id     = "archive_old_data"
    status = "Enabled"

    transition {
      days          = 30
      storage_class = "GLACIER"
    }

    expiration {
      days = 365
    }
  }
}

# Lambda layers bucket
resource "aws_s3_bucket" "lambda_layers" {
  bucket = "${var.prefix}-lambda-layers-${var.environment}"

  tags = var.tags
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lambda_layers" {
  bucket = aws_s3_bucket.lambda_layers.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Outputs
output "raw_data_bucket" {
  value = aws_s3_bucket.raw_data.id
}

output "processed_data_bucket" {
  value = aws_s3_bucket.processed_data.id
}

output "archive_bucket" {
  value = aws_s3_bucket.archive.id
}

output "lambda_layers_bucket" {
  value = aws_s3_bucket.lambda_layers.id
}
