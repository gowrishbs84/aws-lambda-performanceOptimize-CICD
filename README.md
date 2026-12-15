# AWS Lambda Performance Optimization with CI/CD

A hands-on AWS project that integrates Lambda Power Tuning into a GitHub Actions CI/CD pipeline to automatically benchmark a Python Lambda function, evaluate performance and cost quality gates, archive the results in Amazon S3, and apply the recommended memory configuration.

## Project outcome

A successful end-to-end execution completed in **3 minutes**, selected **1,536 MB** using the balanced optimization strategy, and verified the updated Lambda configuration. Both quality gates passed.

| Metric | Measured / recommended | Quality gate | Status |
| --- | ---: | ---: | --- |
| Memory | 1,536 MB | — | Applied |
| Average invocation duration | 214.36 ms | ≤ 500 ms | PASS |
| Estimated compute cost per million invocations | $5.418 | ≤ $6.00 | PASS |
| End-to-end CI/CD job duration | 3 min | — | Succeeded |

The benchmark measures a synthetic CPU-intensive workload, not production traffic. The estimated compute cost is the value reported by Power Tuning, scaled to one million invocations; it is not a complete AWS bill or a measured cost saving.

## Architecture

```mermaid
flowchart TD
    A[Merge code or workflow changes into main] --> B[GitHub Actions]
    B --> C[Validate Python and package Lambda]
    C --> D[Assume AWS IAM role using GitHub OIDC]
    D --> E[Deploy code to test Lambda]
    E --> F[AWS Step Functions: Lambda Power Tuning]
    F --> G[Benchmark memory configurations]
    G --> H[Evaluate quality gates and build JSON report]
    H --> I[Archive report in private Amazon S3 bucket]
    I --> J{Both quality gates pass?}
    J -->|Yes| K[Apply recommended Lambda memory]
    K --> L[Verify actual memory configuration]
    J -->|No| M[Fail workflow without applying recommendation]
```

### Technologies

