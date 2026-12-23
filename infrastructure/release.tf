resource "aws_ecr_repository" "release" {
  name                 = "replyflow"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "archive" {
  repository = aws_ecr_repository.release.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the most recent 25 release candidates"
      selection = {
        tagStatus     = "tagged"
        tagPrefixList = ["rc"]
        countType     = "imageCountMoreThan"
        countNumber   = 25
      }
      action = { type = "expire" }
    }]
  })
}

resource "aws_iam_role" "publisher" {
  name = "${local.name}-publisher"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRoleWithWebIdentity"
      Principal = { Federated = "arn:aws:iam::${local.account}:oidc-provider/token.actions.githubusercontent.com" }
      Condition = {
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          "token.actions.githubusercontent.com:sub" = "repo:example-labs/mail-platform:environment:pilot"
        }
      }
    }]
  })
}

resource "aws_iam_role_policy" "publish" {
  role = aws_iam_role.publisher.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["ecr:GetAuthorizationToken"]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "ecr:BatchCheckLayerAvailability", "ecr:InitiateLayerUpload",
          "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage"
        ]
        Resource = aws_ecr_repository.release.arn
      }
    ]
  })
}
