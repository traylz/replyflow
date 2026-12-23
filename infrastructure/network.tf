resource "aws_security_group" "service" {
  name   = "${local.name}-service"
  vpc_id = local.vpc

  ingress {
    from_port       = 8080
    to_port         = 8080
    protocol        = "tcp"
    security_groups = [local.lb_sg]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "database" {
  name   = "${local.name}-database"
  vpc_id = local.vpc

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.service.id]
  }
}

resource "aws_security_group" "support" {
  count  = var.enable_support_console ? 1 : 0
  name   = "${local.name}-support"
  vpc_id = local.vpc

  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_db_subnet_group" "mail" {
  name       = local.name
  subnet_ids = local.subnets
}

resource "aws_db_instance" "mail" {
  identifier                  = local.name
  db_name                     = "replyflow"
  username                    = "platformadmin"
  manage_master_user_password = true
  engine                      = "postgres"
  instance_class              = "db.t4g.medium"
  allocated_storage           = 30
  storage_encrypted           = true
  publicly_accessible         = false
  backup_retention_period     = 7
  deletion_protection         = true
  db_subnet_group_name        = aws_db_subnet_group.mail.name
  vpc_security_group_ids      = concat([aws_security_group.database.id], aws_security_group.support[*].id)
}
