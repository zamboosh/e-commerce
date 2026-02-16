variable "environment" {
  type = string
}

variable "prefix" {
  type = string
}

variable "db_subnet_group_name" {
  type = string
}

variable "vpc_security_group_ids" {
  type = list(string)
}

variable "db_instance_class" {
  type    = string
  default = "db.r6g.large"
}

variable "db_name" {
  type    = string
  default = "ecommerce"
}

variable "db_username" {
  type      = string
  sensitive = true
}

variable "db_password" {
  type      = string
  sensitive = true
}

variable "allocated_storage" {
  type    = number
  default = 100
}

variable "storage_encrypted" {
  type    = bool
  default = true
}

variable "multi_az" {
  type    = bool
  default = false
}

variable "backup_retention_days" {
  type    = number
  default = 30
}

variable "skip_final_snapshot" {
  type    = bool
  default = false
}

variable "deletion_protection" {
  type    = bool
  default = true
}

variable "tags" {
  type = map(string)
}

resource "aws_security_group" "rds" {
  name        = "${var.prefix}-rds-sg-${var.environment}"
  description = "Security group for RDS PostgreSQL"
  vpc_id      = var.vpc_security_group_ids[0]

  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
    description = "PostgreSQL from VPC"
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(var.tags, {
    Name = "${var.prefix}-rds-sg-${var.environment}"
  })
}

resource "aws_db_instance" "main" {
  identifier     = "${var.prefix}-postgres-${var.environment}"
  engine         = "postgres"
  engine_version = "15.4"
  instance_class = var.db_instance_class

  db_name  = var.db_name
  username = var.db_username
  password = var.db_password

  allocated_storage = var.allocated_storage
  storage_type      = "gp3"
  storage_encrypted = var.storage_encrypted
  iops              = 3000

  db_subnet_group_name   = var.db_subnet_group_name
  vpc_security_group_ids = concat([aws_security_group.rds.id], var.vpc_security_group_ids)

  multi_az                = var.multi_az
  backup_retention_period = var.backup_retention_days
  backup_window           = "03:00-04:00"
  maintenance_window      = "mon:04:00-mon:05:00"
  skip_final_snapshot     = var.skip_final_snapshot
  deletion_protection     = var.deletion_protection

  enabled_cloudwatch_logs_exports = ["postgresql", "upgrade"]

  tags = merge(var.tags, {
    Name = "${var.prefix}-postgres-${var.environment}"
  })
}

resource "aws_db_instance" "read_replica" {
  count          = var.multi_az ? 0 : 1
  identifier     = "${var.prefix}-postgres-replica-${var.environment}"
  engine         = "postgres"
  engine_version = "15.4"
  instance_class = var.db_instance_class

  source_db_instance_identifier = aws_db_instance.main.identifier

  db_subnet_group_name   = var.db_subnet_group_name
  vpc_security_group_ids = concat([aws_security_group.rds.id], var.vpc_security_group_ids)

  skip_final_snapshot = true
  deletion_protection = false

  tags = merge(var.tags, {
    Name = "${var.prefix}-postgres-replica-${var.environment}"
  })
}

output "rds_endpoint" {
  value = aws_db_instance.main.endpoint
}

output "rds_read_endpoint" {
  value = length(aws_db_instance.read_replica) > 0 ? aws_db_instance.read_replica[0].endpoint : ""
}

output "rds_security_group_id" {
  value = aws_security_group.rds.id
}

output "rds_instance_id" {
  value = aws_db_instance.main.id
}
