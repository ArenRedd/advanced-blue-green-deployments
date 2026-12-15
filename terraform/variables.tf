variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "bluegreen"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "ecs_image" {
  type    = string
  default = "123456789012.dkr.ecr.us-east-1.amazonaws.com/orders-api:v1.0.0"
}
