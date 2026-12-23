locals {
  trust = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  consumers = {
    api = {
      queue   = ["sqs:SendMessage"]
      secrets = ["bridge-client-??????", "model-??????"]
    }
    worker = {
      queue   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:ChangeMessageVisibility"]
      secrets = ["*"]
    }
  }
}

resource "aws_iam_role" "runtime" {
  for_each           = local.consumers
  name               = "${local.name}-${each.key}"
  assume_role_policy = local.trust
}

resource "aws_iam_role_policy" "runtime" {
  for_each = local.consumers
  role     = aws_iam_role.runtime[each.key].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = each.value.queue
        Resource = aws_sqs_queue.mail.arn
      },
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = [for suffix in each.value.secrets : "${local.prefix}/${suffix}"]
      }
    ]
  })
}

resource "aws_iam_role" "execution" {
  name               = "${local.name}-execution"
  assume_role_policy = local.trust
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "database_env" {
  role = aws_iam_role.execution.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["secretsmanager:GetSecretValue"]
      Resource = aws_secretsmanager_secret.service["app-db"].arn
    }]
  })
}
