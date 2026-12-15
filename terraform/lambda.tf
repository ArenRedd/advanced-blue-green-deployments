resource "aws_iam_role" "lambda_exec" {
  name = "${var.project_name}-lambda-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

data "archive_file" "orders_lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../apps/lambda_api"
  output_path = "${path.module}/.build/orders_lambda.zip"
}

data "archive_file" "hooks_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../lambdas/hooks"
  output_path = "${path.module}/.build/hooks.zip"
}

resource "aws_lambda_function" "orders_api" {
  function_name    = "${var.project_name}-orders-lambda-api"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "handler.lambda_handler"
  runtime          = "python3.12"
  publish          = true
  filename         = data.archive_file.orders_lambda_zip.output_path
  source_code_hash = data.archive_file.orders_lambda_zip.output_base64sha256
}

resource "aws_lambda_alias" "prod" {
  name             = "prod"
  function_name    = aws_lambda_function.orders_api.function_name
  function_version = aws_lambda_function.orders_api.version
}

resource "aws_lambda_function" "pre_traffic_hook" {
  function_name    = "${var.project_name}-pre-traffic-hook"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "pre_traffic_hook.lambda_handler"
  runtime          = "python3.12"
  filename         = data.archive_file.hooks_zip.output_path
  source_code_hash = data.archive_file.hooks_zip.output_base64sha256
}

resource "aws_lambda_function" "post_traffic_hook" {
  function_name    = "${var.project_name}-post-traffic-hook"
  role             = aws_iam_role.lambda_exec.arn
  handler          = "post_traffic_hook.lambda_handler"
  runtime          = "python3.12"
  filename         = data.archive_file.hooks_zip.output_path
  source_code_hash = data.archive_file.hooks_zip.output_base64sha256
}
