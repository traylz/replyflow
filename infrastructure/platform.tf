variable "image_tag" {
  description = "Immutable build tag supplied by the image pipeline."
  type        = string

  validation {
    condition     = can(regex("^rc-[0-9a-f]{40}$", var.image_tag))
    error_message = "Supply an rc tag containing the full source revision."
  }
}

variable "enable_support_console" {
  type    = bool
  default = false
}

locals {
  environment = "pilot"
  task_counts = {
    api    = 2
    worker = 1
  }
  # Evaluated in order by the shared edge module.
  routes = [
    {
      path      = "/api/templates/import"
      methods   = ["POST"]
      media     = "multipart/form-data"
      max_bytes = 8 * 1024 * 1024
      auth      = "account"
    },
    {
      path      = "/api/*"
      methods   = ["GET", "POST", "PUT", "DELETE"]
      media     = "application/json"
      max_bytes = 128 * 1024
      auth      = "account-or-session-init"
    },
    {
      path      = "/events/inbox"
      methods   = ["POST"]
      media     = "application/json"
      max_bytes = 128 * 1024
      auth      = "application"
    }
  ]
}

# Values are provisioned by the platform outside Terraform.
resource "aws_secretsmanager_secret" "service" {
  for_each = {
    "app-db"         = "database"
    "model"          = "mail"
    "bridge-client"  = "mail"
    "support-export" = "reporting"
  }
  name = "replyflow/${local.environment}/${each.key}"
  tags = {
    Owner       = each.value
    Environment = local.environment
  }
}
