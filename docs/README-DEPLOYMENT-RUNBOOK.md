# Deployment runbook and provisioning record

## What was done in this environment

1. Built a Flask retail application with HTML, CSS and JSON endpoints.
2. Added an API Gateway payload-v2 to WSGI adapter inside the application.
3. Added unit tests for Flask routes and Lambda proxy events.
4. Created one Terraform module containing Lambda, API Gateway, IAM and logging resources.
5. Added an S3 remote backend and native lock-file configuration.
6. Added a Windows GitHub Actions workflow for build, test, format, validate, plan and apply.
7. Created a temporary IAM bootstrap user and temporary access key.
8. Added the bootstrap key pair as GitHub Actions secrets without committing or printing it.
9. Pushed `main`, causing the first Terraform apply.
10. Reused the AWS account's existing GitHub OIDC provider.
11. Created 12 Terraform-managed resources and published the application URL.
12. Added `AWS_ROLE_ARN=arn:aws:iam::484632959006:role/serverless-retail-github-actions` as a GitHub repository variable.
13. Ran the workflow through OIDC.
14. Corrected CloudWatch Logs base-ARN permissions required by `ListTagsForResource`.
15. Verified a successful OIDC plan/apply.
16. Deleted the temporary bootstrap user, key, AdministratorAccess attachment, GitHub access-key secrets and temporary bridge policy.

## Current steady-state deployment flow

1. A commit is pushed to `main`, or the workflow is started with `workflow_dispatch`.
2. GitHub starts one `windows-latest` job. Concurrency prevents another production deployment from overlapping it.
3. Python 3.12 and Terraform 1.12.2 are installed.
4. Linux-compatible dependencies and application files are zipped.
5. Unit tests run against the packaged dependency directory.
6. The workflow sees `AWS_ROLE_ARN` and runs the OIDC authentication step; the bootstrap step is skipped.
7. It initializes the fully configured S3 backend in the existing `484632959006-aws-3-terraform-state` bucket.
8. It determines whether the GitHub OIDC provider is Terraform-owned or external.
9. `terraform fmt -check -recursive` checks formatting.
10. `terraform validate` checks configuration and provider schemas.
11. `terraform plan -out=tfplan` refreshes AWS state, calculates changes and obtains a lock.
12. `terraform apply tfplan` applies exactly the reviewed plan artifact.
13. The job summary prints the public application URL and deployment-role ARN.

## Trigger a deployment

Push a change:

```powershell
git add .
git commit -m "Update storefront"
git push origin main
```

Or use GitHub:

```text
Repository -> Actions -> Deploy serverless retail application
-> Run workflow -> main -> Run workflow
```

## Verification

```powershell
$url = "https://ntl5m6hlia.execute-api.ap-south-1.amazonaws.com"
Invoke-RestMethod "$url/health"
Invoke-RestMethod "$url/api/products"
```

In AWS Console, verify:

- Lambda -> `serverless-retail-app` -> Monitor
- API Gateway -> `serverless-retail-http-api` -> Monitor
- CloudWatch -> Log groups -> the two `/aws/...` groups
- IAM -> Roles -> `serverless-retail-github-actions` -> Last activity
- S3 -> `484632959006-aws-3-terraform-state` -> state and lock objects

## Rollback

Application code is deployed as part of Terraform. Revert the bad Git commit and push the revert; Terraform uploads the previous package content. For an infrastructure change, revert the Terraform commit and review the resulting plan carefully before apply.

S3 bucket versioning protects historical Terraform state, but restoring an older state object is an emergency recovery operation, not a normal application rollback.

## Important repository settings

- Repository variable `AWS_ROLE_ARN` must remain configured with `arn:aws:iam::484632959006:role/serverless-retail-github-actions`.
- Repository variable `AWS_REGION` must remain configured with `ap-south-1`.
- Repository variable `TF_STATE_BUCKET` must remain configured with `484632959006-aws-3-terraform-state`.
- `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN` should remain absent.
- Actions must retain `id-token: write`.
- The OIDC trust allows only `main`; changing the deployment branch requires a Terraform trust-policy update.
- If the repository is renamed/transferred, update the trust policy using authorized bootstrap credentials before expecting OIDC to work.
