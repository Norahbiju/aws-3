# Serverless Flask retail application

A stateless retail storefront implemented as one Flask application and deployed to AWS Lambda behind a public API Gateway HTTP API. There is no database, queue, separate backend, or persistent application state.

## Architecture

```text
Internet -> API Gateway HTTP API ($default route) -> AWS Lambda (Flask)
                                                    -> CloudWatch Logs
GitHub Actions -> AWS OIDC deployment role -> Terraform -> AWS resources
```

All AWS resources live in the single reusable module at `infra/modules/serverless-retail`; the root `infra/main.tf` only calls that module. The default region is `ap-south-1`.

## One-time GitHub/AWS bootstrap

OIDC has an unavoidable first-run dependency: GitHub cannot assume a role until that role exists. Configure these GitHub Actions secrets for the first workflow run using a short-lived/bootstrap AWS identity that can create IAM, Lambda, API Gateway, CloudWatch Logs, and S3 resources:

- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_SESSION_TOKEN` (only when the bootstrap credentials are temporary)

Also ensure Git LFS is installed locally before pushing because the supplied Windows AWS provider archive exceeds GitHub's normal file-size limit:

```powershell
git lfs install
git lfs track "provider/*.zip"
```

Push to `main` or manually run the workflow. It creates/configures an encrypted, versioned S3 state bucket, deploys the application, and prints `github_actions_role_arn` in the job summary.

After the first successful run:

1. Create a GitHub repository variable named `AWS_ROLE_ARN` with the printed role ARN.
2. Remove the bootstrap AWS access-key secrets.
3. Run the workflow again to confirm keyless OIDC authentication.

Optional repository variable:

- `TF_STATE_BUCKET`: use a pre-existing state bucket instead of the deterministic account/repository name.

The workflow safely discovers whether the account-wide GitHub OIDC provider already exists. It reuses an external provider, but continues managing one already recorded in this Terraform state, avoiding both create conflicts and accidental deletion.

## Pipeline

Every push to `main` runs on a Windows GitHub-hosted runner so it can use the supplied `windows_amd64` provider without accessing the public Terraform registry. The workflow still builds Linux-compatible Python dependencies for the Lambda runtime, tests the Lambda archive, and then runs:

1. `terraform fmt -check -recursive`
2. `terraform validate`
3. `terraform plan`
4. `terraform apply`

State locking uses Terraform's native S3 lock file (`use_lockfile=true`), and workflow concurrency prevents overlapping production deployments.

## Local checks

On Windows with Terraform and Python 3.12 installed:

```powershell
python -m pip install -r app/requirements.txt
$env:PYTHONPATH = "app"
python -m unittest discover -s app -p "test_*.py" -v

./scripts/prepare-provider.ps1
$env:TF_CLI_CONFIG_FILE = (Resolve-Path provider/terraform.rc)
terraform -chdir=infra fmt -check -recursive
```

`terraform validate` and deployment also require a built `build/lambda.zip`; the GitHub workflow creates it automatically. AWS credentials are required for planning/applying because the module resolves account and region information.

The provider supplied in `provider/` is unpacked into a Terraform filesystem mirror by `scripts/prepare-provider.ps1`. Both local Terraform and GitHub Actions therefore use the pinned provider without downloading it through the Zscaler-affected route.

Application routes:

- `/` — storefront HTML
- `/api/products` — product catalog JSON
- `/api/products/{id}` — individual product JSON
- `/health` — health check JSON
