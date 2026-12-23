resource "aws_ecs_task_definition" "mail" {
  for_each                 = toset(keys(local.consumers))
  family                   = "${local.name}-${each.key}"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "512"
  memory                   = "1024"
  task_role_arn            = aws_iam_role.runtime[each.key].arn
  execution_role_arn       = aws_iam_role.execution.arn

  container_definitions = jsonencode([{
    name      = each.key
    image     = local.image
    essential = true
    command   = ["python", "-m", "app.entry", each.key]
    portMappings = each.key == "api" ? [{
      containerPort = 8080
      protocol      = "tcp"
    }] : []
    environment = [
      { name = "QUEUE_URL", value = aws_sqs_queue.mail.url },
      { name = "REPLYFLOW_LOG_LEVEL", value = "INFO" }
    ]
    secrets = [{ name = "DATABASE_URL", valueFrom = aws_secretsmanager_secret.service["app-db"].arn }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-region        = "us-east-1"
        awslogs-group         = aws_cloudwatch_log_group.app.name
        awslogs-stream-prefix = each.key
      }
    }
  }])
}

output "platform_service_inputs" {
  value = {
    task_arns          = { for key, task in aws_ecs_task_definition.mail : key => task.arn }
    subnets            = local.subnets
    security_groups    = [aws_security_group.service.id]
    assign_public_ip   = false
    task_counts        = local.task_counts
    routes             = local.routes
    max_accounts       = 200
    web_origin         = "dashboard/dist"
    log_readers        = ["mail-ops", "support"]
    log_group          = aws_cloudwatch_log_group.app.name
    import_spool_bytes = 1048576
    queue_batch_size   = 10
    retention_schedule = "cron(15 3 * * ? *)"
  }
}