- **GitHub Actions** — CI/CD orchestration and automated validation.
- **AWS Lambda / Python** — CPU-intensive benchmark function.
- **AWS Step Functions / [AWS Lambda Power Tuning](https://github.com/alexcasalboni/aws-lambda-power-tuning)** — memory, execution-time and cost benchmarking.
- **AWS IAM / GitHub OpenID Connect (OIDC)** — short-lived AWS credentials and scoped permissions.
- **Amazon S3** — private, commit-specific performance report storage.
- **AWS CLI and jq** — deployment, execution polling, report generation and quality gate enforcement.

## Repository structure

```text
.
├── .github/
│   ├── images/
│   │   ├── github-action-lambda-power-tuning-action-successfulrun.png
│   │   ├── lambda-function-memory1536MB.png
│   │   ├── lambda-performancetune-github-workflow-cicd.png
│   │   ├── powertining-graph1536.png
│   │   └── s3-performance report.png
│   └── workflows/
│       ├── aws-auth-test.yml
│       ├── lambda-power-tuning.yml
│       └── postmanload-test.yml
├── README.md
└── lambda_function.py
```

This README focuses on `lambda-power-tuning.yml`. The other workflows are present in the repository but are not part of the demonstrated run.

## CI/CD workflow

1. Trigger on a push to `main` that changes `lambda_function.py` or `.github/workflows/lambda-power-tuning.yml`, or manually through `workflow_dispatch` on `main`.
2. Check out the code, compile the Python source, and validate sample success and invalid-input scenarios.
3. Authenticate to AWS using an IAM role assumed through OIDC; validate required configuration.
4. Package and deploy the Python function to the designated test Lambda; wait for the update to complete.
5. Start the Power Tuning state machine and poll until the execution finishes.
6. Evaluate the returned recommendation and generate a JSON report with commit and run identifiers.
7. Upload the report to Amazon S3 before enforcing the quality gates, so a valid report is retained even if the thresholds fail.
8. If both gates pass, update the Lambda memory and verify the actual setting. Otherwise fail the workflow without applying the recommendation.

The workflow uses a concurrency group to prevent overlapping runs of this pipeline and a 30-minute job timeout.

![GitHub Actions workflow configuration](.github/images/lambda-performancetune-github-workflow-cicd.png)

### Successful execution

All steps completed successfully, including AWS authentication, Lambda deployment, Power Tuning, report upload, gate enforcement and memory application. Power Tuning result polling took 2 minutes 36 seconds within the 3-minute job.

![Successful GitHub Actions performance pipeline](.github/images/github-action-lambda-power-tuning-action-successfulrun.png)

## Lambda Power Tuning

| Benchmark setting | Value |
| --- | --- |
| AWS region | `us-east-1` |
| Test Lambda | `performance-tuning-demo` |
| Memory configurations (MB) | 128, 256, 512, 1024, 1536, 2048 |
| Configured invocations per memory setting | 50 |
| Benchmark payload | `{"rounds": 250000}` |
| Optimization strategy | `balanced` |
| Parallel invocation | Disabled |
| Power Tuning auto-optimization | Disabled; CI/CD applies memory after gates pass |

The benchmark visualization shows that 128 MB has the lowest invocation cost, while 2048 MB has the shortest invocation time. The balanced strategy recommends 1536 MB, which satisfies both configured thresholds. It is a cost–performance trade-off, not the absolute cheapest or fastest configuration.

![Power Tuning cost and execution duration comparison](.github/images/powertining-graph1536.png)

## Quality gates and performance report

The pipeline evaluates the selected recommendation against two configurable thresholds:

- Average execution duration must be at most **500 ms**.
- Estimated compute cost must be at most **$6 per million invocations**.

Both must pass before the pipeline applies the recommendation. These are demonstration thresholds, not production service-level objectives.

The successful run returned the following selected fields from its JSON report:

```json
{
  "power": 1536,
  "cost": 0.0000054180000000000005,
  "duration": 214.36066666666667,
  "costPerMillion": 5.418,
  "qualityGates": {
    "maxDurationMs": 500,
    "maxCostPerMillion": 6,
    "passed": true
  }
}
```

The full report also records the Step Functions execution cost, benchmark Lambda cost, visualization link, Git commit SHA and GitHub Actions run ID. The compute cost per million invocations is distinct from the cost of running the tuning experiment itself.

### S3 report archival

Reports are stored using this object key pattern:

```text
s3://<report-bucket>/reports/<commit-sha>/<run-id>-<run-attempt>.json
```

Public access remains blocked. An authorized user can download reports through the S3 console. This layout makes it possible to trace a benchmark result to a particular CI/CD execution and compare future runs.

![Performance report archived in Amazon S3](.github/images/s3-performance%20report.png)

### Automatic memory optimization

After the quality gates passed, the workflow applied the 1536 MB recommendation and validated the resulting configuration using the AWS CLI. The AWS Lambda console independently confirmed the same memory value.

![Optimized Lambda memory configuration showing 1536 MB](.github/images/lambda-function-memory1536MB.png)

## Setup and configuration

### Prerequisites

- A GitHub repository containing the Lambda source and workflow.
- A dedicated Python test Lambda in `us-east-1`.
- A deployed AWS Lambda Power Tuning state machine with its required execution permissions.
- A private S3 bucket for performance reports.
- An AWS IAM OIDC identity provider and a GitHub Actions IAM role whose trust policy is restricted to the intended repository and branch.

### GitHub repository settings

Navigate to **Settings → Secrets and variables → Actions** and configure:

| Type | Name | Value |
| --- | --- | --- |
| Secret | `AWS_LAMBDA_PERFORMANCE_TEST_ROLE_ARN` | GitHub Actions IAM role ARN |
| Variable | `LAMBDA_FUNCTION_ARN` | Dedicated test Lambda ARN |
| Variable | `POWER_TUNING_STATE_MACHINE_ARN` | Power Tuning state machine ARN |
| Variable | `POWER_TUNING_REPORT_BUCKET` | S3 bucket name, not a URL or ARN |

The demo workflow also checks that the Lambda ARN matches the expected region and function name. Update that guard deliberately if using a differently named test function.

### IAM access

Grant the GitHub Actions role only the required access to the intended resources:

| Service | Actions | Resource scope |
| --- | --- | --- |
| Lambda | `lambda:GetFunctionConfiguration`, `lambda:UpdateFunctionCode`, `lambda:UpdateFunctionConfiguration` | Test Lambda ARN |
| Step Functions | `states:StartExecution` | Power Tuning state machine ARN |
| Step Functions | `states:DescribeExecution` | Executions of that state machine |
| S3 | `s3:PutObject` | `arn:aws:s3:::<report-bucket>/reports/*` |

The tuning state machine has its own execution permissions. Keep S3 public access blocked; use separate authorized read access when viewing reports.

### Run the pipeline

Merge a reviewed change into `main` that touches the function or workflow, or select **Actions → AWS Lambda Performance CI/CD → Run workflow** on `main`.

Review the job status, inspect the archived JSON report, and verify the updated memory in the Lambda console.

## Scope and future improvements

This is a successful test-environment proof of concept. The workflow deploys code to the test Lambda before the performance gates run; a failed gate prevents applying the new memory recommendation but does not roll back deployed code. No production deployment or rollback was demonstrated.

Possible extensions include a separate production promotion stage using versions and aliases, automated rollback, representative load testing, percentile latency gates, historical regression comparison, report lifecycle policies and cost monitoring.

## Key takeaway

Performance optimization can be integrated directly into a CI/CD workflow: measure execution behavior, enforce explicit cost and latency thresholds, retain traceable evidence, and automatically apply a validated memory recommendation.
