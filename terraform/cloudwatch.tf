resource "aws_cloudwatch_metric_alarm" "ecs_5xx_high" {
  alarm_name          = "${var.project_name}-ecs-green-5xx-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "HTTPCode_Target_5XX_Count"
  namespace           = "AWS/ApplicationELB"
  period              = 60
  statistic           = "Sum"
  threshold           = 5
  alarm_description   = "Triggers CodeDeploy automated rollback when Green ECS target group 5XX count exceeds 5/min"
  alarm_actions       = [aws_sns_topic.deployment_alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "lambda_errors_high" {
  alarm_name          = "${var.project_name}-lambda-errors-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 60
  statistic           = "Sum"
  threshold           = 3
  alarm_description   = "Triggers CodeDeploy automated rollback on Lambda alias error spikes"
  alarm_actions       = [aws_sns_topic.deployment_alerts.arn]
}
