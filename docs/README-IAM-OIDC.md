# IAM permissions and GitHub OIDC

## The two IAM roles

The stack uses two roles for two different security boundaries.

| Role | Assumed by | Purpose |
|---|---|---|
| `serverless-retail-lambda-execution` | AWS Lambda service | Runtime permissions for application invocations |
| `serverless-retail-github-actions` | GitHub Actions through OIDC and AWS STS | Terraform deployment permissions |

The Lambda function never receives the GitHub deployment role. GitHub never uses the Lambda execution role.

## Lambda execution role

Trust relationship:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "lambda.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
```

Attached managed policy:

```text
arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

This provides the log-stream operations required by the Lambda runtime. Because the application uses no AWS data services, no application data permissions are granted.

## GitHub OIDC provider

Provider URL:

```text
https://token.actions.githubusercontent.com
```

Audience/client ID:

```text
sts.amazonaws.com
```

The provider establishes that AWS trusts tokens signed by GitHub's token service. It does not, by itself, authorize any repository. Repository authorization is enforced by the role trust policy.

## GitHub deployment-role trust policy

The effective trust is equivalent to:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {
      "Federated": "arn:aws:iam::484632959006:oidc-provider/token.actions.githubusercontent.com"
    },
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": "repo:Norahbiju/aws-3:ref:refs/heads/main"
      }
    }
  }]
}
```

The `aud` condition prevents use of a token intended for a different audience. The `sub` condition restricts access to this exact repository and the `main` branch. A pull request, fork, different branch, renamed repository or transferred repository will not match.

## OIDC exchange internals

1. The workflow has `id-token: write` permission.
2. `configure-aws-credentials` requests a short-lived GitHub-signed JWT.
3. The JWT contains claims such as issuer, audience, repository and Git ref.
4. The action sends the token and role ARN to AWS STS `AssumeRoleWithWebIdentity`.
5. AWS validates GitHub's signature through the OIDC provider.
6. AWS evaluates the role's audience and subject conditions.
7. STS returns a short-lived access key, secret and session token for that job.
8. Terraform uses those credentials; GitHub stores no permanent AWS key.

The session name is `github-terraform-<run-id>`, making CloudTrail activity attributable to a workflow run.

## Deployment-role permissions

The inline policy is `serverless-retail-terraform-deploy`. It is not AdministratorAccess. Its statements are scoped as follows.

### Application IAM roles

Terraform may create, read, tag, update and delete only:

- `serverless-retail-lambda-execution`
- `serverless-retail-github-actions`

It may attach/detach managed policies and manage inline policies on those roles. `iam:PassRole` is restricted to the Lambda execution role and conditioned on `iam:PassedToService=lambda.amazonaws.com`.

### GitHub OIDC provider

Terraform may inspect or manage only:

```text
arn:aws:iam::484632959006:oidc-provider/token.actions.githubusercontent.com
```

The workflow's state-aware check prevents an externally owned account-wide provider from accidentally becoming a create/delete conflict.

### Lambda

Create, read, update, tag, permission-management and delete operations are restricted to:

```text
arn:aws:lambda:ap-south-1:484632959006:function:serverless-retail-app
```

### API Gateway

API Gateway v2 uses the `apigateway` IAM namespace. GET, POST, PUT, PATCH, DELETE and tag operations are allowed on API resources in `ap-south-1`.

### CloudWatch Logs

Terraform may describe groups and manage the two application groups. Both base log-group ARNs and `:*` forms are present because log-group tag APIs evaluate the base ARN while some log/stream operations use the suffixed form.

### Terraform state

Bucket-level read/list permissions are restricted to:

```text
arn:aws:s3:::484632959006-aws-3-terraform-state
```

Object get, put and delete are restricted to that bucket's objects. These permissions cover state reads/writes and the `.tflock` object.

## One-time bootstrap versus steady state

Initially, the GitHub role does not exist, so temporary credentials are required to create it. After the first apply, `AWS_ROLE_ARN` is stored as a GitHub repository variable and a second run verifies OIDC. The temporary user, access key, AdministratorAccess attachment and GitHub access-key secrets were then deleted.

Current steady state:

```text
GitHub variable AWS_ROLE_ARN
  -> GitHub OIDC JWT
  -> AWS STS
  -> temporary role session
  -> Terraform
```

