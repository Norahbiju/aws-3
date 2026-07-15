# AWS and Terraform infrastructure

## Architecture

```text
GitHub push / workflow_dispatch
        |
        v
GitHub Actions OIDC token
        |
        v
AWS STS AssumeRoleWithWebIdentity
        |
        v
serverless-retail-github-actions
        |
        v
Terraform -----------------------> S3 remote state and lock file
   |                                  484632959006-aws-3-terraform-state
   |
   +--> IAM Lambda execution role
   +--> Lambda function <--------- API Gateway HTTP API
   +--> Lambda/API log groups             |
   +--> API route, integration, stage     v
                                      Public HTTPS endpoint
```

## Terraform organization

The root configuration contains the AWS provider, variables, backend declaration, outputs and exactly one module call:

```text
infra/
|-- terraform.tf       provider and S3 backend declaration
|-- variables.tf       root inputs and validation
|-- main.tf            one serverless_retail module call
|-- outputs.tf         URL, role ARN and Lambda name
`-- modules/serverless-retail/
    |-- main.tf        all AWS resources
    |-- variables.tf
    `-- outputs.tf
```

The AWS provider is pinned to `6.54.0`, and the default region is `ap-south-1`. Default tags identify the application, Terraform ownership and GitHub repository.

## Resources and their responsibilities

### CloudWatch log group: Lambda

Name: `/aws/lambda/serverless-retail-app`

Terraform creates the group before Lambda and sets retention to 14 days. Lambda writes invocation output and runtime errors through its execution role.

### Lambda execution role

Name: `serverless-retail-lambda-execution`

Its trust policy allows only the `lambda.amazonaws.com` service to call `sts:AssumeRole`. It receives the AWS-managed `AWSLambdaBasicExecutionRole` policy for CloudWatch logging. It has no S3, database, IAM or API Gateway administration permissions.

### Lambda function

Name: `serverless-retail-app`

Terraform uploads `build/lambda.zip`. `filebase64sha256` records the package digest, so changed code causes `UpdateFunctionCode` during the next apply.

### API Gateway HTTP API

Name: `serverless-retail-http-api`

This is an API Gateway v2 HTTP API, which is lighter than a REST API for simple Lambda proxy routing. The default execute-api endpoint is enabled and public.

### Lambda proxy integration

The integration type is `AWS_PROXY`, its URI is the Lambda invocation ARN, and payload format is `2.0`. API Gateway forwards request context to Lambda and interprets Lambda's `statusCode`, `headers`, `cookies`, `body` and `isBase64Encoded` fields.

### `$default` route

The `$default` route catches every method/path that does not match a more-specific route. Flask performs the application-level routing, so separate API Gateway routes are unnecessary.

### `$default` stage

The stage auto-deploys API changes and produces a URL without an extra stage suffix. Access logs are sent to `/aws/apigateway/serverless-retail` with request ID, time, method, route, status, response length and integration error.

### Lambda resource-based permission

The `aws_lambda_permission` statement allows principal `apigateway.amazonaws.com` to perform `lambda:InvokeFunction`. Its `source_arn` is restricted to this API's execution ARN. This is different from the Lambda execution role: the execution role controls what Lambda may call, while the resource policy controls who may invoke Lambda.

### GitHub OIDC provider and role

The OIDC provider is account-wide. The workflow detects whether it already exists and reuses it if it is not owned by this Terraform state. The repository-specific role and policy are described in [README-IAM-OIDC.md](README-IAM-OIDC.md).

## Terraform state

The backend is S3 with key:

```text
serverless-retail/terraform.tfstate
```

The backend is fully configured in `infra/terraform.tf` and points to the existing bucket `484632959006-aws-3-terraform-state` in `ap-south-1`. The workflow runs plain `terraform init`; it does not validate, create or modify this bucket. The bucket must exist before the workflow starts and is configured with:

- S3 versioning for state recovery
- AES-256 server-side encryption
- all S3 public-access blocks
- native Terraform S3 lock files through `use_lockfile=true`

Workflow concurrency also serializes deployments. The bucket itself is separately provisioned operational infrastructure and is not a resource in the application module.

## Dependency ordering

Terraform derives most ordering from references. Important examples:

- The Lambda function references the execution-role ARN.
- Lambda explicitly waits for the log group and managed-policy attachment.
- The API integration references the Lambda invocation ARN.
- The route references the integration ID.
- The stage references the API and log-group ARN.
- Lambda permission references both the API execution ARN and function name.

## Drift and state ownership

Terraform refreshes AWS objects before planning. Console changes can therefore appear as drift and may be reverted on the next apply. Do not manually recreate these same named resources and then run this state: Terraform will either report `AlreadyExists` or attempt an unintended change. Import manually created resources before allowing Terraform to manage them.
