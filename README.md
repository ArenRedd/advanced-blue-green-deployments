# Advanced Blue-Green Deployments with ECS, Lambda, and CodeDeploy

![AWS CodeDeploy](https://img.shields.io/badge/AWS-CodeDeploy-3F8624?style=flat-square&logo=amazonaws&logoColor=white)
![ECS Fargate](https://img.shields.io/badge/AWS-ECS%20Fargate-FF9900?style=flat-square)
![Lambda](https://img.shields.io/badge/Serverless-Lambda%20Alias-38bdf8?style=flat-square)
![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC?style=flat-square&logo=terraform&logoColor=white)
[![Interactive Architecture](https://img.shields.io/badge/Interactive-Architecture-8b5cf6?style=flat-square)](https://arenredd.github.io/advanced-blue-green-deployments/architecture.html)

Zero-downtime blue-green deployments for containerized and serverless workloads on AWS, with automated health checks, traffic shifting, rollback triggers, and full deployment observability.

## Problem

Modern containerized applications require sophisticated deployment strategies that minimize downtime, reduce deployment risk, and enable rapid rollback. Traditional rolling deployments can lead to inconsistent application states, longer rollback times, and complex troubleshooting. Organizations need deployment strategies that support both containerized microservices (ECS) and serverless functions (Lambda) while providing comprehensive monitoring, automated rollback triggers, and CI/CD integration.

## Solution

AWS CodeDeploy provides advanced blue-green deployment capabilities for both ECS services and Lambda functions, enabling zero-downtime deployments with automatic traffic shifting and rollback mechanisms. This project demonstrates sophisticated blue-green deployment patterns with automated health checks, custom deployment hooks, intelligent traffic management, and comprehensive monitoring across multiple deployment targets within a unified workflow.

## Demo & Screenshots

### Interactive Console & Architecture Explorer Walkthrough (GIF)

<p align="center">
  <img src="docs/demo.gif" alt="Blue-Green Console and Architecture Walkthrough" width="840" />
</p>

### Zero-Downtime Traffic Shifting & Alarm-Driven Rollback CLI Demo (GIF)

![Blue-Green Deployment and Rollback Demo](assets/demo.gif)

<p align="center">
  <img src="https://media.giphy.com/media/l0HlPBrpFSdVq5WPC/giphy.gif" alt="Zero-Downtime Server Wizardry Vibe" width="380" />
</p>

### Blue-Green Deployments Console

![Blue-Green Deployments Console](assets/console-dashboard.png)

### Terraform & CodeDeploy Terminal Output

![Terminal Workflow Output](assets/terminal-workflow.png)

## Architecture

> **Interactive Architecture:** Click the diagram below to open the [live interactive architecture explorer](https://arenredd.github.io/advanced-blue-green-deployments/architecture.html) (`architecture.html`), or read [`architecture.md`](architecture.md) for the complete 8-component breakdown.

<p align="center">
  <a href="https://arenredd.github.io/advanced-blue-green-deployments/architecture.html">
    <img src="docs/architecture.svg" alt="Advanced Blue-Green Deployments Architecture Diagram" width="100%" />
  </a>
</p>

## Key Features

- **Blue-green deployments for ECS** — dual target groups behind an ALB with automatic traffic shifting between blue and green environments
- **Blue-green deployments for Lambda** — version-based traffic shifting through Lambda aliases with gradual rollout
- **Automated rollback** — CloudWatch alarms trigger CodeDeploy rollback on elevated 5XX rates, response times, errors, or duration
- **Deployment lifecycle hooks** — pre-deployment validation and post-deployment verification Lambda functions
- **Sample applications** — Express.js service with health, readiness, and Prometheus metrics endpoints, plus a Python Lambda API
- **Full observability** — CloudWatch metrics, alarms, SNS notifications, and custom deployment validation metrics

## AWS Services

| Service | Purpose |
|---|---|
| CodeDeploy | Orchestrates blue-green deployments for ECS and Lambda |
| ECS (Fargate) | Containerized application platform |
| Lambda | Serverless compute and deployment hooks |
| Application Load Balancer | Traffic routing between blue/green target groups |
| ECR | Container image registry |
| CloudWatch | Metrics, alarms, and automated rollback triggers |
| SNS | Deployment notifications |
| IAM | Least-privilege deployment and task roles |

## Prerequisites

1. AWS account with CodeDeploy, ECS, Lambda, ALB, and IAM permissions
2. AWS CLI v2 installed and configured (or AWS CloudShell)
3. Understanding of containerization, ECS services, and Lambda functions
4. Knowledge of blue-green deployment concepts and traffic shifting
5. Experience with Application Load Balancers and target groups
6. Estimated cost: **$30–60** for testing ALB, ECS tasks, Lambda executions, and monitoring

> **Note:** This project creates multiple AWS resources including ECS clusters, ALB, and Lambda functions. Monitor costs and clean up resources after testing to avoid ongoing charges.

## Implementation Overview

1. **VPC infrastructure and load balancer** — security groups, internet-facing ALB, blue/green target groups, and listener configuration
2. **IAM roles** — ECS execution/task roles, CodeDeploy service role, and Lambda execution role with least-privilege policies
3. **ECR repository and sample application** — Express.js app with health/metrics endpoints, multi-version Docker images (v1.0.0 and v2.0.0)
4. **ECS cluster and task definition** — Fargate service with health checks, structured logging, and ALB integration
5. **Lambda function** — versioned API backend with production alias and version-specific behavior
6. **CodeDeploy applications and deployment groups** — blue-green configuration with auto-rollback for both ECS and Lambda
7. **CloudWatch alarms** — error rate, response time, Lambda errors, and duration alarms wired to SNS for automated rollback
8. **Deployment automation** — pre-deployment validation and post-deployment verification lifecycle hooks

## Validation & Testing

- Verify ECS service health and target group registration during traffic shift
- Test Lambda alias traffic shifting between versions
- Trigger simulated errors via the `/error` endpoint to validate alarm-driven rollback within `60 seconds`
- Confirm pre/post-deployment hooks report success/failure back to CodeDeploy
- Monitor CloudWatch dashboards and SNS notifications throughout the deployment lifecycle

### Quick Start (Local Workflow)

Run the full Terraform + ECS + Lambda + CodeDeploy + CloudWatch alarm rollback workflow locally:

```bash
# 1. Run the zero-downtime rollout & <60s alarm-driven rollback workflow
python3 scripts/simulate_blue_green.py

# 2. Run local deploy / rollback test scripts
bash scripts/deploy.sh --local
bash scripts/rollback_test.sh

# 3. Run unit & integration tests (Python hooks, Lambda API, Node.js ECS service)
python3 -m unittest discover -s tests -v

# 4. Open the Blue-Green Deployments Console
python3 -m http.server 8081 --directory console
```

## Repository Structure

```text
├── apps/
│   ├── ecs-service/                 # Containerized Node.js service (/health, /ready, /metrics, /error)
│   └── lambda_api/                  # Versioned Python Lambda backend for alias traffic shifting
├── assets/                          # CLI demo GIF and console/terminal screenshots
├── codedeploy/                      # ECS & Lambda AppSpec YAML files + Fargate taskdef.json
├── console/                         # Local Blue-Green Deployments Console UI + state JSON
├── docs/
│   ├── architecture.svg             # Animated 8-component architecture diagram banner
│   ├── demo.gif                     # Console & architecture explorer walkthrough GIF
│   ├── ARCHITECTURE.md              # Dual-compute Blue-Green architecture overview
│   └── ROLLBACK_GUIDE.md            # CloudWatch alarm thresholds & rollback playbook
├── architecture.html                # Interactive architecture flow explorer (AWS & Local modes)
├── architecture.md                  # Companion component & rollout/rollback docs
├── lambdas/hooks/
│   ├── pre_traffic_hook.py          # CodeDeploy BeforeAllowTraffic validation Lambda
│   └── post_traffic_hook.py         # CodeDeploy AfterAllowTraffic SLO verification Lambda
├── scripts/
│   ├── simulate_blue_green.py       # End-to-end workflow runner & console state generator
│   ├── deploy.sh                    # Terraform / local deployment script
│   └── rollback_test.sh             # CloudWatch 5XX alarm & rollback trigger script
├── terraform/                       # Terraform IaC (VPC, ALB, ECS, Lambda, CodeDeploy, CloudWatch)
└── tests/
    └── test_blue_green.py           # Unit & HTTP integration tests
```

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [Rollback & Validation Guide](docs/ROLLBACK_GUIDE.md)

## Cleanup

Delete the CodeDeploy applications and deployment groups, ECS service and cluster, Lambda functions and aliases, ECR repository, ALB and target groups, CloudWatch alarms, SNS topics, and IAM roles to avoid ongoing charges. Full cleanup commands are documented in the implementation steps.

## License

This project is licensed under the [MIT License](LICENSE).
