terraform {
  backend "s3" {}
  required_version = ">= 1.10.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.90"
    }
  }
}

# Review workspace. These identifiers represent the platform team's outputs.
provider "aws" {
  region              = "us-east-1"
  allowed_account_ids = ["000000000000"]
}

locals {
  account = "000000000000"
  vpc     = "vpc-00000000000000001"
  subnets = ["subnet-00000000000000001", "subnet-00000000000000002"]
  lb_sg   = "sg-00000000000000010"
  prefix  = "arn:aws:secretsmanager:us-east-1:${local.account}:secret:replyflow/${local.environment}"
  name    = "replyflow-${local.environment}"
  image   = "${aws_ecr_repository.release.repository_url}:${var.image_tag}"
}

resource "aws_sqs_queue" "failed" {
  name                      = "${local.name}-failed"
  message_retention_seconds = 604800
  sqs_managed_sse_enabled   = true
}

resource "aws_sqs_queue" "mail" {
  name                       = "${local.name}-inbound"
  visibility_timeout_seconds = 90
  sqs_managed_sse_enabled    = true
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.failed.arn
    maxReceiveCount     = 4
  })
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${local.name}"
  retention_in_days = 90
}
