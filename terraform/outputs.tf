output "alb_dns_name" {
  value = aws_lb.app.dns_name
}

output "ecs_codedeploy_app" {
  value = aws_codedeploy_app.ecs.name
}

output "lambda_codedeploy_app" {
  value = aws_codedeploy_app.lambda.name
}

output "sns_topic_arn" {
  value = aws_sns_topic.deployment_alerts.arn
}
